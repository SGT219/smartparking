import os
import uuid
import time
import hashlib
from datetime import datetime
from flask import Flask, request, jsonify, send_from_directory
from flask_cors import CORS
from werkzeug.utils import secure_filename

from config import SECRET_KEY, MAX_CONTENT_LENGTH, UPLOAD_DIR
from database import (
    init_db, seed_owners, get_all_owners, get_db,
    get_recent_records, get_today_stats, save_chat, direct_release, get_parking_status,
    blacklist_add, blacklist_remove, blacklist_list,
    billing_get, billing_update, get_all_records_csv,
    check_username_exists, check_email_registered,
    create_pending_registration, verify_email_and_create_account,
    get_occupancy_trend,
)
from ocr_engine import extract_plate_text
from parking_logic import handle_enter, manual_enter, query_payment, handle_payment, handle_exit, RATE_INFO, reload_rates
from email_utils import generate_verification_code, send_verification_email

# LLM 模块（始终可用，内部有回退机制）
from agent import agent_reply_rag, chat_with_history, init_knowledge_base, enhanced_fallback

# ---------------------------------------------------------------------------
# 初始化
# ---------------------------------------------------------------------------
app = Flask(__name__)
app.secret_key = SECRET_KEY
app.config['MAX_CONTENT_LENGTH'] = MAX_CONTENT_LENGTH
CORS(app)  # 允许 React 前端跨域访问

os.makedirs(UPLOAD_DIR, exist_ok=True)

init_db()
seed_owners()

# 从数据库加载计费规则
from parking_logic import reload_rates
reload_rates()

# 滑块验证码临时存储
_captcha_challenges = {}


def _clean_expired_captchas():
    now = time.time()
    expired = [k for k, v in _captcha_challenges.items() if now - v['created_at'] > 300]
    for k in expired:
        del _captcha_challenges[k]


def _save_file(file, subdir=""):
    """保存上传文件, 返回存储路径。"""
    ext = os.path.splitext(secure_filename(file.filename))[1].lower()
    if ext not in ['.jpg', '.jpeg', '.png', '.bmp']:
        return None, '仅支持 JPG/PNG/BMP 格式'
    save_dir = os.path.join(UPLOAD_DIR, subdir)
    os.makedirs(save_dir, exist_ok=True)
    filename = f"{uuid.uuid4().hex}{ext}"
    filepath = os.path.join(save_dir, filename)
    file.save(filepath)
    return filepath, None


# ---------------------------------------------------------------------------
# 入场识别
# ---------------------------------------------------------------------------
@app.route("/api/recognize", methods=["POST"])
def recognize():
    """入场: 上传车辆图片, 识别车牌并创建入场记录。"""
    if 'image' not in request.files:
        return jsonify({'success': False, 'error': '未上传图片'}), 400

    file = request.files['image']
    if file.filename == '':
        return jsonify({'success': False, 'error': '未选择文件'}), 400

    filepath, err = _save_file(file, "entry")
    if err:
        return jsonify({'success': False, 'error': err}), 400

    # OCR 识别
    try:
        plate_info = extract_plate_text(filepath)
    except Exception as e:
        return jsonify({'success': False, 'error': f'OCR识别失败: {str(e)}'}), 500

    if not plate_info:
        return jsonify({
            'success': True,
            'plate_found': False,
            'message': '未检测到车牌'
        })

    plate_number = plate_info['plate_number']
    enter_result = handle_enter(plate_number, filepath)

    # 黑名单拦截
    if enter_result.get('blocked'):
        return jsonify({
            'success': True,
            'plate_found': True,
            **enter_result
        })

    # 重复入场
    if enter_result.get('duplicate'):
        return jsonify({
            'success': True,
            'plate_found': True,
            **enter_result
        })

    # LLM 播报（内部有回退机制）
    try:
        reply = agent_reply_rag(
            scene="enter",
            plate_number=plate_number,
            owner_info=enter_result.get('owner_info'),
            record_info={'last_visit': enter_result.get('last_visit')}
        )
    except Exception:
        reply = enhanced_fallback("enter", plate_number, enter_result.get('owner_info'),
                                  {'last_visit': enter_result.get('last_visit')})

    return jsonify({
        'success': True,
        'plate_found': True,
        'plate_number': plate_number,
        'confidence': plate_info['confidence'],
        'raw_text': plate_info['raw_text'],
        'is_owner': enter_result['is_owner'],
        'owner_info': enter_result.get('owner_info'),
        'last_visit': enter_result.get('last_visit'),
        'agent_reply': reply,
        'rate_info': RATE_INFO,
        'timestamp': datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    })


