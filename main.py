from contextlib import asynccontextmanager
from time import perf_counter
from uuid import UUID, uuid4

from fastapi import Depends, FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse
from fastapi.routing import APIRoute
from scalar_fastapi import get_scalar_api_reference

from app.api import routers
from app.core.exception import add_exception_handler
from app.database.session import create_db_table
from app.worker.tasks import write_access_log


def operation_id_from_route_name(route: APIRoute) -> str:
    return route.name


tags_metadata = [
    {
        "name": "Product",
        "description": "Create and manage products for delivery, tags, reviews, and tracking.",
    },
    {
        "name": "Seller",
        "description": "Seller registration, authentication, verification, and password reset.",
    },
    {
        "name": "Delivery Partner",
        "description": "Delivery partner onboarding, capacity management, and shipment updates.",
    },
]

description = """
RishabhShip Backend API (by Rishabh Shukla) helps sellers and delivery partners manage products and deliveries.

### For sellers
- Register, verify email, and manage products.
- Track shipment events and cancel orders.

### For delivery partners
- Register serviceable zip codes and capacity.
- Update delivery statuses and notify customers.
"""


@asynccontextmanager
async def lifespan(app: FastAPI):
    await create_db_table()
    yield


app = FastAPI(
    lifespan=lifespan,
    title="RishabhShip API",
    summary="Delivery management for sellers and delivery partners",
    description=description,
    version="1.0.0",
    docs_url="/docs",
    openapi_tags=tags_metadata,
    generate_unique_id_function=operation_id_from_route_name,
)

app.include_router(routers.router)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["GET", "POST", "PATCH", "DELETE"],
    allow_headers=["Authorization", "Content-Type"],
    allow_credentials=False,
)


@app.middleware("http")
async def custom_middleware(request: Request, call_next):
    start = perf_counter()
    response = await call_next(request)
    total_time = perf_counter() - start
    response.headers["X-Process-Time"] = f"{total_time:.4f}"
    write_access_log(
        f"Total Response time : {total_time:.4f}s {request.method} {request.url.path} {response.status_code}"
    )
    return response


add_exception_handler(app)


@app.get("/scalar", include_in_schema=False)
async def scalar_docs() -> HTMLResponse:
    return get_scalar_api_reference(
        openapi_url=app.openapi_url,
        title=app.title,
    )


def get_id() -> UUID:
    return uuid4()


@app.get("/")
async def home(id: UUID = Depends(get_id)):
    return {"detail": id}
