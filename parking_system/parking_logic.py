"""
停车场业务逻辑模块
入场、计费、缴费、出场等核心业务流程。
"""

from datetime import datetime, timedelta
from database import (
    check_owner, enter_parking, get_latest_record,
    get_last_visit, create_payment, mark_as_paid,
    complete_exit, blacklist_check, billing_get
)


# ---------------------------------------------------------------------------
# 计费规则（从 DB 加载，默认值保底）
# ---------------------------------------------------------------------------
RATE_INFO = {
    'free_minutes': 15,
    'day_rate': 5,
    'night_rate': 3,
    'day_start': 6,
    'day_end': 22,
    'description': '前15分钟免费，白天(06:00-22:00)5元/时，夜间(22:00-06:00)3元/时'
}


def reload_rates():
    """从数据库重新加载计费规则。"""
    row = billing_get()
    if row:
        RATE_INFO.update({
            'free_minutes': row['free_minutes'],
            'day_rate': row['day_rate'],
            'night_rate': row['night_rate'],
            'day_start': row['day_start'],
            'day_end': row['day_end'],
            'description': row['description'],
        })


def _is_daytime(dt):
    """判断时间是否在白天段 (06:00-22:00)。"""
    return RATE_INFO['day_start'] <= dt.hour < RATE_INFO['day_end']


def calculate_fee(enter_time):
    """
    按白天/夜间分段计费。
    返回 (total_fee, chargeable_minutes)。
    """
    free = RATE_INFO['free_minutes']
    exit_time = datetime.now()

    total_minutes = (exit_time - enter_time).total_seconds() / 60
    chargeable = max(0, total_minutes - free)

    if chargeable <= 0:
        return 0.0, 0

    # 逐小时遍历, 白天/夜间分别计费
    fee = 0.0
    cursor = enter_time

    while cursor < exit_time:
        hour_end = (cursor + timedelta(hours=1)).replace(minute=0, second=0, microsecond=0)
        if hour_end > exit_time:
            hour_end = exit_time
        if hour_end <= cursor:
            hour_end = exit_time

        hour_minutes = (hour_end - cursor).total_seconds() / 60
        if hour_minutes <= 0:
            break

        rate = RATE_INFO['day_rate'] if _is_daytime(cursor) else RATE_INFO['night_rate']
        fee += (hour_minutes / 60) * rate

        cursor = hour_end

    return round(fee, 2), int(chargeable)


# ---------------------------------------------------------------------------
# 入场
# ---------------------------------------------------------------------------
def handle_enter(plate_number, image_path):
    """处理车辆入场。"""
    # 黑名单检查
    if blacklist_check(plate_number):
        return {
            'action': 'blocked',
            'plate_number': plate_number,
            'is_owner': False,
            'blocked': True,
            'duplicate': False,
            'message': f'车辆 {plate_number} 在黑名单中，禁止入场',
        }

    # 检查是否已在场内
    existing = get_latest_record(plate_number)
    if existing:
        return {
            'action': 'duplicate',
            'plate_number': plate_number,
            'is_owner': bool(existing.get('is_owner')),
            'duplicate': True,
            'enter_time': existing['enter_time'].strftime("%Y-%m-%d %H:%M:%S"),
            'message': f'该车辆已于 {existing["enter_time"].strftime("%H:%M:%S")} 入场，无需重复登记',
        }

    owner = check_owner(plate_number)
    is_owner = owner is not None

    record_id = enter_parking(plate_number, image_path, is_owner)
    last_visit = get_last_visit(plate_number) if is_owner else None

    return {
        'action': 'enter',
        'plate_number': plate_number,
        'is_owner': is_owner,
        'owner_info': owner,
        'record_id': record_id,
        'last_visit': last_visit,
    }


def manual_enter(plate_number):
    """手动输入车牌入场（无图像文件）。"""
    # 黑名单检查
    if blacklist_check(plate_number):
        return {
            'action': 'blocked',
            'plate_number': plate_number,
            'is_owner': False,
            'blocked': True,
            'duplicate': False,
            'message': f'车辆 {plate_number} 在黑名单中，禁止入场',
        }

    existing = get_latest_record(plate_number)
    if existing:
        return {
            'action': 'duplicate',
            'plate_number': plate_number,
            'is_owner': bool(existing.get('is_owner')),
            'duplicate': True,
            'enter_time': existing['enter_time'].strftime("%Y-%m-%d %H:%M:%S"),
            'message': f'该车辆已于 {existing["enter_time"].strftime("%H:%M:%S")} 入场，无需重复登记',
        }

    owner = check_owner(plate_number)
    is_owner = owner is not None
    record_id = enter_parking(plate_number, '', is_owner)
    last_visit = get_last_visit(plate_number) if is_owner else None

    return {
        'action': 'enter',
        'plate_number': plate_number,
        'is_owner': is_owner,
        'owner_info': owner,
        'record_id': record_id,
        'last_visit': last_visit,
    }


