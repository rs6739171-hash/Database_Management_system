from sqlalchemy.dialects import postgresql
from sqlalchemy import Column, ARRAY, Integer, JSON
from typing import List, Optional
from pydantic import EmailStr
from datetime import datetime, timezone
from sqlmodel import SQLModel, Field, Relationship
from enum import Enum
from uuid import uuid4,UUID

class ProductCategory(str,Enum):
    Electronics = "Electronics"
    Clothing = "Clothing"
    Books = "Books"
    Groceries = "Groceries"
    Beauty = "Beauty"
    Toys = "Toys"
    Sports = "Sports"
    Other = "Other"


class Product(SQLModel, table=True):
    __tablename__ = "products"
    id:UUID = Field(sa_column=Column(postgresql.UUID,primary_key=True,default=uuid4))
    name:str = Field(max_length=100)
    price:float=Field(gt=0)
    stock:int=Field(ge=0)
    category: ProductCategory = Field(default=ProductCategory.Other)
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    seller_id : UUID = Field(foreign_key="seller.id")
    seller:"Seller" = Relationship(back_populates="product",sa_relationship_kwargs={'lazy':"selectin"})
    delivery_partner_id: UUID | None = Field(default=None, foreign_key="delivery_partner.id")
    delivery_partner: Optional["DeliveryPartner"] = Relationship(back_populates="product", sa_relationship_kwargs={'lazy': "selectin"})


class User(SQLModel):
    name:str
    email:EmailStr
    password_hash:str = Field(exclude=True)

class Seller(User,table=True):
    __tablename__="seller"
    id:UUID = Field(sa_column=Column(postgresql.UUID,primary_key=True,default=uuid4))
    product:List[Product] = Relationship(back_populates="seller",sa_relationship_kwargs={'lazy':"selectin"})
    address : str

class DeliveryPartner(User,table=True):
    __tablename__="delivery_partner"
    id:UUID = Field(sa_column=Column(postgresql.UUID,primary_key=True,default=uuid4))
    serviceable_zip_codes:list[int] = Field(
        sa_column=Column(ARRAY(Integer).with_variant(JSON(), "sqlite"))
    )
    max_handling_capacity:int
    product:List[Product] = Relationship(back_populates="delivery_partner",sa_relationship_kwargs={'lazy':"selectin"})
    created_at : datetime = Field(default_factory=lambda: datetime.now(timezone.utc),
    sa_column=Column(postgresql.TIMESTAMP(timezone=True)))