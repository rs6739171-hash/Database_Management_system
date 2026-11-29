from typing import Annotated
from uuid import UUID

from fastapi import Depends, HTTPException, Request, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exception import InvalidToken
from app.core.security import oauth2_scheme_partner, oauth2_scheme_seller
from app.database.models import DeliveryPartner, Seller
from app.database.reddis import is_jti_blacklisted
from app.database.session import get_session
from app.services.delivery_partner import DeliveryPartnerService
from app.services.product import ProductService
from app.services.product_event import ProductEventService
from app.services.seller import SellerService
from app.utils import decode_access_token

SessionDep = Annotated[AsyncSession, Depends(get_session)]


async def _get_access_token(token: str) -> dict:
    data = decode_access_token(token)
    if data is None or not data.get("jti") or await is_jti_blacklisted(data["jti"]):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid Token",
        )
    return data


async def get_seller_access_token(
    token: Annotated[str, Depends(oauth2_scheme_seller)],
) -> dict:
    return await _get_access_token(token)


async def get_partner_access_token(
    token: Annotated[str, Depends(oauth2_scheme_partner)],
) -> dict:
    return await _get_access_token(token)


async def get_current_seller(
    token_data: Annotated[dict, Depends(get_seller_access_token)],
    session: SessionDep,
) -> Seller:
    user_id = (
        token_data.get("user", {}).get("id")
        if isinstance(token_data, dict)
        else None
    )
    if not user_id:
        raise InvalidToken()
    seller = await session.get(Seller, UUID(user_id))
    if seller is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, detail="Not authorized"
        )
    return seller


async def get_current_partner(
    token_data: Annotated[dict, Depends(get_partner_access_token)],
    session: SessionDep,
) -> DeliveryPartner:
    user_id = (
        token_data.get("user", {}).get("id")
        if isinstance(token_data, dict)
        else None
    )
    if not user_id:
        raise InvalidToken()
    partner = await session.get(DeliveryPartner, UUID(user_id))
    if partner is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, detail="Not authorized"
        )
    return partner


async def get_current_actor(
    request: Request, session: SessionDep
) -> Seller | DeliveryPartner:
    """Resolve either an authenticated Seller or DeliveryPartner from Bearer token."""
    auth_header = request.headers.get("Authorization", "")
    if not auth_header.lower().startswith("bearer "):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Not authenticated",
        )
    token = auth_header.split(" ", 1)[1].strip()
    token_data = await _get_access_token(token)
    user_id = token_data.get("user", {}).get("id")
    if not user_id:
        raise InvalidToken()

    uid = UUID(user_id)
    seller = await session.get(Seller, uid)
    if seller is not None:
        return seller

    partner = await session.get(DeliveryPartner, uid)
    if partner is not None:
        return partner

    raise HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED, detail="Not authorized"
    )


CurrentSellerDep = Annotated[Seller, Depends(get_current_seller)]
SellerServiceDep = CurrentSellerDep
SellerModelDep = CurrentSellerDep

DeliveryPartnerDep = Annotated[DeliveryPartner, Depends(get_current_partner)]
ActorDep = Annotated[Seller | DeliveryPartner, Depends(get_current_actor)]


def get_seller_service(session: SessionDep) -> SellerService:
    return SellerService(session)


SellerDep = Annotated[SellerService, Depends(get_seller_service)]


def get_partner_service(session: SessionDep) -> DeliveryPartnerService:
    return DeliveryPartnerService(session)


PartnerDep = Annotated[DeliveryPartnerService, Depends(get_partner_service)]
DeliveryPartnerServiceDep = PartnerDep


def get_event_service(session: SessionDep) -> ProductEventService:
    return ProductEventService(session)


ProductEventServiceDep = Annotated[ProductEventService, Depends(get_event_service)]


def get_product_service(
    session: SessionDep,
    partner_service: DeliveryPartnerServiceDep,
    event_service: ProductEventServiceDep,
) -> ProductService:
    return ProductService(session, partner_service, event_service)


ProductDep = Annotated[ProductService, Depends(get_product_service)]
