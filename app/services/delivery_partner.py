from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession
from sqlmodel import col, select

from app.core.exception import DeliveryPartnerNotAvailable, EntityNotFound
from app.database.models import (
    DeliveryPartner,
    Location,
    Product,
    ServiceableLocationLink,
)
from app.schema.delivery_partner import DeliveryPartnerCreate, DeliveryPartnerUpdate
from app.services.user import UserService


class DeliveryPartnerService(UserService[DeliveryPartner]):
    def __init__(self, session: AsyncSession):
        super().__init__(DeliveryPartner, session)

    async def add(self, credentials: DeliveryPartnerCreate) -> DeliveryPartner:
        zip_codes = list(credentials.serviceable_zip_codes)
        data = credentials.model_dump(exclude={"serviceable_zip_codes"})
        data["serviceable_zip_codes"] = zip_codes
        partner = await self._add_user(data, router_prefix="delivery-partner")

        for zip_code in zip_codes:
            location = await self.session.get(Location, zip_code)
            if location is None:
                location = Location(zip_code=zip_code)
                self.session.add(location)
            if location not in partner.serviceable_locations:
                partner.serviceable_locations.append(location)

        await self.session.commit()
        await self.session.refresh(partner)
        return partner

    async def get(self, id: UUID) -> DeliveryPartner | None:
        return await self._get(id)

    async def login(self, email: str, password: str) -> str:
        return await self._generate_token(email, password)

    async def update(
        self,
        partner_or_id: DeliveryPartner | UUID,
        body: DeliveryPartnerUpdate,
    ) -> DeliveryPartner:
        partner = (
            await self.get(partner_or_id)
            if isinstance(partner_or_id, UUID)
            else partner_or_id
        )
        if partner is None:
            raise EntityNotFound()

        data = body.model_dump(exclude_none=True)
        if "serviceable_zip_codes" in data:
            zip_codes = list(data["serviceable_zip_codes"])
            partner.serviceable_zip_codes = zip_codes
            partner.serviceable_locations.clear()
            for zip_code in zip_codes:
                location = await self.session.get(Location, zip_code)
                if location is None:
                    location = Location(zip_code=zip_code)
                    self.session.add(location)
                partner.serviceable_locations.append(location)
            data.pop("serviceable_zip_codes")

        if data:
            partner.sqlmodel_update(data)

        return await self._update(partner)

    async def get_partner_by_zipcode(self, zipcode: int) -> list[DeliveryPartner]:
        # Support both many-to-many Location table and serviceable_zip_codes array/JSON
        partners = (
            await self.session.scalars(
                select(DeliveryPartner)
                .join(ServiceableLocationLink)
                .where(col(ServiceableLocationLink.location_zip_code) == zipcode)
            )
        ).all()
        if partners:
            return list(partners)

        all_partners = (await self.session.scalars(select(DeliveryPartner))).all()
        return [
            p
            for p in all_partners
            if zipcode in (p.serviceable_zip_codes or [])
        ]

    async def assign_product(self, product: Product) -> DeliveryPartner:
        eligible_partners = await self.get_partner_by_zipcode(product.destination)
        for partner in eligible_partners:
            if partner.current_handling_capacity > 0:
                product.delivery_partner_id = partner.id
                product.delivery_partner = partner
                return partner

        raise DeliveryPartnerNotAvailable()
