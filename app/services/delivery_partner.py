from app.database.models import DeliveryPartner
from sqlalchemy.ext.asyncio import AsyncSession
from app.services.user import UserService
from app.schema.delivery_partner import DeliveryPartnercreate, DeliveryPartnerUPdate

class DeliveryPartnerService(UserService):
    def __init__(self,session:AsyncSession):
        super().__init__(DeliveryPartner,session)

    async def add(self,credentials:DeliveryPartnercreate)->DeliveryPartner:
        return await self._add_user(credentials.model_dump())

    async def login(self,email,password)->str:
        return await self._generate_token(email,password)

    async def update(self,data:DeliveryPartnerUPdate)->DeliveryPartner:
        return await self._update(data.model_dump(exclude_none=True))