# ---------------------------------------------------------------------------
# 缴费
# ---------------------------------------------------------------------------
@app.route("/api/payment/query", methods=["GET"])
def payment_query():
    """查询车牌待缴费用。"""
    plate_number = request.args.get('plate', '').strip()
    if not plate_number:
        return jsonify({'success': False, 'error': '请输入车牌号'}), 400

    result = query_payment(plate_number)
    if result.get('error'):
        return jsonify({'success': False, 'error': result['error']}), 404

    return jsonify({'success': True, **result})


@app.route("/api/payment/pay", methods=["POST"])
def payment_pay():
    """确认缴费。"""
    data = request.get_json()
    plate_number = data.get('plate_number', '').strip()
    amount = data.get('amount', 0)

    if not plate_number:
        return jsonify({'success': False, 'error': '请输入车牌号'}), 400

    result = handle_payment(plate_number, float(amount))
    if result.get('error'):
        return jsonify({'success': False, 'error': result['error']}), 400

    return jsonify({'success': True, **result})


# ---------------------------------------------------------------------------
# 出场
# ---------------------------------------------------------------------------
@app.route("/api/exit", methods=["POST"])
def exit_vehicle():
    """出场: 上传出场图片, 识别车牌后校验缴费状态。"""
    if 'image' not in request.files:
        return jsonify({'success': False, 'error': '未上传图片'}), 400

    file = request.files['image']
    if file.filename == '':
        return jsonify({'success': False, 'error': '未选择文件'}), 400

    filepath, err = _save_file(file, "exit")
    if err:
        return jsonify({'success': False, 'error': err}), 400

    # OCR 识别
    try:
        plate_info = extract_plate_text(filepath)
    except Exception as e:
        return jsonify({'success': False, 'error': f'OCR识别失败: {str(e)}'}), 500

    if not plate_info:
        return jsonify({
            'success': True,
            'plate_found': False,
            'message': '未检测到车牌'
        })

    plate_number = plate_info['plate_number']
    exit_result = handle_exit(plate_number, filepath)

    if exit_result.get('error'):
        return jsonify({'success': False, 'error': exit_result['error']}), 404

    if exit_result.get('need_pay'):
        return jsonify({
            'success': True,
            'need_pay': True,
            'plate_number': plate_number,
            'fee': exit_result['fee'],
            'message': exit_result['message']
        })

    # 出场成功, 播报
    try:
        reply = agent_reply_rag(
            scene="exit",
            plate_number=plate_number,
            record_info={
                'duration_minutes': exit_result.get('duration_minutes'),
                'fee': exit_result.get('fee')
            }
        )
    except Exception:
        reply = enhanced_fallback("exit", plate_number,
                                   record_info={
                                       'duration_minutes': exit_result.get('duration_minutes'),
                                       'fee': exit_result.get('fee')
                                   })

    return jsonify({
        'success': True,
        'need_pay': False,
        'plate_number': plate_number,
        'agent_reply': reply,
        **exit_result
    })


# ---------------------------------------------------------------------------
# 聊天
# ---------------------------------------------------------------------------
@app.route("/api/chat", methods=["POST"])
def chat():
    data = request.get_json()
    message = data.get('message', '').strip()
    plate_number = data.get('plate') or data.get('plate_number', '')
    history = data.get('history', [])

    if not message:
        return jsonify({'reply': '请说点什么吧'})

    # 调用 agent 处理（内部优先使用 LLM，失败则回退增强规则引擎）
    try:
        reply = chat_with_history(plate_number, message, history)
        if plate_number:
            save_chat(plate_number, 'user', message)
            save_chat(plate_number, 'assistant', reply)
        return jsonify({'reply': reply})
    except Exception as e:
        return jsonify({'reply': f'抱歉，助手暂时不可用：{str(e)}'})


