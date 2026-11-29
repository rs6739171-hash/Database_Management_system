from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.database.models import Seller
from app.schema.seller import SellerCreate
from app.services.user import UserService


class SellerService(UserService[Seller]):
    def __init__(self, session: AsyncSession):
        super().__init__(Seller, session)

    async def add(self, credentials: SellerCreate) -> Seller:
        return await self._add_user(credentials.model_dump(), router_prefix="seller")

    async def get(self, id: UUID) -> Seller | None:
        return await self._get(id)

    async def login(self, email: str, password: str) -> str:
        return await self._generate_token(email, password)
