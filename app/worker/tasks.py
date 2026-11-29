from pathlib import Path
from asgiref.sync import async_to_sync
from celery import Celery
from fastapi_mail import ConnectionConfig, FastMail, MessageSchema, MessageType
from pydantic import EmailStr
from rich import print

from app.config import db_settings, notification_settings
from app.utils import TEMPLATE_DIR

app = Celery(
    "api-tasks",
    broker=db_settings.REDIS_URL,
    backend=db_settings.REDIS_URL,
)


def _get_fastmail() -> FastMail | None:
    if not notification_settings.MAIL_SERVER or not notification_settings.MAIL_FROM:
        return None
    conf = ConnectionConfig(
        MAIL_USERNAME=notification_settings.MAIL_USERNAME,
        MAIL_PASSWORD=notification_settings.MAIL_PASSWORD,
        MAIL_FROM=notification_settings.MAIL_FROM,
        MAIL_PORT=notification_settings.MAIL_PORT,
        MAIL_SERVER=notification_settings.MAIL_SERVER,
        MAIL_FROM_NAME=notification_settings.MAIL_FROM_NAME,
        MAIL_STARTTLS=notification_settings.MAIL_STARTTLS,
        MAIL_SSL_TLS=notification_settings.MAIL_SSL_TLS,
        USE_CREDENTIALS=notification_settings.USE_CREDENTIALS,
        VALIDATE_CERTS=notification_settings.VALIDATE_CERTS,
        TEMPLATE_FOLDER=Path(TEMPLATE_DIR),
    )
    return FastMail(conf)


@app.task(name="send email")
def send_mail(recipient: list[EmailStr], subject: str, body: str) -> str:
    fastmail = _get_fastmail()
    if fastmail is None:
        return "Mail skipped (SMTP not configured)"
    send_message = async_to_sync(fastmail.send_message)
    send_message(
        message=MessageSchema(
            recipients=recipient,
            subject=subject,
            body=body,
            subtype=MessageType.plain,
        )
    )
    return "Email Sent!"


@app.task(name="send email with template")
def send_mail_with_template(
    recipient: list[EmailStr],
    subject: str,
    context: dict,
    template_name: str,
) -> str:
    fastmail = _get_fastmail()
    if fastmail is None:
        return "Mail skipped (SMTP not configured)"
    send_message = async_to_sync(fastmail.send_message)
    send_message(
        message=MessageSchema(
            recipients=recipient,
            subject=subject,
            template_body=context,
            subtype=MessageType.html,
        ),
        template_name=template_name,
    )
    return "Email Sent!"


@app.task
def write_access_log(message: str) -> None:
    with open("access.log", "a", encoding="utf-8") as log_file:
        log_file.write(f"{message}\n")


def dispatch_mail_with_template(
    recipient: list[EmailStr],
    subject: str,
    context: dict,
    template_name: str,
) -> None:
    """Send template email via Celery when SMTP is configured; log link safely otherwise."""
    if not notification_settings.MAIL_SERVER:
        print(f"[Dev Mail Log] To={recipient} | Subject={subject} | Context={context}")
        return
    try:
        send_mail_with_template.delay(
            recipient=recipient,
            subject=subject,
            context=context,
            template_name=template_name,
        )
    except Exception:
        # Fall back cleanly if Celery broker is not active
        send_mail_with_template(
            recipient=recipient,
            subject=subject,
            context=context,
            template_name=template_name,
        )
