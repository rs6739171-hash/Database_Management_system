from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Form, HTTPException, Request, status
from fastapi.templating import Jinja2Templates

from app.api.dependencies import (
    ActorDep,
    CurrentSellerDep,
    ProductDep,
    SessionDep,
)
from app.config import app_settings
from app.core.exception import ClientNotAuthorized
from app.database.models import DeliveryPartner, Product, Seller, TagName
from app.schema.models import ProductCreate, ProductRead, ProductUpdate
from app.utils import TEMPLATE_DIR

router = APIRouter(prefix="/product", tags=["Product"])
templates = Jinja2Templates(TEMPLATE_DIR)


@router.post("/tag", response_model=ProductRead)
async def add_tag_to_product(
    id: UUID,
    tag_name: TagName,
    service: ProductDep,
    _: CurrentSellerDep,
) -> Product:
    return await service.add_tag(id, tag_name)


@router.delete("/tag", response_model=ProductRead)
async def remove_tag_from_product(
    id: UUID,
    tag_name: TagName,
    service: ProductDep,
    _: CurrentSellerDep,
) -> Product:
    return await service.remove_tag(id, tag_name)


@router.get("/tagged", response_model=list[ProductRead])
async def get_products_by_tag(
    tag_name: TagName,
    session: SessionDep,
):
    tag = await tag_name.tag(session)
    if tag is None:
        return []
    return tag.products


@router.post("/review")
async def submit_review(
    token: str,
    service: ProductDep,
    rating: Annotated[int, Form(ge=1, le=5)],
    comment: Annotated[str | None, Form()] = None,
):
    await service.rate(token, rating, comment)
    return {"detail": "Review Submitted"}


@router.get("/review", include_in_schema=False)
async def get_review_form(request: Request, token: str):
    review_url = f"http://{app_settings.APP_DOMAIN}{router.prefix}/review?token={token}"
    return templates.TemplateResponse(
        request=request,
        name="review.html",
        context={"review_url": review_url},
    )


@router.get("/track", include_in_schema=False)
async def get_tracking(request: Request, id: UUID, service: ProductDep):
    product = await service.get(id)
    context = product.model_dump()
    context["status"] = product.status
    context["seller"] = product.seller.name
    context["partner"] = (
        product.delivery_partner.name if product.delivery_partner else "Unassigned"
    )
    context["timeline"] = product.timeline[::-1]
    return templates.TemplateResponse(
        request=request,
        name="track.html",
        context=context,
    )


@router.get("/cancel", response_model=ProductRead)
async def cancel_product(
    id: UUID,
    seller: CurrentSellerDep,
    service: ProductDep,
) -> Product:
    return await service.cancel(id, seller)


@router.get("/", response_model=ProductRead)
async def get_product(
    id: UUID,
    service: ProductDep,
    _: CurrentSellerDep,
) -> Product:
    return await service.get(id)


@router.post(
    "/",
    summary="Create a product",
    description="Submit a product for delivery. **Sellers** can track it after creation.",
    response_model=ProductRead,
    responses={
        406: {
            "description": "No delivery partner is available.",
            "content": {
                "application/json": {
                    "example": {"detail": "No delivery partner available"}
                }
            },
        }
    },
)
async def create_product(
    data: ProductCreate,
    service: ProductDep,
    seller: CurrentSellerDep,
) -> Product:
    return await service.add(data, seller)


@router.patch("/", response_model=ProductRead)
async def patch_product(
    id: UUID,
    body: ProductUpdate,
    service: ProductDep,
    actor: ActorDep,
) -> Product:
    data = body.model_dump(exclude_none=True)
    if not data:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail="No data provided"
        )

    if isinstance(actor, DeliveryPartner):
        return await service.update(id, body, partner=actor)

    product = await service.get(id)
    if product.seller_id != actor.id:
        raise ClientNotAuthorized()
    return await service.update(id, body)


@router.delete("/")
async def delete_product(
    id: UUID,
    service: ProductDep,
    _: CurrentSellerDep,
) -> dict[str, str]:
    success = await service.delete(id)
    if not success:
        raise HTTPException(status_code=404, detail="Product not found")
    return {"message": f"Product {id} deleted successfully"}


@router.get("/{id}", response_model=ProductRead)
async def get_product_by_path(
    id: UUID,
    service: ProductDep,
) -> Product:
    return await service.get(id)
