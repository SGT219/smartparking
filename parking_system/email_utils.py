import smtplib
import random
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from config import SMTP_CONFIG


def generate_verification_code():
    return ''.join(random.choices('0123456789', k=6))


def send_verification_email(to_email, code):
    if not SMTP_CONFIG['user'] or not SMTP_CONFIG['password']:
        print(f"[EMAIL] SMTP 未配置，验证码: {code} (发送至 {to_email})")
        return False

    msg = MIMEMultipart()
    msg['From'] = SMTP_CONFIG['user']
    msg['To'] = to_email
    msg['Subject'] = 'SmartPark 停车场管理系统 - 邮箱验证码'

    body = f'''<div style="max-width:480px;margin:0 auto;font-family:Arial,sans-serif;">
  <div style="background:linear-gradient(135deg,#0b1120,#1a2744);padding:24px;border-radius:12px 12px 0 0;">
    <span style="color:#38bdf8;font-size:20px;font-weight:700;">SmartPark</span>
    <span style="color:#64748b;font-size:12px;margin-left:8px;">停车场智能管理系统</span>
  </div>
  <div style="background:#f8fafc;padding:32px 24px;border:1px solid #e2e8f0;">
    <p style="color:#334155;font-size:14px;margin:0 0 16px;">您的邮箱验证码为：</p>
    <div style="text-align:center;padding:16px 0;">
      <span style="font-size:36px;font-weight:700;color:#38bdf8;letter-spacing:10px;background:#f0f9ff;padding:12px 24px;border-radius:8px;">{code}</span>
    </div>
    <p style="color:#94a3b8;font-size:12px;margin:16px 0 0;text-align:center;">验证码 5 分钟内有效，请勿泄露</p>
  </div>
  <div style="background:#0b1120;padding:16px 24px;border-radius:0 0 12px 12px;text-align:center;">
    <span style="color:#475569;font-size:11px;">此邮件由系统自动发送，请勿回复</span>
  </div>
</div>'''
    msg.attach(MIMEText(body, 'html', 'utf-8'))

    try:
        server = smtplib.SMTP_SSL(SMTP_CONFIG['host'], SMTP_CONFIG['port'])
        server.login(SMTP_CONFIG['user'], SMTP_CONFIG['password'])
        server.sendmail(SMTP_CONFIG['user'], to_email, msg.as_string())
        server.quit()
        print(f"[EMAIL] 验证码 {code} 已发送至 {to_email}")
        return True
    except Exception as e:
        print(f"[EMAIL] 发送失败: {e}，验证码: {code}")
        return False
