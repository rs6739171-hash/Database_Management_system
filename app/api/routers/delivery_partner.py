from redis import RedisError
from app.database.reddis import add_jti_to_blacklist
from typing import Annotated
from fastapi.security.oauth2 import OAuth2PasswordRequestForm
from app.database.models import DeliveryPartner
from app.schema.delivery_partner import DeliveryPartnercreate, DeliveryPartnerRead, DeliveryPartnerUPdate
from fastapi import APIRouter, Depends, HTTPException
from app.api.dependencies import PartnerDep, DeliveryPartnerDep, get_partner_access_token
from app.services.delivery_partner import DeliveryPartnerService

router = APIRouter(prefix="/delivery-partner", tags=["Delivery Partner"])


@router.post('/')
async def update_delivery_partner(
    partner_update: DeliveryPartnerUPdate,
    partner: DeliveryPartnerDep,
    service: PartnerDep):
    if not partner:
        raise HTTPException(status_code=401, detail="Invalid Token")
    return await service.update(partner, partner_update)

@router.post("/signup",response_model=DeliveryPartnerRead)
async def register_delivery_partner(
    partner : DeliveryPartnercreate,
    service:PartnerDep):
    return await service.add(partner)

@router.post('/login')
async def create_partner_access_token(
    service: PartnerDep,
    form_data: Annotated[OAuth2PasswordRequestForm, Depends()]
):
    return await service.login(form_data.username, form_data.password)