# ---------------------------------------------------------------------------
# 手动入场（键盘输入）
# ---------------------------------------------------------------------------
@app.route("/api/manual-enter", methods=["POST"])
def manual_enter_api():
    """手动输入车牌入场（不依赖OCR）。"""
    data = request.get_json()
    plate_number = data.get('plate_number', '').strip()
    if not plate_number:
        return jsonify({'success': False, 'error': '请输入车牌号'}), 400

    result = manual_enter(plate_number)

    if result.get('blocked'):
        return jsonify({
            'success': True,
            'plate_found': True,
            **result
        })

    if result.get('duplicate'):
        return jsonify({
            'success': True,
            'plate_found': True,
            **result
        })

    return jsonify({
        'success': True,
        'plate_found': True,
        'plate_number': result['plate_number'],
        'is_owner': result['is_owner'],
        'owner_info': result.get('owner_info'),
        'last_visit': result.get('last_visit'),
        'rate_info': RATE_INFO,
        'timestamp': datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    })


# ---------------------------------------------------------------------------
# 停车场状态
# ---------------------------------------------------------------------------
@app.route("/api/parking-status")
def parking_status():
    """实时车位状态。"""
    status = get_parking_status()
    return jsonify({'success': True, **status})


@app.route("/api/occupancy-trend")
def occupancy_trend():
    """每日占用率趋势（用于3D图表）。"""
    days = request.args.get('days', 14, type=int)
    data = get_occupancy_trend(min(days, 60))
    return jsonify({'success': True, 'data': data})


# ---------------------------------------------------------------------------
# 管理：直接放行
# ---------------------------------------------------------------------------
@app.route("/api/release", methods=["POST"])
def release_vehicle():
    """管理员直接放行指定记录。"""
    data = request.get_json()
    record_id = data.get('record_id')
    if not record_id:
        return jsonify({'success': False, 'error': '缺少 record_id'}), 400

    ok = direct_release(int(record_id))
    if ok:
        return jsonify({'success': True, 'message': '已放行'})
    return jsonify({'success': False, 'error': '记录不存在或已出场'}), 404


# ---------------------------------------------------------------------------
# 登录 (支持账号密码 + 滑块验证)
# ---------------------------------------------------------------------------
@app.route("/api/captcha/challenge", methods=["GET"])
def captcha_challenge():
    _clean_expired_captchas()
    challenge_id = uuid.uuid4().hex
    _captcha_challenges[challenge_id] = {'created_at': time.time(), 'used': False}
    return jsonify({'success': True, 'challenge_id': challenge_id})


@app.route("/api/captcha/verify", methods=["POST"])
def captcha_verify():
    data = request.get_json()
    challenge_id = data.get('challenge_id', '')
    track_data = data.get('track', [])
    duration_ms = data.get('duration_ms', 0)

    _clean_expired_captchas()
    challenge = _captcha_challenges.get(challenge_id)

    if not challenge:
        return jsonify({'success': False, 'error': '验证已过期，请重新滑动'}), 400
    if challenge['used']:
        return jsonify({'success': False, 'error': '验证码已被使用'}), 400
    if duration_ms < 200 or duration_ms > 10000:
        return jsonify({'success': False, 'error': '请像人类一样滑动'}), 400
    if not track_data or len(track_data) < 3:
        return jsonify({'success': False, 'error': '滑动数据异常'}), 400

    last_x = track_data[-1].get('x', 0)
    if last_x < 0.92:
        return jsonify({'success': False, 'error': '请滑动到最右侧'}), 400

    _captcha_challenges[challenge_id]['used'] = True
    return jsonify({'success': True, 'message': '验证通过'})


