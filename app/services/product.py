from datetime import datetime, timedelta, timezone
from uuid import UUID

from fastapi import HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exception import ClientNotAuthorized, EntityNotFound, InvalidToken
from app.database.models import (
    DeliveryPartner,
    Product,
    ProductStatus,
    Review,
    Seller,
    TagName,
)
from app.schema.models import ProductCreate, ProductUpdate
from app.services.base import BaseService
from app.services.delivery_partner import DeliveryPartnerService
from app.services.product_event import ProductEventService
from app.utils import decode_url_safe_token


class ProductService(BaseService[Product]):
    def __init__(
        self,
        session: AsyncSession,
        partner_service: DeliveryPartnerService,
        event_service: ProductEventService,
    ):
        super().__init__(Product, session)
        self.partner_service = partner_service
        self.event_service = event_service

    async def get(self, id: UUID) -> Product:
        product = await self._get(id)
        if product is None:
            raise EntityNotFound()
        return product

    async def add(self, data: ProductCreate, seller: Seller | UUID) -> Product:
        seller_id = seller.id if isinstance(seller, Seller) else seller
        seller_zip = seller.zip_code if isinstance(seller, Seller) else None

        new_product = Product(
            **data.model_dump(),
            estimated_delivery=datetime.now(timezone.utc) + timedelta(days=3),
            seller_id=seller_id,
        )
        partner = await self.partner_service.assign_product(new_product)
        product = await self._add(new_product)

        await self.event_service.add(
            product=product,
            location=seller_zip if seller_zip is not None else new_product.destination,
            status=ProductStatus.placed,
            description=f"assigned to {partner.name}",
        )
        await self.session.refresh(product)
        return product

    async def update(
        self,
        id: UUID,
        body: ProductUpdate | dict,
        partner: DeliveryPartner | None = None,
    ) -> Product:
        product = await self.get(id)

        if partner is not None and product.delivery_partner_id != partner.id:
            raise ClientNotAuthorized()

        update_data = (
            body.model_dump(exclude_none=True)
            if isinstance(body, ProductUpdate)
            else dict(body)
        )

        event_fields = {}
        for key in ("status", "location", "description"):
            if key in update_data:
                event_fields[key] = update_data.pop(key)

        if update_data:
            product.sqlmodel_update(update_data)
            product = await self._update(product)

        if event_fields:
            await self.event_service.add(product=product, **event_fields)
            await self.session.refresh(product)

        return product

    async def cancel(self, id: UUID, seller: Seller) -> Product:
        product = await self.get(id)

        if product.seller_id != seller.id:
            raise ClientNotAuthorized()

        if product.status == ProductStatus.cancelled:
            raise HTTPException(
                status_code=400, detail="Product is already cancelled"
            )

        await self.event_service.add(
            product=product,
            status=ProductStatus.cancelled,
        )
        await self.session.refresh(product)
        return product

    async def delete(self, id: UUID) -> bool:
        product = await self._get(id)
        if not product:
            return False
        await self._delete(product)
        return True

    async def rate(
        self, token: str, rating: int, comment: str | None = None
    ) -> Review:
        token_data = decode_url_safe_token(token)
        if not token_data or "id" not in token_data:
            raise InvalidToken()

        product = await self.get(UUID(token_data["id"]))
        new_review = Review(
            rating=rating,
            comment=comment if comment else None,
            product_id=product.id,
        )
        self.session.add(new_review)
        await self.session.commit()
        await self.session.refresh(new_review)
        return new_review

    async def add_tag(self, id: UUID, tag_name: TagName) -> Product:
        product = await self.get(id)
        tag = await tag_name.tag(self.session)
        if tag is None:
            raise EntityNotFound()

        if tag in product.tags:
            raise HTTPException(
                status_code=400, detail="Tag already exists for this product"
            )

        product.tags.append(tag)
        return await self._update(product)

    async def remove_tag(self, id: UUID, tag_name: TagName) -> Product:
        product = await self.get(id)
        tag = await tag_name.tag(self.session)
        if tag is None or tag not in product.tags:
            raise HTTPException(status_code=404, detail="Tag not found")

        product.tags.remove(tag)
        return await self._update(product)
