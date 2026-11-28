from uuid import UUID
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.models import DeliveryPartner
from app.schema.delivery_partner import DeliveryPartner_create, DeliveryPartnerUPdate
from app.services.user import UserService


class PartnerService(UserService[DeliveryPartner]):
    def __init__(self, session: AsyncSession):
        super().__init__(DeliveryPartner, session)

    async def add(self, credentials: DeliveryPartner_create) -> DeliveryPartner:
        data = credentials.model_dump(exclude={"serviceable_zip_code"})
        data["serviceable_zip_codes"] = credentials.serviceable_zip_code
        return await self._add_user(data)

    async def get(self, id: UUID) -> DeliveryPartner | None:
        return await self._get(id)

    async def login(self, email: str, password: str) -> str:
        return await self._generate_token(email, password)

    async def update(
        self, partner: DeliveryPartner, body: DeliveryPartnerUPdate
    ) -> DeliveryPartner:
        data = body.model_dump(exclude_none=True)
        if "serviceable_zip_code" in data:
            data["serviceable_zip_codes"] = data.pop("serviceable_zip_code")
        partner.sqlmodel_update(data)
        return await self._update(partner)
