from uuid import UUID
from sqlalchemy.ext.asyncio import AsyncSession
from app.database.models import Product, Seller
from app.schema.models import ProductCreate
from app.services.base import BaseService


class ProductService(BaseService[Product]):
    def __init__(self, session: AsyncSession):
        super().__init__(Product, session)

    async def get(self, id: UUID) -> Product | None:
        return await self._get(id)

    async def add(self, data: ProductCreate, seller: Seller | UUID) -> Product:
        seller_id = seller.id if isinstance(seller, Seller) else seller
        product = Product(**data.model_dump(), seller_id=seller_id)
        return await self._add(product)

    async def update(self, id: UUID, body: dict) -> Product | None:
        product = await self.get(id)
        if product is None:
            return None
        product.sqlmodel_update(body)
        return await self._update(product)

    async def delete(self, id: UUID) -> bool:
        product = await self.get(id)
        if not product:
            return False
        await self._delete(product)
        return True
