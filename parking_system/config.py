import os
from dotenv import load_dotenv

load_dotenv()

# 数据库配置
DB_CONFIG = {
    "host": os.getenv("DB_HOST", "localhost"),
    "port": int(os.getenv("DB_PORT", 3306)),
    "user": os.getenv("DB_USER", "root"),
    "password": os.getenv("DB_PASSWORD", ""),
    "database": os.getenv("DB_NAME", "parking_system"),
    "charset": "utf8mb4",
}

# 停车场容量
PARKING_CAPACITY = int(os.getenv("PARKING_CAPACITY", 100))

# 文件上传目录
UPLOAD_DIR = os.path.join(os.path.dirname(__file__), "uploads")

# Flask 配置
SECRET_KEY = os.getenv("SECRET_KEY", "dev-key")
MAX_CONTENT_LENGTH = 16 * 1024 * 1024  # 16MB

# 默认计费规则（可通过管理后台实时调整）
DEFAULT_RATE = {
    'free_minutes': 15,
    'day_rate': 5,
    'night_rate': 3,
    'day_start': 6,
    'day_end': 22,
}

# DeepSeek API
DEEPSEEK_API_KEY = os.getenv("DEEPSEEK_API_KEY", "")
DEEPSEEK_BASE_URL = os.getenv("DEEPSEEK_BASE_URL", "https://api.deepseek.com")

# SMTP 邮件配置
SMTP_CONFIG = {
    "host": os.getenv("SMTP_HOST", "smtp.qq.com"),
    "port": int(os.getenv("SMTP_PORT", 465)),
    "user": os.getenv("SMTP_USER", ""),
    "password": os.getenv("SMTP_PASSWORD", ""),
}
