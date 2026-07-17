"""
数据库操作模块 (MySQL)
所有对 MySQL 的读写操作封装在此文件中。
"""

import pymysql
import re
from datetime import datetime, timedelta
from config import DB_CONFIG


def normalize_plate(plate):
    """归一化车牌号：转大写、去除分隔符。"""
    if not plate:
        return ''
    plate = plate.upper()
    return re.sub(r'[·\-\s]', '', plate)


def get_db():
    """获取数据库连接 (每次调用返回新连接, 用完需关闭)。"""
    return pymysql.connect(**DB_CONFIG)


def init_db():
    """初始化数据库表结构 (首次启动时调用)。"""
    conn = get_db()
    cursor = conn.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS owners (
            id          INT AUTO_INCREMENT PRIMARY KEY,
            plate_number VARCHAR(20) NOT NULL UNIQUE,
            owner_name  VARCHAR(50) NOT NULL,
            phone       VARCHAR(20),
            created_at  DATETIME DEFAULT CURRENT_TIMESTAMP
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS parking_records (
            id               INT AUTO_INCREMENT PRIMARY KEY,
            plate_number     VARCHAR(20) NOT NULL,
            enter_image_path VARCHAR(500),
            exit_image_path  VARCHAR(500),
            is_owner         TINYINT(1) DEFAULT 0,
            enter_time       DATETIME DEFAULT CURRENT_TIMESTAMP,
            exit_time        DATETIME,
            duration_minutes INT,
            fee              DECIMAL(10,2) DEFAULT 0.00,
            status           VARCHAR(20) NOT NULL DEFAULT 'parking',
            INDEX idx_plate (plate_number),
            INDEX idx_status (status)
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS payment_records (
            id           INT AUTO_INCREMENT PRIMARY KEY,
            record_id    INT NOT NULL,
            plate_number VARCHAR(20) NOT NULL,
            amount       DECIMAL(10,2) NOT NULL,
            pay_time     DATETIME DEFAULT CURRENT_TIMESTAMP,
            INDEX idx_record (record_id),
            INDEX idx_plate (plate_number),
            FOREIGN KEY (record_id) REFERENCES parking_records(id)
                ON DELETE CASCADE ON UPDATE CASCADE
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS chat_history (
            id           INT AUTO_INCREMENT PRIMARY KEY,
            plate_number VARCHAR(20),
            role         VARCHAR(20) NOT NULL,
            content      TEXT NOT NULL,
            created_at   DATETIME DEFAULT CURRENT_TIMESTAMP,
            INDEX idx_plate (plate_number)
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
    """)

    # 黑名单表
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS blacklist (
            id           INT AUTO_INCREMENT PRIMARY KEY,
            plate_number VARCHAR(20) NOT NULL UNIQUE,
            reason       VARCHAR(200),
            created_at   DATETIME DEFAULT CURRENT_TIMESTAMP,
            INDEX idx_plate (plate_number)
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
    """)

    # 计费规则表（单行配置）
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS billing_rules (
            id           INT PRIMARY KEY DEFAULT 1,
            free_minutes INT NOT NULL DEFAULT 15,
            day_rate     INT NOT NULL DEFAULT 5,
            night_rate   INT NOT NULL DEFAULT 3,
            day_start    INT NOT NULL DEFAULT 6,
            day_end      INT NOT NULL DEFAULT 22,
            CHECK (id = 1)
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
    """)
    cursor.execute("SELECT COUNT(*) FROM billing_rules")
    if cursor.fetchone()[0] == 0:
        from config import DEFAULT_RATE
        cursor.execute(
            """INSERT INTO billing_rules (id, free_minutes, day_rate, night_rate, day_start, day_end)
               VALUES (1, %s, %s, %s, %s, %s)""",
            (DEFAULT_RATE['free_minutes'], DEFAULT_RATE['day_rate'],
             DEFAULT_RATE['night_rate'], DEFAULT_RATE['day_start'], DEFAULT_RATE['day_end'])
        )

    # 账号表（管理员/业主登录）
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS accounts (
            id           INT AUTO_INCREMENT PRIMARY KEY,
            username     VARCHAR(50) NOT NULL UNIQUE,
            password     VARCHAR(64) NOT NULL,
            role         VARCHAR(20) NOT NULL,
            display_name VARCHAR(50) DEFAULT '',
            plate_number VARCHAR(20) DEFAULT NULL,
            created_at   DATETIME DEFAULT CURRENT_TIMESTAMP
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
    """)
    cursor.execute("SELECT COUNT(*) FROM accounts")
    if cursor.fetchone()[0] == 0:
        import hashlib
        accounts_seed = [
            ('admin', hashlib.sha256('admin123'.encode()).hexdigest(), 'admin', '系统管理员', None),
            ('zhang', hashlib.sha256('owner123'.encode()).hexdigest(), 'owner', '张先生', '豫B60P70'),
            ('li', hashlib.sha256('owner123'.encode()).hexdigest(), 'owner', '李女士', '豫AH6X21'),
        ]
        cursor.executemany(
            "INSERT INTO accounts (username, password, role, display_name, plate_number) VALUES (%s, %s, %s, %s, %s)",
            accounts_seed
        )

    # 邮箱验证表
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS email_verifications (
            id               INT AUTO_INCREMENT PRIMARY KEY,
            email            VARCHAR(100) NOT NULL,
            username         VARCHAR(50) NOT NULL,
            password         VARCHAR(64) NOT NULL,
            role             VARCHAR(20) NOT NULL DEFAULT 'owner',
            display_name     VARCHAR(50) DEFAULT '',
            plate_number     VARCHAR(20) DEFAULT NULL,
            verification_code VARCHAR(6) NOT NULL,
            expires_at       DATETIME NOT NULL,
            verified         TINYINT(1) DEFAULT 0,
            created_at       DATETIME DEFAULT CURRENT_TIMESTAMP,
            INDEX idx_email (email),
            INDEX idx_code (verification_code)
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
    """)

    conn.commit()
    cursor.close()
    conn.close()


def seed_owners():
    """预置业主数据 (仅首次)。"""
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT COUNT(*) FROM owners")
    if cursor.fetchone()[0] == 0:
        owners = [
            ("豫B60P70", "张先生", "13800001111"),
            ("豫AH6X21", "李女士", "13800002222"),
            ("京A88888", "王先生", "13800003333"),
            ("沪B12345", "赵女士", "13800004444"),
        ]
        cursor.executemany(
            "INSERT INTO owners (plate_number, owner_name, phone) VALUES (%s, %s, %s)",
            owners
        )
        conn.commit()
    cursor.close()
    conn.close()


# ---------------------------------------------------------------------------
# 车主查询
# ---------------------------------------------------------------------------
def check_owner(plate_number):
    """查业主信息, 返回 dict 或 None。"""
    plate_number = normalize_plate(plate_number)
    conn = get_db()
    cursor = conn.cursor(pymysql.cursors.DictCursor)
    cursor.execute(
        "SELECT * FROM owners WHERE plate_number = %s", (plate_number,)
    )
    row = cursor.fetchone()
    cursor.close()
    conn.close()
    return row


def get_all_owners():
    """获取所有业主列表。"""
    conn = get_db()
    cursor = conn.cursor(pymysql.cursors.DictCursor)
    cursor.execute("SELECT * FROM owners")
    rows = cursor.fetchall()
    cursor.close()
    conn.close()
    return rows


# ---------------------------------------------------------------------------
# 停车记录
# ---------------------------------------------------------------------------
def enter_parking(plate_number, image_path, is_owner):
    """创建入场记录。"""
    plate_number = normalize_plate(plate_number)
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute(
        """INSERT INTO parking_records
           (plate_number, enter_image_path, is_owner, status)
           VALUES (%s, %s, %s, 'parking')""",
        (plate_number, image_path, int(is_owner))
    )
    record_id = cursor.lastrowid
    conn.commit()
    cursor.close()
    conn.close()
    return record_id


def get_latest_record(plate_number):
    """获取某车牌最近一条在停记录。"""
    plate_number = normalize_plate(plate_number)
    conn = get_db()
    cursor = conn.cursor(pymysql.cursors.DictCursor)
    cursor.execute(
        """SELECT * FROM parking_records
           WHERE plate_number = %s AND status = 'parking'
           ORDER BY enter_time DESC LIMIT 1""",
        (plate_number,)
    )
    row = cursor.fetchone()
    cursor.close()
    conn.close()
    return row


def get_record_by_id(record_id):
    """按 ID 获取停车记录。"""
    conn = get_db()
    cursor = conn.cursor(pymysql.cursors.DictCursor)
    cursor.execute("SELECT * FROM parking_records WHERE id = %s", (record_id,))
    row = cursor.fetchone()
    cursor.close()
    conn.close()
    return row


def mark_as_paid(record_id):
    """标记停车记录为已缴费。"""
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute(
        "UPDATE parking_records SET status = 'paid' WHERE id = %s",
        (record_id,)
    )
    conn.commit()
    cursor.close()
    conn.close()


def direct_release(record_id):
    """管理员直接放行: 将 parking/paid 状态的记录直接设为 completed。"""
    conn = get_db()
    cursor = conn.cursor()
    from datetime import datetime as dt
    cursor.execute(
        """UPDATE parking_records
           SET exit_time = %s, status = 'completed'
           WHERE id = %s AND status IN ('parking', 'paid')""",
        (datetime.now().strftime("%Y-%m-%d %H:%M:%S"), record_id)
    )
    affected = cursor.rowcount
    conn.commit()
    cursor.close()
    conn.close()
    return affected > 0


def complete_exit(record_id, exit_image_path, duration_minutes, fee):
    """完成出场: 写入出场时间、时长、费用, 状态改为 completed。"""
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute(
        """UPDATE parking_records
           SET exit_image_path = %s, exit_time = %s,
               duration_minutes = %s, fee = %s, status = 'completed'
           WHERE id = %s""",
        (exit_image_path, datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
         duration_minutes, fee, record_id)
    )
    conn.commit()
    cursor.close()
    conn.close()


def get_recent_records(limit=20):
    """获取最近停车记录。"""
    conn = get_db()
    cursor = conn.cursor(pymysql.cursors.DictCursor)
    cursor.execute(
        "SELECT * FROM parking_records ORDER BY enter_time DESC LIMIT %s",
        (limit,)
    )
    rows = cursor.fetchall()
    cursor.close()
    conn.close()
    return rows


def get_last_visit(plate_number):
    """获取上次来访描述 (用于业主欢迎语)。"""
    plate_number = normalize_plate(plate_number)
    conn = get_db()
    cursor = conn.cursor(pymysql.cursors.DictCursor)
    cursor.execute(
        """SELECT enter_time FROM parking_records
           WHERE plate_number = %s AND status = 'completed'
           ORDER BY enter_time DESC LIMIT 1""",
        (plate_number,)
    )
    row = cursor.fetchone()
    cursor.close()
    conn.close()

    if not row:
        return "首次"

    enter_time = row['enter_time']
    now = datetime.now()
    diff = now - enter_time
    if diff.days == 0:
        return "今天早些时候"
    elif diff.days == 1:
        return "昨天"
    elif diff.days < 7:
        return f"{diff.days}天前"
    elif diff.days < 30:
        return f"{diff.days // 7}周前"
    return f"{diff.days}天前"


# ---------------------------------------------------------------------------
# 缴费记录
# ---------------------------------------------------------------------------
def create_payment(record_id, plate_number, amount):
    """创建缴费记录。"""
    plate_number = normalize_plate(plate_number)
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute(
        """INSERT INTO payment_records (record_id, plate_number, amount)
           VALUES (%s, %s, %s)""",
        (record_id, plate_number, amount)
    )
    payment_id = cursor.lastrowid
    conn.commit()
    cursor.close()
    conn.close()
    return payment_id


# ---------------------------------------------------------------------------
# 统计数据
# ---------------------------------------------------------------------------
def get_today_stats():
    """今日统计。"""
    conn = get_db()
    cursor = conn.cursor(pymysql.cursors.DictCursor)
    today = datetime.now().strftime("%Y-%m-%d")

    cursor.execute(
        "SELECT COUNT(*) AS total FROM parking_records WHERE DATE(enter_time) = %s",
        (today,)
    )
    total = cursor.fetchone()['total']

    cursor.execute(
        """SELECT COUNT(*) AS parking FROM parking_records
           WHERE DATE(enter_time) = %s AND status IN ('parking', 'paid')""",
        (today,)
    )
    parking = cursor.fetchone()['parking']

    cursor.execute(
        "SELECT COALESCE(SUM(fee), 0) AS revenue FROM parking_records WHERE DATE(enter_time) = %s",
        (today,)
    )
    revenue = float(cursor.fetchone()['revenue'])

    cursor.close()
    conn.close()
    return {'total': total, 'parking': parking, 'revenue': revenue}


def get_occupancy_trend(days=14):
    """获取过去 N 天的每日入场车次和占用率。"""
    conn = get_db()
    cursor = conn.cursor(pymysql.cursors.DictCursor)
    cursor.execute("""
        SELECT DATE(enter_time) AS date,
               COUNT(*) AS daily_entries,
               SUM(CASE WHEN status IN ('parking','paid') THEN 1 ELSE 0 END) AS still_parked
        FROM parking_records
        WHERE enter_time >= DATE_SUB(CURDATE(), INTERVAL %s DAY)
        GROUP BY DATE(enter_time)
        ORDER BY date ASC
    """, (days,))
    rows = cursor.fetchall()
    cursor.close()
    conn.close()

    from config import PARKING_CAPACITY
    result = []
    for row in rows:
        d = row['date']
        if isinstance(d, datetime):
            d = d.strftime('%m-%d')
        else:
            d = str(d)[5:]
        entries = row['daily_entries']
        rate = round(min(100, entries / PARKING_CAPACITY * 100), 1)
        result.append({
            'date': d,
            'entries': entries,
            'rate': rate,
        })
    return result


def get_parking_status():
    """获取停车场实时状态：总车位、占用数、空余数。"""
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute(
        "SELECT COUNT(*) FROM parking_records WHERE status IN ('parking', 'paid')"
    )
    occupied = cursor.fetchone()[0]

    cursor.execute(
        "SELECT COUNT(*) FROM parking_records WHERE DATE(enter_time) = CURDATE()"
    )
    today_entries = cursor.fetchone()[0]

    cursor.close()
    conn.close()

    from config import PARKING_CAPACITY
    return {
        'capacity': PARKING_CAPACITY,
        'occupied': occupied,
        'available': max(0, PARKING_CAPACITY - occupied),
        'today_entries': today_entries,
    }


# ---------------------------------------------------------------------------
# 对话历史
# ---------------------------------------------------------------------------
def save_chat(plate_number, role, content):
    """保存对话记录。"""
    plate_number = normalize_plate(plate_number)
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute(
        "INSERT INTO chat_history (plate_number, role, content) VALUES (%s, %s, %s)",
        (plate_number, role, content)
    )
    conn.commit()
    cursor.close()
    conn.close()


# ---------------------------------------------------------------------------
# 黑名单
# ---------------------------------------------------------------------------
def blacklist_add(plate_number, reason=""):
    """添加黑名单。"""
    plate = normalize_plate(plate_number)
    conn = get_db()
    cursor = conn.cursor()
    try:
        cursor.execute(
            "INSERT INTO blacklist (plate_number, reason) VALUES (%s, %s)",
            (plate, reason)
        )
        conn.commit()
        ok = True
    except pymysql.err.IntegrityError:
        ok = False
    cursor.close()
    conn.close()
    return ok


def blacklist_remove(plate_number):
    """移除黑名单。"""
    plate = normalize_plate(plate_number)
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM blacklist WHERE plate_number = %s", (plate,))
    removed = cursor.rowcount > 0
    conn.commit()
    cursor.close()
    conn.close()
    return removed


def blacklist_list():
    """获取黑名单列表。"""
    conn = get_db()
    cursor = conn.cursor(pymysql.cursors.DictCursor)
    cursor.execute("SELECT * FROM blacklist ORDER BY created_at DESC")
    rows = cursor.fetchall()
    cursor.close()
    conn.close()
    return rows


def blacklist_check(plate_number):
    """检查是否在黑名单中，返回 True/False。"""
    plate = normalize_plate(plate_number)
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT COUNT(*) FROM blacklist WHERE plate_number = %s", (plate,))
    blocked = cursor.fetchone()[0] > 0
    cursor.close()
    conn.close()
    return blocked


# ---------------------------------------------------------------------------
# 计费规则
# ---------------------------------------------------------------------------
def billing_get():
    """获取当前计费规则。"""
    conn = get_db()
    cursor = conn.cursor(pymysql.cursors.DictCursor)
    cursor.execute("SELECT * FROM billing_rules WHERE id = 1")
    row = cursor.fetchone()
    cursor.close()
    conn.close()
    if row:
        row['description'] = (
            f"前{row['free_minutes']}分钟免费，"
            f"白天({row['day_start']:02d}:00-{row['day_end']:02d}:00)"
            f"{row['day_rate']}元/时，"
            f"夜间({row['day_end']:02d}:00-{row['day_start']:02d}:00)"
            f"{row['night_rate']}元/时"
        )
    return row


def billing_update(field, value):
    """更新单个计费字段。field: free_minutes/day_rate/night_rate/day_start/day_end"""
    valid = {'free_minutes', 'day_rate', 'night_rate', 'day_start', 'day_end'}
    if field not in valid:
        return False
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute(
        f"UPDATE billing_rules SET {field} = %s WHERE id = 1",
        (int(value),)
    )
    conn.commit()
    cursor.close()
    conn.close()
    return True


# ---------------------------------------------------------------------------
# 导出
# ---------------------------------------------------------------------------
def get_all_records_csv(kind='all'):
    """
    导出记录。kind: 'parking' | 'payment' | 'all'
    返回 (header, rows) 用于生成 CSV。
    """
    conn = get_db()
    cursor = conn.cursor(pymysql.cursors.DictCursor)

    if kind == 'payment':
        cursor.execute("""
            SELECT p.id, p.record_id, p.plate_number, p.amount, p.pay_time,
                   r.enter_time, r.is_owner
            FROM payment_records p
            LEFT JOIN parking_records r ON p.record_id = r.id
            ORDER BY p.pay_time DESC LIMIT 500
        """)
        header = ['缴费ID', '停车记录ID', '车牌号', '金额', '缴费时间', '入场时间', '业主']
        rows = [(
            r['id'], r['record_id'], r['plate_number'], r['amount'],
            str(r['pay_time']), str(r.get('enter_time', '')), '是' if r.get('is_owner') else '否'
        ) for r in cursor.fetchall()]
    else:
        cursor.execute("""
            SELECT * FROM parking_records ORDER BY enter_time DESC LIMIT 500
        """)
        header = ['ID', '车牌号', '入场图片', '出场图片', '业主', '入场时间', '出场时间', '时长(分)', '费用', '状态']
        rows = [(
            r['id'], r['plate_number'],
            r.get('enter_image_path', ''), r.get('exit_image_path', ''),
            '是' if r.get('is_owner') else '否',
            str(r['enter_time']), str(r.get('exit_time') or ''),
            r.get('duration_minutes', ''), r.get('fee', ''),
            r['status']
        ) for r in cursor.fetchall()]

    cursor.close()
    conn.close()
    return header, rows


def check_username_exists(username):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT COUNT(*) FROM accounts WHERE username = %s", (username,))
    exists = cursor.fetchone()[0] > 0
    cursor.close()
    conn.close()
    return exists


def check_email_registered(email):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT COUNT(*) FROM accounts WHERE username IN (
            SELECT username FROM email_verifications WHERE email = %s AND verified = 1
        )
    """, (email,))
    bound = cursor.fetchone()[0] > 0
    if not bound:
        cursor.execute("SELECT COUNT(*) FROM email_verifications WHERE email = %s AND verified = 1", (email,))
        bound = cursor.fetchone()[0] > 0
    cursor.close()
    conn.close()
    return bound


def create_pending_registration(email, username, password_hash, role, display_name, plate_number, code):
    from datetime import datetime, timedelta
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute(
        """INSERT INTO email_verifications
           (email, username, password, role, display_name, plate_number, verification_code, expires_at)
           VALUES (%s, %s, %s, %s, %s, %s, %s, %s)""",
        (email, username, password_hash, role, display_name, plate_number,
         code, datetime.now() + timedelta(minutes=5))
    )
    conn.commit()
    cursor.close()
    conn.close()


def verify_email_and_create_account(code):
    from datetime import datetime
    conn = get_db()
    cursor = conn.cursor(pymysql.cursors.DictCursor)
    cursor.execute(
        """SELECT * FROM email_verifications
           WHERE verification_code = %s AND verified = 0 AND expires_at > %s
           ORDER BY created_at DESC LIMIT 1""",
        (code, datetime.now())
    )
    row = cursor.fetchone()
    if not row:
        cursor.close()
        conn.close()
        return None

    cursor.execute(
        "UPDATE email_verifications SET verified = 1 WHERE id = %s",
        (row['id'],)
    )

    cursor.execute(
        """INSERT INTO accounts (username, password, role, display_name, plate_number)
           VALUES (%s, %s, %s, %s, %s)""",
        (row['username'], row['password'], row['role'],
         row['display_name'], row['plate_number'])
    )

    conn.commit()
    cursor.close()
    conn.close()
    return {
        'username': row['username'],
        'role': row['role'],
        'display_name': row['display_name'],
        'plate_number': row['plate_number'],
    }
