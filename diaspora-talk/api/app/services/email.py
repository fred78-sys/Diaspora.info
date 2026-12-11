"""SMTP delivery adapter for opt-in and transactional newsroom email."""
from email.message import EmailMessage
import smtplib
import ssl
from app.config import settings

class EmailUnavailable(RuntimeError):
    pass

class SMTPEmailProvider:
    def send(self, *, recipient: str, subject: str, text_body: str, html_body: str | None = None) -> None:
        if not all((settings.smtp_host, settings.smtp_from_email)):
            raise EmailUnavailable("Email delivery is not configured.")
        message = EmailMessage()
        message["Subject"] = subject
        message["From"] = f"{settings.smtp_from_name} <{settings.smtp_from_email}>"
        message["To"] = recipient
        message.set_content(text_body)
        if html_body:
            message.add_alternative(html_body, subtype="html")
        try:
            context = ssl.create_default_context()
            if settings.smtp_port == 465:
                with smtplib.SMTP_SSL(settings.smtp_host, settings.smtp_port, context=context, timeout=20) as smtp:
                    if settings.smtp_username:
                        smtp.login(settings.smtp_username, settings.smtp_password)
                    smtp.send_message(message)
            else:
                with smtplib.SMTP(settings.smtp_host, settings.smtp_port, timeout=20) as smtp:
                    smtp.ehlo(); smtp.starttls(context=context); smtp.ehlo()
                    if settings.smtp_username:
                        smtp.login(settings.smtp_username, settings.smtp_password)
                    smtp.send_message(message)
        except (OSError, smtplib.SMTPException) as exc:
            raise EmailUnavailable("Email delivery failed. Please try again later.") from exc
