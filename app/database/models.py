from datetime import datetime, timedelta, timezone
from enum import Enum
from typing import List, Optional
from uuid import UUID, uuid4

from pydantic import EmailStr
from sqlalchemy import ARRAY, Column, Integer, JSON
from sqlalchemy.dialects import postgresql
from sqlalchemy.ext.asyncio import AsyncSession
from sqlmodel import Field, Relationship, SQLModel, col, select


class ServiceableLocationLink(SQLModel, table=True):
    partner_id: UUID = Field(
        default=None,
        foreign_key="delivery_partner.id",
        primary_key=True,
    )
    location_zip_code: int = Field(
        default=None,
        foreign_key="location.zip_code",
        primary_key=True,
    )


class Location(SQLModel, table=True):
    zip_code: int = Field(primary_key=True)
    delivery_partners: List["DeliveryPartner"] = Relationship(
        back_populates="serviceable_locations",
        link_model=ServiceableLocationLink,
        sa_relationship_kwargs={"lazy": "selectin"},
    )


class TagName(str, Enum):
    EXPRESS = "express"
    STANDARD = "standard"
    FRAGILE = "fragile"
    HEAVY = "heavy"
    INTERNATIONAL = "international"
    DOMESTIC = "domestic"
    TEMPERATURE_CONTROLLED = "temperature_controlled"
    GIFT = "gift"
    RETURN = "return"
    DOCUMENTS = "documents"

    async def tag(self, session: AsyncSession) -> "Tag | None":
        return await session.scalar(
            select(Tag).where(col(Tag.name) == self)
        )


class ProductTag(SQLModel, table=True):
    __tablename__ = "product_tag"

    product_id: UUID = Field(foreign_key="products.id", primary_key=True)
    tag_id: UUID = Field(foreign_key="tag.id", primary_key=True)


class Tag(SQLModel, table=True):
    __tablename__ = "tag"

    id: UUID = Field(
        sa_column=Column(
            postgresql.UUID,
            default=uuid4,
            primary_key=True,
        )
    )
    name: TagName
    instruction: str

    products: list["Product"] = Relationship(
        back_populates="tags",
        link_model=ProductTag,
        sa_relationship_kwargs={"lazy": "immediate"},
    )


class ProductCategory(str, Enum):
    Electronics = "Electronics"
    Clothing = "Clothing"
    Books = "Books"
    Groceries = "Groceries"
    Beauty = "Beauty"
    Toys = "Toys"
    Sports = "Sports"
    Other = "Other"


class ProductStatus(str, Enum):
    placed = "placed"
    in_transit = "in_transit"
    out_for_delivery = "out_for_delivery"
    delivered = "delivered"
    cancelled = "cancelled"


class ProductEvent(SQLModel, table=True):
    __tablename__ = "product_event"

    id: UUID = Field(
        sa_column=Column(
            postgresql.UUID,
            primary_key=True,
            default=uuid4,
        )
    )
    created_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc),
        sa_column=Column(
            postgresql.TIMESTAMP(timezone=True),
            default=lambda: datetime.now(timezone.utc),
        ),
    )
    location: int
    status: ProductStatus
    description: str | None = Field(default=None)
    product_id: UUID = Field(foreign_key="products.id")

    product: "Product" = Relationship(
        back_populates="timeline",
        sa_relationship_kwargs={"lazy": "selectin"},
    )


class Review(SQLModel, table=True):
    __tablename__ = "review"

    id: UUID = Field(
        sa_column=Column(
            postgresql.UUID,
            primary_key=True,
            default=uuid4,
        )
    )
    created_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc),
        sa_column=Column(
            postgresql.TIMESTAMP(timezone=True),
            default=lambda: datetime.now(timezone.utc),
        ),
    )
    comment: str | None = Field(default=None)
    rating: int = Field(ge=1, le=5)
    product_id: UUID = Field(foreign_key="products.id")

    product: "Product" = Relationship(
        back_populates="review",
        sa_relationship_kwargs={"lazy": "selectin"},
    )


