from fastapi import FastAPI, Request, status
from fastapi.exceptions import ResponseValidationError
from fastapi.responses import JSONResponse
from rich import print
from rich.panel import Panel


class AppError(Exception):
    """Base exception for all exceptions raised in the API."""

    status: int = status.HTTP_400_BAD_REQUEST


class EntityNotFound(AppError):
    """Entity not found in database."""

    status = status.HTTP_404_NOT_FOUND


class ClientNotAuthorized(AppError):
    """Client is not authorized to perform the action."""

    status = status.HTTP_401_UNAUTHORIZED


class ClientNotVerified(AppError):
    """Client email is not verified."""

    status = status.HTTP_401_UNAUTHORIZED


class NothingToUpdate(AppError):
    """No data provided to update."""

    status = status.HTTP_400_BAD_REQUEST


class BadCredentials(AppError):
    """Email or Password is not correct"""

    status = status.HTTP_401_UNAUTHORIZED


class InvalidToken(AppError):
    """Invalid Token"""

    status = status.HTTP_401_UNAUTHORIZED


class DeliveryPartnerNotAvailable(AppError):
    """No delivery partner available"""

    status = status.HTTP_406_NOT_ACCEPTABLE


class DeliveryPartnerCapacityExceeded(AppError):
    """Delivery partner has reached their max handling capacity."""

    status = status.HTTP_406_NOT_ACCEPTABLE


def _make_handler(status_code: int, detail: str):
    async def handler(request: Request, exc: Exception) -> JSONResponse:
        print(Panel(f"Handled {exc.__class__.__name__}: {detail}"))
        return JSONResponse(status_code=status_code, content={"detail": detail})

    return handler


async def response_validation_error_handler(
    request: Request, exc: ResponseValidationError
) -> JSONResponse:
    print(Panel(f"Handled {exc.__class__.__name__}"))
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={"detail": "Response has validation error"},
        headers={"X-Error": exc.__class__.__name__},
    )


async def internal_server_error_handler(
    request: Request, exc: Exception
) -> JSONResponse:
    print(Panel(f"Handled {exc.__class__.__name__}"))
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={"detail": "Something went wrong"},
        headers={"X-Error": exc.__class__.__name__},
    )


def add_exception_handler(app: FastAPI) -> None:
    for subclass in AppError.__subclasses__():
        app.add_exception_handler(
            subclass,
            _make_handler(
                status_code=subclass.status,
                detail=(subclass.__doc__ or subclass.__name__).rstrip("."),
            ),
        )
    app.add_exception_handler(ResponseValidationError, response_validation_error_handler)
    app.add_exception_handler(
        status.HTTP_500_INTERNAL_SERVER_ERROR, internal_server_error_handler
    )