# ---------------------------------------------------------------------------
# 缴费查询
# ---------------------------------------------------------------------------
def query_payment(plate_number):
    """查询车牌待缴费用。返回费用信息或错误。"""
    record = get_latest_record(plate_number)
    if not record:
        return {'error': '未找到该车辆的入场记录'}

    if record.get('is_owner'):
        return {
            'plate_number': plate_number,
            'is_owner': True,
            'enter_time': record['enter_time'].strftime("%Y-%m-%d %H:%M:%S"),
            'fee': 0.0,
            'status': record['status'],
            'message': '业主车辆免费通行',
            'need_pay': False,
        }

    enter_time = record['enter_time']
    fee, chargeable_minutes = calculate_fee(enter_time)
    total_minutes = int((datetime.now() - enter_time).total_seconds() / 60)

    return {
        'plate_number': plate_number,
        'record_id': record['id'],
        'is_owner': False,
        'enter_time': enter_time.strftime("%Y-%m-%d %H:%M:%S"),
        'total_minutes': total_minutes,
        'chargeable_minutes': chargeable_minutes,
        'fee': fee,
        'status': record['status'],
        'rate_info': RATE_INFO,
        'need_pay': record['status'] == 'parking' and fee > 0,
    }


# ---------------------------------------------------------------------------
# 确认缴费
# ---------------------------------------------------------------------------
def handle_payment(plate_number, amount):
    """确认缴费: 创建缴费记录, 标记停车记录为已缴费。"""
    record = get_latest_record(plate_number)
    if not record:
        return {'error': '未找到该车辆的入场记录'}

    if record['status'] == 'paid':
        return {'error': '该车辆已缴费，无需重复支付'}

    if record.get('is_owner'):
        return {'error': '业主车辆无需缴费'}

    # 验证金额
    expected_fee, _ = calculate_fee(record['enter_time'])
    if abs(amount - expected_fee) > 0.01:
        return {
            'error': f'缴费金额不一致: 应付 {expected_fee} 元, 实付 {amount} 元'
        }

    payment_id = create_payment(record['id'], plate_number, amount)
    mark_as_paid(record['id'])

    return {
        'success': True,
        'payment_id': payment_id,
        'plate_number': plate_number,
        'amount': amount,
        'message': '缴费成功',
    }


# ---------------------------------------------------------------------------
# 出场
# ---------------------------------------------------------------------------
def handle_exit(plate_number, image_path):
    """处理车辆出场: 校验缴费状态后放行。"""
    record = get_latest_record(plate_number)
    if not record:
        return {'error': '未找到该车辆的入场记录'}

    # 计算费用
    is_owner = bool(record['is_owner'])
    fee, chargeable = calculate_fee(record['enter_time']) if not is_owner else (0, 0)

    if record['status'] == 'parking' and not is_owner and fee > 0:
        # 需要缴费
        return {
            'need_pay': True,
            'plate_number': plate_number,
            'is_owner': is_owner,
            'fee': fee,
            'message': '请先完成缴费后再出场',
        }

    # 不需要缴费: 业主 / 免费时段 / 已缴费 → 直接放行
    enter_time = record['enter_time']
    duration_minutes = int((datetime.now() - enter_time).total_seconds() / 60)

    # 如果状态还是 parking 但免费, 直接补齐出场信息
    if record['status'] in ('parking', 'paid'):
        complete_exit(record['id'], image_path, duration_minutes, fee)
    # else: 已经是 completed, 无需操作

    return {
        'success': True,
        'action': 'exit',
        'plate_number': plate_number,
        'enter_time': enter_time.strftime("%Y-%m-%d %H:%M:%S"),
        'exit_time': datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        'duration_minutes': duration_minutes,
        'fee': fee,
        'is_owner': is_owner,
        'message': '缴费已完成，请通行' if record['status'] == 'paid' else '免费通行，一路顺风',
    }
