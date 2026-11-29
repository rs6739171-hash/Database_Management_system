from datetime import datetime
import random
from uuid import UUID, uuid4

from pydantic import BaseModel, ConfigDict, EmailStr, Field

from app.database.models import ProductCategory, ProductStatus, TagName
from app.schema.seller import SellerRead


def random_warehouse() -> int:
    return random.randint(1, 5)


class TagRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    name: TagName
    instruction: str


class ProductEventRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    created_at: datetime
    location: int
    status: ProductStatus
    description: str | None = None


class BaseProduct(BaseModel):
    name: str = Field(
        description="Product Title",
        min_length=3,
        max_length=100,
    )
    price: float = Field(
        description="Price in USD",
        gt=0,
    )
    stock: int = Field(
        description="Unit Available in Warehouse",
        ge=0,
    )
    destination: int = Field(
        default=110001,
        description="Zip Code of Product Destination",
    )


class ProductCreate(BaseProduct):
    id: UUID = Field(default_factory=uuid4)
    category: ProductCategory = ProductCategory.Other
    client_contact_email: EmailStr | None = Field(default=None)
    client_contact_phone: str | None = Field(default=None)


class ProductRead(BaseProduct):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    category: ProductCategory = ProductCategory.Other
    status: ProductStatus
    estimated_delivery: datetime | None = None
    seller: SellerRead
    timeline: list[ProductEventRead] = []
    tags: list[TagRead] = []


class ProductUpdate(BaseModel):
    name: str | None = Field(
        default=None,
        description="Product Title",
        min_length=3,
        max_length=100,
    )
    price: float | None = Field(
        default=None,
        description="Price in USD",
        gt=0,
    )
    stock: int | None = Field(
        default=None,
        description="Unit Available in Warehouse",
        ge=0,
    )
    status: ProductStatus | None = Field(default=None)
    location: int | None = Field(default=None)
    description: str | None = Field(default=None)
    estimated_delivery: datetime | None = Field(default=None)


class ProductReview(BaseModel):
    rating: int = Field(ge=1, le=5)
    comment: str | None = Field(default=None)
