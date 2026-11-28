from redis import RedisError
from app.database.reddis import add_jti_to_blacklist
from typing import Annotated
from fastapi.security.oauth2 import OAuth2PasswordRequestForm
from app.database.models import DeliveryPartner
from app.schema.delivery_partner import DeliveryPartner_create
from fastapi import APIRouter, Depends, HTTPException
from app.api.dependencies import PartnerDep, DeliveryPartnerDep, get_partner_access_token


router = APIRouter(prefix="/delivery-partner", tags=["Delivery Partner"])


@router.post("/signup")
async def register_partner(partner: DeliveryPartner_create, service: PartnerDep) -> DeliveryPartner:
    return await service.add(partner)


@router.post("/login")
async def login(request_form: Annotated[OAuth2PasswordRequestForm, Depends()], service: PartnerDep):
    token = await service.login(request_form.username, request_form.password)
    return {"access_token": token, "token_type": "bearer"}


@router.get("/dashboard")
async def get_dashboard(partner: DeliveryPartnerDep):
    if partner:
        return {"Details": partner, "Status": "Successfully Logged In"}
    raise HTTPException(status_code=401, detail="Invalid Token")


@router.get("/logout")
async def logout_partner(token_data: Annotated[dict, Depends(get_partner_access_token)]):
    jti: str = token_data["jti"]
    try:
        await add_jti_to_blacklist(jti)
    except RedisError:
        raise HTTPException(status_code=503, detail="Redis Down")
    return {"message": "Logout Successful"}