@app.route("/api/register", methods=["POST"])
def register():
    data = request.get_json()
    email = data.get('email', '').strip()
    username = data.get('username', '').strip()
    password = data.get('password', '').strip()
    role = data.get('role', 'owner').strip()
    display_name = data.get('display_name', '').strip()
    plate_number = data.get('plate_number', '').strip()

    if not email or not username or not password:
        return jsonify({'success': False, 'error': '请填写邮箱、账号和密码'}), 400
    if '@' not in email or '.' not in email:
        return jsonify({'success': False, 'error': '邮箱格式不正确'}), 400
    if len(username) < 2:
        return jsonify({'success': False, 'error': '账号至少2个字符'}), 400
    if len(password) < 6:
        return jsonify({'success': False, 'error': '密码至少6位'}), 400
    if role not in ('owner', 'visitor', 'admin'):
        return jsonify({'success': False, 'error': '无效的角色'}), 400
    if check_username_exists(username):
        return jsonify({'success': False, 'error': '该账号已被注册'}), 400
    if check_email_registered(email):
        return jsonify({'success': False, 'error': '该邮箱已被注册'}), 400

    pw_hash = hashlib.sha256(password.encode()).hexdigest()
    code = generate_verification_code()
    create_pending_registration(email, username, pw_hash, role,
                                display_name or username, plate_number or None, code)
    send_verification_email(email, code)

    return jsonify({
        'success': True,
        'message': '验证码已发送至您的邮箱，请查收',
        'email': email
    })


@app.route("/api/verify-email", methods=["POST"])
def verify_email():
    data = request.get_json()
    code = data.get('code', '').strip()
    if not code:
        return jsonify({'success': False, 'error': '请输入验证码'}), 400

    account = verify_email_and_create_account(code)
    if not account:
        return jsonify({'success': False, 'error': '验证码无效或已过期'}), 400

    return jsonify({
        'success': True,
        'message': '注册成功',
        'role': account['role'],
        'name': account['display_name'],
        'plate': account.get('plate_number'),
    })


import pymysql


@app.route("/api/login", methods=["POST"])
def login():
    """账号密码登录（业主/管理员），或游客直通。需滑块验证。"""
    data = request.get_json()
    role = data.get('role', '').strip()
    username = data.get('username', '').strip()
    password = data.get('password', '').strip()
    challenge_id = data.get('challenge_id', '')

    # 游客直通（需滑块验证）
    if role == 'visitor':
        challenge = _captcha_challenges.get(challenge_id)
        if not challenge or not challenge.get('used'):
            return jsonify({'success': False, 'error': '请先完成滑块验证'}), 400
        return jsonify({
            'success': True,
            'role': 'visitor',
            'name': '临停访客',
            'plate': None,
        })

    # 滑块验证
    if challenge_id:
        challenge = _captcha_challenges.get(challenge_id)
        if not challenge or not challenge.get('used'):
            return jsonify({'success': False, 'error': '请先完成滑块验证'}), 400
    else:
        return jsonify({'success': False, 'error': '请先完成滑块验证'}), 400

    # 管理员 / 业主需验证账号密码
    if role not in ('owner', 'admin'):
        return jsonify({'success': False, 'error': '无效的角色'}), 400
    if not username or not password:
        return jsonify({'success': False, 'error': '请输入账号和密码'}), 400

    pw_hash = hashlib.sha256(password.encode()).hexdigest()
    try:
        conn = get_db()
        cursor = conn.cursor(pymysql.cursors.DictCursor)
        cursor.execute(
            "SELECT * FROM accounts WHERE username=%s AND password=%s AND role=%s",
            (username, pw_hash, role)
        )
        account = cursor.fetchone()
        cursor.close()
        conn.close()
    except Exception as e:
        return jsonify({'success': False, 'error': f'数据库错误: {str(e)}'}), 500

    if not account:
        return jsonify({'success': False, 'error': '账号或密码错误'}), 401

    return jsonify({
        'success': True,
        'role': account['role'],
        'name': account['display_name'],
        'plate': account.get('plate_number'),
    })


# ---------------------------------------------------------------------------
# 统计
# ---------------------------------------------------------------------------
@app.route("/api/stats")
def stats():
    return jsonify({'success': True, **get_today_stats()})


@app.route("/api/records")
def records():
    return jsonify({
        'success': True,
        'records': get_recent_records(20)
    })


@app.route("/api/rate_info")
def rate_info():
    return jsonify({'success': True, **RATE_INFO})


