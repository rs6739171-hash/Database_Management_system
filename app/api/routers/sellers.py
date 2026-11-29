from typing import Annotated

from fastapi import APIRouter, Depends, Form, HTTPException, Request
from fastapi.security.oauth2 import OAuth2PasswordRequestForm
from fastapi.templating import Jinja2Templates
from pydantic import EmailStr
from redis import RedisError

from app.api.dependencies import SellerDep, SellerServiceDep, get_seller_access_token
from app.config import app_settings
from app.database.models import Seller
from app.database.reddis import add_jti_to_blacklist
from app.schema.seller import SellerCreate
from app.utils import TEMPLATE_DIR

router = APIRouter(prefix="/seller", tags=["Seller"])
templates = Jinja2Templates(TEMPLATE_DIR)


@router.post("/signup")
async def register_seller(seller: SellerCreate, service: SellerDep) -> Seller:
    return await service.add(seller)


@router.post("/login")
async def login(
    request_form: Annotated[OAuth2PasswordRequestForm, Depends()],
    service: SellerDep,
):
    token = await service.login(request_form.username, request_form.password)
    return {"access_token": token, "token_type": "bearer"}


@router.get("/dashboard")
async def get_dashboard(seller: SellerServiceDep):
    if seller:
        return {"Details": seller, "Status": "Successfully Logged In"}
    raise HTTPException(status_code=401, detail="Invalid Token")


@router.get("/logout")
async def logout_seller(
    token_data: Annotated[dict, Depends(get_seller_access_token)],
):
    jti: str = token_data["jti"]
    try:
        await add_jti_to_blacklist(jti)
    except RedisError:
        raise HTTPException(status_code=503, detail="Redis Down")
    return {"message": "Logout Successful"}


@router.get("/verify")
async def verify_seller_email(token: str, service: SellerDep):
    await service.verify_email(token)
    return {"detail": "Account Verified"}


@router.get("/forgot_password")
async def forgot_password(email: EmailStr, service: SellerDep):
    await service.send_password_reset_link(email, router.prefix)
    return {"detail": "Check email for password reset link"}


@router.get("/reset_password_form", include_in_schema=False)
async def reset_password_form(request: Request, token: str):
    return templates.TemplateResponse(
        request=request,
        name="password/reset.html",
        context={
            "reset_url": f"http://{app_settings.APP_DOMAIN}{router.prefix}/reset_password?token={token}"
        },
    )


@router.post("/reset_password", include_in_schema=False)
async def reset_password(
    request: Request,
    token: str,
    password: Annotated[str, Form()],
    service: SellerDep,
):
    is_success = await service.reset_password(token, password)
    return templates.TemplateResponse(
        request=request,
        name=(
            "password/reset_success.html"
            if is_success
            else "password/reset_failed.html"
        ),
    )