class Product(SQLModel, table=True):
    __tablename__ = "products"

    id: UUID = Field(
        sa_column=Column(
            postgresql.UUID,
            primary_key=True,
            default=uuid4,
        )
    )
    name: str = Field(max_length=100)
    price: float = Field(gt=0)
    stock: int = Field(ge=0)
    category: ProductCategory = Field(default=ProductCategory.Other)
    created_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc),
        sa_column=Column(
            postgresql.TIMESTAMP(timezone=True),
            default=lambda: datetime.now(timezone.utc),
        ),
    )
    estimated_delivery: datetime | None = Field(
        default_factory=lambda: datetime.now(timezone.utc) + timedelta(days=3),
        sa_column=Column(
            postgresql.TIMESTAMP(timezone=True),
            nullable=True,
            default=lambda: datetime.now(timezone.utc) + timedelta(days=3),
        ),
    )
    destination: int = Field(default=110001)
    client_contact_email: EmailStr | None = Field(default=None)
    client_contact_phone: str | None = Field(default=None)

    seller_id: UUID = Field(foreign_key="seller.id")
    delivery_partner_id: UUID | None = Field(
        default=None, foreign_key="delivery_partner.id"
    )

    seller: "Seller" = Relationship(
        back_populates="product",
        sa_relationship_kwargs={"lazy": "selectin"},
    )
    review: Optional["Review"] = Relationship(
        back_populates="product",
        sa_relationship_kwargs={"lazy": "selectin", "cascade": "all, delete-orphan"},
    )
    delivery_partner: Optional["DeliveryPartner"] = Relationship(
        back_populates="products",
        sa_relationship_kwargs={"lazy": "selectin"},
    )
    timeline: list[ProductEvent] = Relationship(
        back_populates="product",
        sa_relationship_kwargs={"lazy": "selectin", "cascade": "all, delete-orphan"},
    )
    tags: list[Tag] = Relationship(
        back_populates="products",
        link_model=ProductTag,
        sa_relationship_kwargs={"lazy": "immediate"},
    )

    @property
    def status(self) -> ProductStatus:
        if not self.timeline:
            return ProductStatus.placed
        latest = max(self.timeline, key=lambda event: event.created_at)
        return latest.status


class User(SQLModel):
    name: str
    email: EmailStr
    password_hash: str = Field(exclude=True)
    email_verified: bool = Field(default=False)


class Seller(User, table=True):
    __tablename__ = "seller"

    id: UUID = Field(
        sa_column=Column(
            postgresql.UUID,
            primary_key=True,
            default=uuid4,
        )
    )
    address: str | None = Field(default="")
    zip_code: int | None = Field(default=None)
    product: List[Product] = Relationship(
        back_populates="seller",
        sa_relationship_kwargs={"lazy": "selectin"},
    )


class DeliveryPartner(User, table=True):
    __tablename__ = "delivery_partner"

    id: UUID = Field(
        sa_column=Column(
            postgresql.UUID,
            primary_key=True,
            default=uuid4,
        )
    )
    serviceable_zip_codes: list[int] = Field(
        default_factory=list,
        sa_column=Column(ARRAY(Integer).with_variant(JSON(), "sqlite")),
    )
    max_handling_capacity: int
    created_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc),
        sa_column=Column(
            postgresql.TIMESTAMP(timezone=True),
            default=lambda: datetime.now(timezone.utc),
        ),
    )

    products: list[Product] = Relationship(
        back_populates="delivery_partner",
        sa_relationship_kwargs={"lazy": "selectin"},
    )
    serviceable_locations: List[Location] = Relationship(
        back_populates="delivery_partners",
        link_model=ServiceableLocationLink,
        sa_relationship_kwargs={"lazy": "selectin"},
    )

    @property
    def active_products(self) -> list[Product]:
        return [
            product
            for product in self.products
            if product.status not in (ProductStatus.delivered, ProductStatus.cancelled)
        ]

    @property
    def current_handling_capacity(self) -> int:
        return self.max_handling_capacity - len(self.active_products)
