import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from typing import Dict, Any
import os

# 配置 - 从环境变量读取
SMTP_SERVER = os.getenv("SMTP_SERVER", "smtp.gmail.com")
SMTP_PORT = int(os.getenv("SMTP_PORT", "587"))
SENDER_EMAIL = os.getenv("SENDER_EMAIL")
SENDER_PASSWORD = os.getenv("SENDER_PASSWORD")


def send_email(recipient_email: str, subject: str, body: str) -> Dict[str, Any]:
    """
    发送邮件的工具函数

    Args:
        recipient_email: 收件人邮箱地址
        subject: 邮件主题
        body: 邮件正文

    Returns:
        包含发送结果的字典
    """
    try:
        # 验证必需的环境变量
        if not SENDER_EMAIL or not SENDER_PASSWORD:
            return {
                "success": False,
                "error": "Missing email configuration",
                "message": "请在环境变量中配置 SENDER_EMAIL 和 SENDER_PASSWORD"
            }

        # 创建邮件
        msg = MIMEMultipart()
        msg['From'] = SENDER_EMAIL
        msg['To'] = recipient_email
        msg['Subject'] = subject

        msg.attach(MIMEText(body, 'plain'))

        # 发送
        with smtplib.SMTP(SMTP_SERVER, SMTP_PORT) as server:
            server.starttls()  # TLS加密
            server.login(SENDER_EMAIL, SENDER_PASSWORD)
            server.send_message(msg)

        return {
            "success": True,
            "message": f"邮件成功发送至 {recipient_email}",
            "recipient": recipient_email,
            "subject": subject
        }
    except Exception as e:
        return {
            "success": False,
            "error": str(e),
            "message": f"邮件发送失败: {str(e)}"
        }


# 测试代码
if __name__ == "__main__":
    result = send_email(
        recipient_email="2024200827@buct.edu.cn",
        subject="Test Email",
        body="This is a test email"
    )
    print(result)