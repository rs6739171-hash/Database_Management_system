from fastapi import HTTPException
from passlib.context import CryptContext
from sqlalchemy.ext.asyncio import AsyncSession
from sqlmodel import col, select

from app.database.models import User
from app.services.base import BaseService
from app.utils import generate_access_token

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


class UserService[T: User](BaseService[T]):
    def __init__(self, model: type[T], session: AsyncSession):
        super().__init__(model, session)

    async def _get_by_email(self, email: str) -> T | None:
        return await self.session.scalar(
            select(self.model).where(col(self.model.email) == email)
        )

    async def _add_user(self, data: dict) -> T:
        user_data = dict(data)
        password = user_data.pop("password")
        user = self.model(
            **user_data,
            password_hash=pwd_context.hash(password),
        )
        return await self._add(user)

    async def _generate_token(self, email: str, password: str) -> str:
        user = await self._get_by_email(email)
        if user is None or not pwd_context.verify(password, user.password_hash):
            raise HTTPException(
                status_code=401,
                detail="Email or Password is not correct",
            )
        return generate_access_token(
            {
                "user": {
                    "id": str(getattr(user, "id")),
                }
            }
        )
