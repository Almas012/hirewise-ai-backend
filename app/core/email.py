import smtplib
from email.message import EmailMessage
from app.core.config import settings

def send_otp_email(to_email: str, otp: str):
    msg = EmailMessage()
    msg["Subject"] = "Verify your HireWise account"
    msg["From"] = settings.SMTP_EMAIL
    msg["To"] = to_email
    msg.set_content(
        f"""
Hello,

Your OTP to verify your HireWise account is:

{otp}

This OTP will expire in 10 minutes.

If you did not request this, please ignore this email.
"""
    )

    with smtplib.SMTP_SSL("smtp.gmail.com", 465) as server:
        server.login(settings.SMTP_EMAIL, settings.SMTP_PASSWORD)
        server.send_message(msg)
