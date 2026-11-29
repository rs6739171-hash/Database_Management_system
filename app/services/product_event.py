from sqlalchemy.ext.asyncio import AsyncSession

from app.config import app_settings
from app.database.models import Product, ProductEvent, ProductStatus
from app.services.base import BaseService
from app.utils import generate_url_safe_token
from app.worker.tasks import dispatch_mail_with_template


class ProductEventService(BaseService[ProductEvent]):
    """Creates timeline events and triggers notifications for order updates."""

    def __init__(self, session: AsyncSession):
        super().__init__(ProductEvent, session)

    def _get_latest_timeline(self, product: Product) -> ProductEvent | None:
        if not product.timeline:
            return None
        return max(product.timeline, key=lambda event: event.created_at)

    def _generate_description(self, status: ProductStatus, location: int) -> str:
        match status:
            case ProductStatus.placed:
                return "assigned delivery partner"
            case ProductStatus.delivered:
                return "successfully delivered"
            case ProductStatus.cancelled:
                return "cancelled by seller"
            case _:
                return f"scanned at {location}"

    def _notify(self, product: Product, status: ProductStatus) -> None:
        if not product.client_contact_email:
            return

        subject = ""
        template_name = ""
        context: dict = {"domain": app_settings.APP_DOMAIN}

        match status:
            case ProductStatus.placed:
                subject = "Your order is shipped"
                context["seller"] = product.seller.name
                context["partner"] = (
                    product.delivery_partner.name
                    if product.delivery_partner
                    else "Carrier"
                )
                context["id"] = str(product.id)
                template_name = "mail-placed.html"
            case ProductStatus.out_for_delivery:
                subject = "Your order is arriving"
                context["seller"] = product.seller.name
                context["partner"] = (
                    product.delivery_partner.name
                    if product.delivery_partner
                    else "Carrier"
                )
                context["id"] = str(product.id)
                template_name = "mail-out-for-delivery.html"
            case ProductStatus.delivered:
                token = generate_url_safe_token({"id": str(product.id)})
                subject = "Your order is delivered"
                context["seller"] = product.seller.name
                context["review_url"] = (
                    f"http://{app_settings.APP_DOMAIN}/product/review?token={token}"
                )
                template_name = "mail-delivered.html"
            case _:
                return

        dispatch_mail_with_template(
            recipient=[product.client_contact_email],
            subject=subject,
            context=context,
            template_name=template_name,
        )

    async def add(
        self,
        product: Product,
        location: int | None = None,
        status: ProductStatus | None = None,
        description: str | None = None,
    ) -> ProductEvent:
        latest_event = self._get_latest_timeline(product)

        if latest_event is not None:
            location = location if location is not None else latest_event.location
            status = status if status is not None else latest_event.status

        resolved_location = location if location is not None else product.destination
        resolved_status = status if status is not None else ProductStatus.placed

        new_event = ProductEvent(
            location=resolved_location,
            status=resolved_status,
            description=(
                description
                if description is not None
                else self._generate_description(resolved_status, resolved_location)
            ),
            product_id=product.id,
        )
        created = await self._add(new_event)
        self._notify(product, resolved_status)
        return created
