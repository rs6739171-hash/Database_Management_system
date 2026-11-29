from pydantic import EmailStr

from app.worker.tasks import dispatch_mail_with_template


class NotificationService:
    """Wrapper service for sending templated email notifications."""

    def send_email_with_template(
        self,
        recipient: list[EmailStr],
        subject: str,
        context: dict,
        template_name: str,
    ) -> None:
        dispatch_mail_with_template(
            recipient=recipient,
            subject=subject,
            context=context,
            template_name=template_name,
        )
