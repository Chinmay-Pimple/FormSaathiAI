
import os
import smtplib

from pathlib import Path
from email.message import EmailMessage
from dotenv import load_dotenv


BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")


def send_otp_email(recipient_email, otp):
    sender_email = os.getenv("SMTP_EMAIL")
    app_password = os.getenv("SMTP_APP_PASSWORD")
    smtp_server = os.getenv("SMTP_SERVER", "smtp.gmail.com")
    smtp_port = int(os.getenv("SMTP_PORT", "587"))

    if not sender_email or not app_password:
        raise RuntimeError(
            "Gmail SMTP settings are missing from the .env file."
        )

    message = EmailMessage()

    message["Subject"] = "Your FormSaathi AI verification code"
    message["From"] = f"FormSaathi AI <{sender_email}>"
    message["To"] = recipient_email

    message.set_content(f"""
Hello,

Thank you for registering with FormSaathi AI.

Your email verification code is:

{otp}

This code is valid for 5 minutes.

If you did not request this code, you can safely ignore this email.

Regards,
FormSaathi AI Team
""")

    message.add_alternative(f"""
    <html>
      <body style="font-family:Arial,sans-serif;color:#292326;">
        <h2 style="color:#541C2B;">FormSaathi AI</h2>
        <p>Hello,</p>
        <p>Thank you for registering with FormSaathi AI.</p>
        <p>Your email verification code is:</p>
        <div style="
            font-size:30px;
            font-weight:bold;
            letter-spacing:8px;
            color:#541C2B;
            padding:16px;
            background:#F8F5F0;
            display:inline-block;">
            {otp}
        </div>
        <p>This code is valid for <strong>5 minutes</strong>.</p>
        <p>If you did not request this code, ignore this email.</p>
        <p>Regards,<br>FormSaathi AI Team</p>
      </body>
    </html>
    """, subtype="html")

    with smtplib.SMTP(smtp_server, smtp_port, timeout=20) as server:
        server.ehlo()
        server.starttls()
        server.ehlo()
        server.login(sender_email, app_password)
        server.send_message(message)