# ---------------------------------------------------------------------------
# 管理员：黑名单管理
# ---------------------------------------------------------------------------
@app.route("/api/admin/blacklist", methods=["GET"])
def admin_blacklist_list():
    return jsonify({'success': True, 'blacklist': blacklist_list()})


@app.route("/api/admin/blacklist", methods=["POST"])
def admin_blacklist_add():
    data = request.get_json()
    plate = data.get('plate_number', '').strip()
    reason = data.get('reason', '').strip()
    if not plate:
        return jsonify({'success': False, 'error': '请输入车牌号'}), 400
    ok = blacklist_add(plate, reason)
    if ok:
        return jsonify({'success': True, 'message': f'{plate} 已加入黑名单'})
    return jsonify({'success': False, 'error': f'{plate} 已在黑名单中'}), 400


@app.route("/api/admin/blacklist", methods=["DELETE"])
def admin_blacklist_remove():
    data = request.get_json()
    plate = data.get('plate_number', '').strip()
    if not plate:
        return jsonify({'success': False, 'error': '请输入车牌号'}), 400
    ok = blacklist_remove(plate)
    if ok:
        return jsonify({'success': True, 'message': f'{plate} 已移出黑名单'})
    return jsonify({'success': False, 'error': f'{plate} 不在黑名单中'}), 404


# ---------------------------------------------------------------------------
# 管理员：计费规则管理
# ---------------------------------------------------------------------------
@app.route("/api/admin/billing", methods=["GET"])
def admin_billing_get():
    row = billing_get()
    if row:
        return jsonify({'success': True, 'rules': row})
    return jsonify({'success': False, 'error': '无法读取计费规则'}), 500


@app.route("/api/admin/billing", methods=["POST"])
def admin_billing_update():
    data = request.get_json()
    field = data.get('field', '').strip()
    value = data.get('value')
    if not field or value is None:
        return jsonify({'success': False, 'error': '缺少 field 或 value'}), 400
    ok = billing_update(field, value)
    if ok:
        from parking_logic import reload_rates
        reload_rates()
        return jsonify({'success': True, 'message': '计费规则已更新', 'rules': billing_get()})
    return jsonify({'success': False, 'error': f'无效字段: {field}'}), 400


# ---------------------------------------------------------------------------
# 管理员：导出记录
# ---------------------------------------------------------------------------
import csv
import io
from flask import Response

@app.route("/api/admin/export/<kind>")
def admin_export(kind):
    """导出 CSV。kind: parking | payment"""
    if kind not in ('parking', 'payment'):
        return jsonify({'success': False, 'error': '无效类型'}), 400
    header, rows = get_all_records_csv(kind)
    out = io.StringIO()
    writer = csv.writer(out)
    writer.writerow(header)
    writer.writerows(rows)
    csv_content = out.getvalue()
    out.close()

    resp = Response(csv_content, mimetype='text/csv; charset=utf-8-sig')
    resp.headers['Content-Disposition'] = f'attachment; filename={kind}_records.csv'
    return resp


# ---------------------------------------------------------------------------
# 前端静态文件 (npm run build 后生效)
# ---------------------------------------------------------------------------
FRONTEND_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'frontend', 'dist')


@app.route('/')
def serve_index():
    if not os.path.exists(FRONTEND_DIR):
        return jsonify({'error': '前端未编译，请先执行 npm run build'}), 404
    return send_from_directory(FRONTEND_DIR, 'index.html')


@app.route('/assets/<path:filename>')
def serve_assets(filename):
    return send_from_directory(os.path.join(FRONTEND_DIR, 'assets'), filename)


@app.route('/<path:path>')
def serve_spa(path):
    """React SPA 回退：非 API 路由返回 index.html"""
    if path.startswith('api/'):
        return jsonify({'error': '接口不存在'}), 404
    if not os.path.exists(FRONTEND_DIR):
        return jsonify({'error': '前端未编译'}), 404
    if os.path.exists(os.path.join(FRONTEND_DIR, path)):
        return send_from_directory(FRONTEND_DIR, path)
    return send_from_directory(FRONTEND_DIR, 'index.html')


# ---------------------------------------------------------------------------
# 启动
# ---------------------------------------------------------------------------
if __name__ == "__main__":
    app.run(debug=False, host="0.0.0.0", port=5000)
