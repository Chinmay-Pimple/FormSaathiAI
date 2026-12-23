
import os
import json
import urllib.request
import urllib.error

from pathlib import Path
from dotenv import load_dotenv


BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")


def send_otp_email(recipient_email, otp):

    resend_api_key = os.getenv("RESEND_API_KEY")

    if not resend_api_key:
        raise RuntimeError(
            "RESEND_API_KEY is missing from the environment."
        )

    sender_email = "FormSaathi AI <onboarding@resend.dev>"

    html_content = f"""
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
    """

    payload = {
        "from": sender_email,
        "to": [recipient_email],
        "subject": "Your FormSaathi AI verification code",
        "html": html_content,
        "text": (
            "Hello,\n\n"
            "Thank you for registering with FormSaathi AI.\n\n"
            f"Your email verification code is: {otp}\n\n"
            "This code is valid for 5 minutes.\n\n"
            "Regards,\n"
            "FormSaathi AI Team"
        )
    }

    request_data = json.dumps(payload).encode("utf-8")

    request = urllib.request.Request(
        "https://api.resend.com/emails",
        data=request_data,
        headers={
            "Authorization": f"Bearer {resend_api_key}",
            "Content-Type": "application/json",
            "Accept": "application/json",
            "User-Agent": "FormSaathiAI/1.0"
        },
        method="POST"
    )

    try:
        with urllib.request.urlopen(request, timeout=30) as response:

            result = json.loads(
                response.read().decode("utf-8")
            )

            print("OTP EMAIL SENT SUCCESSFULLY")
            print(f"Resend Email ID: {result.get('id')}")

            return result

    except urllib.error.HTTPError as error:

        error_details = error.read().decode(
            "utf-8", errors="replace"
        )

        print(f"RESEND API ERROR: {error.code}")
        print(f"RESEND RESPONSE: {error_details}")

        raise RuntimeError(
            f"Resend email delivery failed: HTTP {error.code}"
        ) from error

    except urllib.error.URLError as error:

        print(f"RESEND CONNECTION ERROR: {error}")

        raise RuntimeError(
            "Could not connect to Resend email service."
        ) from error
