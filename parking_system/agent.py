"""
停车场智能语音助手模块 (Agent)
- 支持 DeepSeek API 函数调用 (Tool Calling) 查询数据库实时数据
- 无 API Key 时使用增强规则引擎回退（也能查询数据库）
"""
import os
import json

DEEPSEEK_API_KEY = os.getenv("DEEPSEEK_API_KEY", "")
DEEPSEEK_BASE_URL = os.getenv("DEEPSEEK_BASE_URL", "https://api.deepseek.com")

# 检查 API Key 是否有效
_api_key_valid = bool(DEEPSEEK_API_KEY and DEEPSEEK_API_KEY not in (
    "your_deepseek_api_key_here", "sk-your-deepseek-api-key", ""))

# =============================================================================
# 工具定义 (OpenAI Function Calling 兼容)
# =============================================================================
TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "query_parking_status",
            "description": "查询停车场实时车位状态：总车位数、已占用数、空余数、今日入场数",
            "parameters": {"type": "object", "properties": {}, "required": []}
        }
    },
    {
        "type": "function",
        "function": {
            "name": "query_vehicle_fee",
            "description": "查询指定车牌号的待缴停车费用、停车时长、是否业主等信息",
            "parameters": {
                "type": "object",
                "properties": {
                    "plate_number": {"type": "string", "description": "车牌号，如 京A12345"}
                },
                "required": ["plate_number"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "query_billing_rules",
            "description": "查询当前停车场的计费规则：免费时长、白天/夜间费率、时段划分",
            "parameters": {"type": "object", "properties": {}, "required": []}
        }
    },
    {
        "type": "function",
        "function": {
            "name": "query_owner_info",
            "description": "查询指定车牌号是否为业主及其详细信息",
            "parameters": {
                "type": "object",
                "properties": {
                    "plate_number": {"type": "string", "description": "车牌号，如 豫B60P70"}
                },
                "required": ["plate_number"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "query_parking_records",
            "description": "查询指定车牌号的最近停车记录（在场状态、入场时间、费用等）",
            "parameters": {
                "type": "object",
                "properties": {
                    "plate_number": {"type": "string", "description": "车牌号，如 京A12345"}
                },
                "required": ["plate_number"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "query_today_stats",
            "description": "查询今日停车统计数据：总收入、总车次、在场车辆数",
            "parameters": {"type": "object", "properties": {}, "required": []}
        }
    }
]

SYSTEM_PROMPT = """你是一个停车场智能语音助手，名叫"小泊"。你的特点：
1. 热情友好，像真人停车场管理员一样说话
2. 回复简洁，控制在2-3句话以内
3. 当用户询问车位、费用、业主信息等需要实时数据的问题时，必须先调用对应的工具函数获取最新数据，然后基于数据回复
4. 语气自然口语化，适当使用"哦""呢""啦"等语气词
5. 如果是业主，称呼"X先生/X女士"
6. 永远不要说"根据查询结果"或"系统显示"之类的机械用语，直接把数据自然地融入对话中
7. 你可以回答：车位状态、费用查询、计费规则、业主信息、停车记录等停车场相关问题"""

# =============================================================================
# 工具执行函数
# =============================================================================

def _exec_query_parking_status():
    from database import get_parking_status
    try:
        s = get_parking_status()
        return f"总车位{s['capacity']}个，已占用{s['occupied']}个，空余{s['available']}个，今日入场{s['today_entries']}辆"
    except Exception as e:
        return f"查询失败: {e}"


def _exec_query_vehicle_fee(plate_number):
    from parking_logic import query_payment
    try:
        r = query_payment(plate_number)
        if r.get('error'):
            return r['error']
        return json.dumps({
            'plate_number': r.get('plate_number'),
            'is_owner': r.get('is_owner', False),
            'enter_time': r.get('enter_time', ''),
            'total_minutes': r.get('total_minutes', 0),
            'chargeable_minutes': r.get('chargeable_minutes', 0),
            'fee': r.get('fee', 0),
            'status': r.get('status', ''),
            'need_pay': r.get('need_pay', False)
        }, ensure_ascii=False)
    except Exception as e:
        return f"查询失败: {e}"


def _exec_query_billing_rules():
    from database import billing_get
    try:
        row = billing_get()
        if row:
            return row.get('description',
                           f"前{row['free_minutes']}分免费,白天{row['day_rate']}元/时,夜间{row['night_rate']}元/时")
        return "无法获取计费规则"
    except Exception as e:
        return f"查询失败: {e}"


def _exec_query_owner_info(plate_number):
    from database import check_owner, normalize_plate
    try:
        owner = check_owner(plate_number)
        if owner:
            return f"业主车辆: {owner['owner_name']}, 电话: {owner['phone']}, 车牌: {owner['plate_number']}"
        return f"车牌 {normalize_plate(plate_number)} 不是业主车辆，为临时车辆"
    except Exception as e:
        return f"查询失败: {e}"


def _exec_query_parking_records(plate_number):
    from database import get_latest_record, normalize_plate
    try:
        r = get_latest_record(plate_number)
        if r:
            return json.dumps({
                'plate_number': r.get('plate_number'),
                'is_owner': bool(r.get('is_owner')),
                'enter_time': str(r.get('enter_time')),
                'status': r.get('status'),
                'duration_minutes': r.get('duration_minutes'),
                'fee': float(r.get('fee', 0))
            }, ensure_ascii=False, default=str)
        return f"未找到车牌 {normalize_plate(plate_number)} 的在停记录"
    except Exception as e:
        return f"查询失败: {e}"


def _exec_query_today_stats():
    from database import get_today_stats
    try:
        s = get_today_stats()
        return f"今日总车次{s['total']}辆，在场{s['parking']}辆，营收¥{s['revenue']:.1f}"
    except Exception as e:
        return f"查询失败: {e}"


TOOL_EXECUTORS = {
    "query_parking_status": _exec_query_parking_status,
    "query_vehicle_fee": _exec_query_vehicle_fee,
    "query_billing_rules": _exec_query_billing_rules,
    "query_owner_info": _exec_query_owner_info,
    "query_parking_records": _exec_query_parking_records,
    "query_today_stats": _exec_query_today_stats,
}

# =============================================================================
# DeepSeek API 调用
# =============================================================================

def _call_deepseek(messages, tools=None):
    """直接调用 DeepSeek API (OpenAI 兼容)。支持 tool calling。"""
    import urllib.request
    import urllib.error

    url = f"{DEEPSEEK_BASE_URL}/chat/completions"
    payload = {
        "model": "deepseek-chat",
        "messages": messages,
        "temperature": 0.8,
        "max_tokens": 400
    }
    if tools:
        payload["tools"] = tools
        payload["tool_choice"] = "auto"

    data = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(url, data=data, method="POST")
    req.add_header("Content-Type", "application/json")
    req.add_header("Authorization", f"Bearer {DEEPSEEK_API_KEY}")

    try:
        with urllib.request.urlopen(req, timeout=25) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        body = e.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"DeepSeek API 返回错误 {e.code}: {body[:200]}")
    except Exception as e:
        raise RuntimeError(f"DeepSeek API 请求失败: {str(e)}")


def _agent_tool_loop(messages, max_rounds=3):
    """
    Agent 工具调用循环:
    1. 向 LLM 发送消息 + 工具定义
    2. 如果 LLM 要求调用工具 → 执行工具 → 将结果追加到消息 → 回到步骤1
    3. 如果 LLM 直接回复文本 → 返回回复
    """
    for _ in range(max_rounds):
        result = _call_deepseek(messages, tools=TOOLS)
        choice = result["choices"][0]
        msg = choice["message"]

        # 检查是否有工具调用
        tool_calls = msg.get("tool_calls")
        if tool_calls:
            # 把 assistant（含 tool_calls）消息加入历史
            messages.append({
                "role": "assistant",
                "content": msg.get("content") or "",
                "tool_calls": tool_calls
            })

            for tc in tool_calls:
                func_name = tc["function"]["name"]
                func_args = json.loads(tc["function"]["arguments"])
                executor = TOOL_EXECUTORS.get(func_name)
                if executor:
                    try:
                        func_result = executor(**func_args) if func_args else executor()
                    except Exception as e:
                        func_result = f"工具执行失败: {e}"
                else:
                    func_result = f"未知工具: {func_name}"

                # 把工具结果加入消息
                messages.append({
                    "role": "tool",
                    "tool_call_id": tc["id"],
                    "content": func_result
                })

            continue  # 继续循环，让 LLM 基于工具结果生成回复

        # 纯文本回复
        return msg.get("content") or ""

    return ""

# =============================================================================
# 对外接口
# =============================================================================

def agent_reply_rag(scene, plate_number, owner_info=None, record_info=None):
    """入场/出场语音播报（优先 LLM，失败回退）"""
    context_parts = [f"场景: {scene}", f"车牌号: {plate_number}"]
    if owner_info:
        context_parts.append(
            f"业主: {owner_info.get('owner_name', '')}，电话: {owner_info.get('phone', '')}")
    if record_info:
        if scene == "enter":
            context_parts.append(f"上次来访: {record_info.get('last_visit', '首次')}")
        elif scene == "exit":
            context_parts.append(
                f"停车{record_info.get('duration_minutes', 0)}分钟，费用{record_info.get('fee', 0)}元")

    query = "\n".join(context_parts)

    if _api_key_valid:
        messages = [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": query}
        ]
        try:
            result = _call_deepseek(messages)
            return result["choices"][0]["message"]["content"]
        except Exception as e:
            print(f"[AGENT] LLM 调用失败: {e}，使用回退回复")

    return _enhanced_fallback(scene, plate_number, owner_info, record_info)


def chat_with_history(plate_number, user_message, history=None):
    """
    多轮对话 - 带工具调用的智能 Agent。
    优先 DeepSeek API (支持 function calling)，失败回退规则引擎。
    """
    # --- 途径1: DeepSeek Agent (带工具调用) ---
    if _api_key_valid:
        messages = [{"role": "system", "content": SYSTEM_PROMPT}]

        if history:
            for h in history[-10:]:
                role = "assistant" if h.get('role') == 'assistant' else "user"
                messages.append({"role": role, "content": h['content']})

        messages.append({"role": "user",
                         "content": f"用户车牌号: {plate_number}\n用户说: {user_message}"})

        try:
            reply = _agent_tool_loop(messages)
            if reply:
                return reply
        except Exception as e:
            print(f"[AGENT] Tool Loop 失败: {e}，使用回退")

    # --- 途径2: 增强规则引擎 (也能查数据库) ---
    return _chat_fallback(plate_number, user_message)

# =============================================================================
# 回退系统
# =============================================================================

def _enhanced_fallback(scene, plate_number, owner_info=None, record_info=None):
    """入场/出场语音播报回退"""
    import random
    if scene == "enter":
        if owner_info:
            name = owner_info.get('owner_name', '车主')
            last = record_info.get('last_visit', '首次') if record_info else '首次'
            tpl = [
                f"{name}您好，欢迎回家！这是您{last}来访，道闸已开启，请慢行入库。",
                f"{name}回来啦！{last}没见了呢，车位给您留着呢，一路辛苦了。",
                f"欢迎{name}！{last}来访，系统已自动识别，祝您停车愉快。",
            ]
            return random.choice(tpl)
        else:
            tpl = [
                f"临时车辆{plate_number}，欢迎光临！前15分钟免费，白天5元/小时，夜间3元/小时。",
                f"您好{plate_number}，欢迎来到本停车场！免费15分钟，超时按小时计费哦。",
                f"欢迎{plate_number}！临时车15分钟内免费，超时白天5元/时、夜间3元/时。",
            ]
            return random.choice(tpl)
    elif scene == "exit":
        if record_info:
            dur = record_info.get('duration_minutes', 0)
            fee = record_info.get('fee', 0)
            if fee > 0:
                tpl = [
                    f"您已停车{dur}分钟，费用{fee}元，请扫码支付后离场，谢谢！",
                    f"停车{dur}分钟，收费{fee}元，请完成支付后再出场哦。",
                ]
            else:
                tpl = [
                    f"业主车辆，停车{dur}分钟免费，一路平安，下次见！",
                    f"业主您好，停车免费，已为您开闸，路上小心！",
                ]
            return random.choice(tpl) if tpl else f"停车{dur}分钟，费用{fee}元。"
    return "小泊为您服务！"

# 别名，兼容旧调用
enhanced_fallback = _enhanced_fallback


def _chat_fallback(plate_number, user_message):
    """增强聊天回退 - 也能查询数据库实时数据"""
    import random
    msg = user_message.lower()

    # ---- 车位状态（查询数据库）----
    if any(w in msg for w in ['车位', '空位', '满了', '停车位', '有没有', '占用', '空余']):
        try:
            s = _exec_query_parking_status()
            replies = [
                f"当前{s}哦。",
                f"实时情况：{s}，不紧张呢。",
            ]
        except Exception:
            replies = ["抱歉，暂时无法获取车位信息，请稍后再试。"]
        return random.choice(replies)

    # ---- 费用查询（查询数据库）----
    if any(w in msg for w in ['费用', '收费', '多少钱', '价格', '怎么算', '费率', '计费']):
        # 如果提到了具体车牌，查费用
        import re
        plate_match = re.search(r'[京津沪渝冀豫云辽黑湘皖鲁新苏浙赣鄂桂甘晋蒙陕吉闽贵粤青藏川宁琼][A-Z][A-Z0-9]{4,6}', user_message.upper())
        if plate_match:
            try:
                result = _exec_query_vehicle_fee(plate_match.group())
                import json as _json
                info = _json.loads(result) if result.startswith('{') else None
                if info and not info.get('error'):
                    if info['is_owner']:
                        replies = [f"车牌 {info['plate_number']} 是业主车辆，停车免费哦！"]
                    elif info.get('need_pay'):
                        replies = [f"车牌 {info['plate_number']} 已停车{info['total_minutes']}分钟，待缴费用 ¥{info['fee']}，请尽快缴费。"]
                    else:
                        replies = [f"车牌 {info['plate_number']} 当前无需缴费。"]
                    return random.choice(replies)
            except Exception:
                pass

        # 通用计费规则查询
        try:
            desc = _exec_query_billing_rules()
            replies = [f"计费规则：{desc}。"]
        except Exception:
            replies = ["停车收费标准：前15分钟免费，白天(06:00-22:00) ¥5/小时，夜间(22:00-06:00) ¥3/小时。业主免费哦！"]
        return random.choice(replies)

    # ---- 业主查询（查数据库）----
    if any(w in msg for w in ['业主', '月卡', '年卡', '会员', 'vip', '是不是', '我的车']):
        if plate_number:
            try:
                info = _exec_query_owner_info(plate_number)
                if '不是' in info:
                    replies = [f"{info}，按临时车辆标准收费哦。"]
                else:
                    replies = [f"{info}，享受免费停车服务！"]
                return random.choice(replies)
            except Exception:
                pass
        replies = [
            "业主车辆系统会自动识别，进出免费，无需额外操作。",
            "业主车辆享受免费停车服务，系统会自动识别您的车牌！",
        ]
        return random.choice(replies)

    # ---- 今日统计（查数据库）----
    if any(w in msg for w in ['今天', '今日', '统计', '营收', '收入', '多少车']):
        try:
            s = _exec_query_today_stats()
            replies = [f"{s}。", f"今日数据：{s}。"]
        except Exception:
            replies = ["抱歉，暂时无法获取统计数据。"]
        return random.choice(replies)

    # ---- 我的停车记录（查数据库）----
    if any(w in msg for w in ['我的', '记录', '什么时候', '停了多久', '我的车']):
        if plate_number:
            try:
                import json as _json
                result = _exec_query_parking_records(plate_number)
                info = _json.loads(result) if result.startswith('{') else None
                if info and not info.get('error'):
                    status_map = {'parking': '在停', 'paid': '已缴费', 'completed': '已出场'}
                    st = status_map.get(info['status'], info['status'])
                    replies = [
                        f"您的车辆 {info['plate_number']} 当前状态：{st}，入场时间 {str(info['enter_time'])[:16]}。",
                        f"车牌 {info['plate_number']}，{st}中，已停{info.get('duration_minutes','?')}分钟。",
                    ]
                    return random.choice(replies)
            except Exception:
                pass
        replies = ["您可以在「停车缴费」页面输入车牌号查看详细停车记录哦。"]
        return random.choice(replies)

    # ---- 入场相关 ----
    if any(w in msg for w in ['入场', '怎么进', '进来', '登记', '报到']):
        replies = [
            "您可以通过「入场登记」页面上传车辆照片自动识别车牌，也可以用键盘手动输入车牌号完成入场登记。",
            "入场流程：拍照或输入车牌 → 系统自动识别 → 道闸开启。很简单哦！",
        ]
        return random.choice(replies)

    # ---- 缴费相关 ----
    if any(w in msg for w in ['缴费', '支付', '付钱', '买单', '结账']):
        replies = [
            "请前往「停车缴费」页面，输入车牌号查询费用后完成缴费。支持扫码支付。",
            "缴费在「停车缴费」页面操作哦，输入您的车牌号就能看到费用啦。",
        ]
        return random.choice(replies)

    # ---- 出场相关 ----
    if any(w in msg for w in ['出场', '离开', '出去', '走', '开走']):
        replies = [
            "请前往「车辆出场」页面上传出场照片，系统会自动校验缴费状态后放行。",
            "出场时记得拍照上传哦，已缴费的车辆会自动开闸放行。",
        ]
        return random.choice(replies)

    # ---- 问候 ----
    if any(w in msg for w in ['你好', 'hello', 'hi', '嗨', '在吗', 'halo']):
        if plate_number:
            replies = [
                f"您好！我是小泊，SmartPark 智能助手。车牌 {plate_number} 已记录，有什么可以帮您的？",
                f"嗨～我是小泊！欢迎使用停车场智能服务，需要我帮您什么吗？",
            ]
        else:
            replies = [
                "您好！我是小泊，SmartPark 智能助手，有什么可以帮您的？",
                "嗨！我是小泊，停车场的智能小管家，请问您需要什么帮助？",
            ]
        return random.choice(replies)

    # ---- 充电桩 ----
    if any(w in msg for w in ['充电', '电车', '电动车', '新能源']):
        replies = [
            "充电桩在B区负一层，共20个快充桩，扫码即可充电，非常方便哦。",
            "电动车不用担心，B区负一层有20个快充桩，随到随充！",
        ]
        return random.choice(replies)

    # ---- 停车场信息 ----
    if any(w in msg for w in ['几层', '楼层', '区域', 'a区', 'b区', 'c区']):
        replies = [
            "停车场共3层：A区靠近商场入口，B区靠近电梯且有充电桩，C区是露天车位。C区夜间22:00-6:00关闭。",
            "我们有三层：A区离商场最近，B区方便乘电梯还有充电桩，C区露天。您想去哪层？",
        ]
        return random.choice(replies)

    # ---- 时间 ----
    if any(w in msg for w in ['几点', '开门', '关门', '时间', '营业']):
        replies = [
            "停车场24小时开放哦！不过C区露天车位在夜间22:00到早上6:00会关闭。",
            "我们是24小时停车场，随时可以进出。",
        ]
        return random.choice(replies)

    # ---- 帮助 ----
    if any(w in msg for w in ['帮助', 'help', '功能', '能干嘛', '怎么用']):
        replies = [
            "我可以帮您：查车位、查费用、查费率、查业主信息、统计今日数据。尽管问我吧！",
            "小泊能帮您：查车位状态、查车辆费用、查计费规则、查业主信息、统计营收～",
        ]
        return random.choice(replies)

    # ---- 感谢/再见 ----
    if any(w in msg for w in ['谢谢', '感谢', '再见', '拜拜', 'bye', 'thank']):
        replies = [
            "不客气！祝您出行愉快，小泊随时为您服务～",
            "再见啦！路上注意安全，下次见！",
            "很高兴能帮到您，有需要随时找我哦～",
        ]
        return random.choice(replies)

    # ---- 通用回复 ----
    general_replies = [
        "收到您的消息。您可以问我车位状态、费用查询、计费规则、业主信息等问题哦。",
        "好的，我记下了。需要我帮您查车位、查费用或者统计今日数据吗？",
        "了解啦！作为停车场助手，我可以帮您查实时车位、车辆费用等，尽管问～",
    ]
    return random.choice(general_replies)


# =============================================================================
# RAG 向量知识库（可选，需要 sentence-transformers + numpy）
# =============================================================================
try:
    import numpy as np
    _np_ok = True
except Exception:
    _np_ok = False
    np = None

try:
    from langchain_community.embeddings import HuggingFaceEmbeddings
    _embeddings_available = True
except Exception:
    _embeddings_available = False

_embeddings = None
_knowledge_docs = []
_knowledge_vectors = None


def init_knowledge_base(owners_data):
    """语义向量知识库（可选）"""
    if not _embeddings_available or not _np_ok:
        print("[INFO] 向量知识库跳过（依赖不可用）")
        return
    global _knowledge_docs, _knowledge_vectors
    if _knowledge_docs:
        return

    _knowledge_docs = [
        "停车场收费标准：前15分钟免费，白天(06:00-22:00)5元/时，夜间(22:00-06:00)3元/时。",
        "停车场共3层，A区靠商场入口，B区靠电梯，C区露天。",
        "业主车辆自动识别抬杆进场，临时车辆需取卡。",
        "停车场24小时开放，夜间22:00-06:00 C区关闭。",
        "电动车充电桩位于B区负一层，共20个快充桩，扫码充电。",
    ]
    for owner in owners_data:
        _knowledge_docs.append(
            f"业主 {owner.get('owner_name','')}，车牌 {owner.get('plate_number','')}，电话 {owner.get('phone','')}")

    emb = get_embeddings()
    _knowledge_vectors = np.array(emb.embed_documents(_knowledge_docs))
    print(f"[RAG] 知识库初始化完成, {len(_knowledge_docs)} 条, 维度 {_knowledge_vectors.shape[1]}")


def get_embeddings():
    global _embeddings
    if not _embeddings_available:
        return None
    if _embeddings is None:
        _embeddings = HuggingFaceEmbeddings(
            model_name="shibing624/text2vec-base-chinese",
            model_kwargs={'device': 'cpu'},
            encode_kwargs={'normalize_embeddings': True}
        )
    return _embeddings


def search_knowledge(query, k=3):
    """语义检索"""
    if _knowledge_vectors is None or not _np_ok:
        return ""
    try:
        emb = get_embeddings()
        query_vec = np.array(emb.embed_query(query)).reshape(1, -1)
        sims = np.dot(query_vec, _knowledge_vectors.T)[0]
        top = np.argsort(sims)[-k:][::-1]
        results = [_knowledge_docs[i] for i in top if sims[i] > 0.3]
        return "\n".join(results) if results else ""
    except Exception:
        return ""
