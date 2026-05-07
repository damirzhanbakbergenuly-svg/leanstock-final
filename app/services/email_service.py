import smtplib
from email.message import EmailMessage
from app.core.config import settings


def send_email(to: str, subject: str, body: str) -> dict:
    if not settings.SMTP_HOST:
        print("\n--- EMAIL SIMULATION ---")
        print(f"To: {to}\nSubject: {subject}\n{body}")
        print("--- END EMAIL ---\n")
        return {"mode": "console", "sent": True}
    msg = EmailMessage()
    msg["From"] = settings.SMTP_FROM
    msg["To"] = to
    msg["Subject"] = subject
    msg.set_content(body)
    with smtplib.SMTP(settings.SMTP_HOST, settings.SMTP_PORT) as server:
        server.starttls()
        if settings.SMTP_USER:
            server.login(settings.SMTP_USER, settings.SMTP_PASSWORD)
        server.send_message(msg)
    return {"mode": "smtp", "sent": True}
