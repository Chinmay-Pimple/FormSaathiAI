
import os
import json
import urllib.request
import urllib.error

from pathlib import Path
from dotenv import load_dotenv


BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")


def send_otp_email(recipient_email, otp):

    brevo_api_key = os.getenv("BREVO_API_KEY")

    if not brevo_api_key:
        raise RuntimeError(
            "BREVO_API_KEY is missing from the environment."
        )

    payload = {
        "sender": {
            "name": "FormSaathi AI",
            "email": "formsathiai@gmail.com"
        },
        "to": [
            {
                "email": recipient_email
            }
        ],
        "subject": "Your FormSaathi AI verification code",
        "htmlContent": f"""
        <html>
          <body style="font-family:Arial,sans-serif;color:#292326;">
            <div style="max-width:500px;margin:auto;padding:25px;">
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
            </div>
          </body>
        </html>
        """,
        "textContent": (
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
        "https://api.brevo.com/v3/smtp/email",
        data=request_data,
        headers={
            "api-key": brevo_api_key,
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
            print(f"Brevo Message ID: {result.get('messageId')}")

            return result

    except urllib.error.HTTPError as error:

        error_details = error.read().decode(
            "utf-8", errors="replace"
        )

        print(f"BREVO API ERROR: {error.code}")
        print(f"BREVO RESPONSE: {error_details}")

        raise RuntimeError(
            f"Brevo email delivery failed: HTTP {error.code}"
        ) from error

    except urllib.error.URLError as error:

        print(f"BREVO CONNECTION ERROR: {error}")

        raise RuntimeError(
            "Could not connect to Brevo email service."
        ) from error
