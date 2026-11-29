from datetime import timedelta
from uuid import UUID

from fastapi import HTTPException
from passlib.context import CryptContext
from sqlalchemy.ext.asyncio import AsyncSession
from sqlmodel import col, select

from app.config import app_settings, notification_settings
from app.core.exception import BadCredentials, ClientNotVerified, EntityNotFound, InvalidToken
from app.database.models import User
from app.services.base import BaseService
from app.utils import (
    decode_url_safe_token,
    generate_access_token,
    generate_url_safe_token,
)
from app.worker.tasks import dispatch_mail_with_template

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


class UserService[T: User](BaseService[T]):
    def __init__(self, model: type[T], session: AsyncSession):
        super().__init__(model, session)

    async def _get_by_email(self, email: str) -> T | None:
        return await self.session.scalar(
            select(self.model).where(col(self.model.email) == email)
        )

    async def _add_user(self, data: dict, router_prefix: str = "seller") -> T:
        user_data = dict(data)
        password = user_data.pop("password")
        user = self.model(
            **user_data,
            password_hash=pwd_context.hash(password),
        )
        user = await self._add(user)

        token = generate_url_safe_token(
            {"id": str(getattr(user, "id"))}, salt="emailverification"
        )
        dispatch_mail_with_template(
            recipient=[user.email],
            subject=f"Verify your account with {app_settings.APP_NAME}",
            context={
                "username": user.name,
                "verification_url": f"http://{app_settings.APP_DOMAIN}/{router_prefix}/verify?token={token}",
            },
            template_name="mail-email-verify.html",
        )
        return user

    async def _generate_token(self, email: str, password: str) -> str:
        user = await self._get_by_email(email)
        if user is None or not pwd_context.verify(password, user.password_hash):
            raise BadCredentials()

        if notification_settings.MAIL_SERVER and not user.email_verified:
            raise ClientNotVerified()

        return generate_access_token(
            {
                "user": {
                    "id": str(getattr(user, "id")),
                }
            }
        )

    async def verify_email(self, token: str) -> None:
        token_data = decode_url_safe_token(
            token, expiry=timedelta(days=1), salt="emailverification"
        )
        if not token_data:
            raise InvalidToken()

        user = await self._get(UUID(token_data["id"]))
        if user is None:
            raise EntityNotFound()

        user.email_verified = True
        await self._update(user)

    async def send_password_reset_link(self, email: str, router_prefix: str) -> None:
        user = await self._get_by_email(email)
        if user is None:
            raise EntityNotFound()

        token = generate_url_safe_token(
            {"id": str(getattr(user, "id"))}, salt="passwordreset"
        )
        dispatch_mail_with_template(
            recipient=[user.email],
            subject=f"{app_settings.APP_NAME} Account Password Reset",
            context={
                "username": user.name,
                "reset_url": f"http://{app_settings.APP_DOMAIN}{router_prefix}/reset_password_form?token={token}",
            },
            template_name="mail_password_reset.html",
        )

    async def reset_password(self, token: str, password: str) -> bool:
        token_data = decode_url_safe_token(
            token, expiry=timedelta(days=1), salt="passwordreset"
        )
        if not token_data:
            return False

        user = await self._get(UUID(token_data["id"]))
        if user is None:
            return False

        user.password_hash = pwd_context.hash(password)
        await self._update(user)
        return True
