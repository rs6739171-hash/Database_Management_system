from typing import Annotated

from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlmodel import SQLModel, col, select

from app.config import settings

engine = create_async_engine(settings.POSTGRES_URL, echo=False, pool_pre_ping=True)

async_session = async_sessionmaker(
    bind=engine, class_=AsyncSession, expire_on_commit=False
)


async def seed_tags(session: AsyncSession) -> None:
    from app.database.models import Tag, TagName

    for tag_name in TagName:
        existing = await session.scalar(select(Tag).where(col(Tag.name) == tag_name))
        if existing is None:
            session.add(
                Tag(
                    name=tag_name,
                    instruction=f"Handle {tag_name.value.replace('_', ' ')} items carefully",
                )
            )
    await session.commit()


async def create_db_table() -> None:
    from app.database.models import (  # noqa: F401
        DeliveryPartner,
        Location,
        Product,
        ProductEvent,
        ProductTag,
        Review,
        Seller,
        ServiceableLocationLink,
        Tag,
    )

    async with engine.begin() as conn:
        await conn.run_sync(SQLModel.metadata.create_all)

    async with async_session() as session:
        await seed_tags(session)


async def get_session():
    async with async_session() as session:
        yield session


SessionDep = Annotated[AsyncSession, Depends(get_session)]
