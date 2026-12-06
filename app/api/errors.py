"""Conversion of the domain errors into HTTP responses."""

import logging

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from app.domain.exceptions import (
    BillingError,
    MissingPriceError,
    NoDataError,
    ServiceNotFoundError,
    TariffNotFoundError,
)

logger = logging.getLogger(__name__)

# 409 means the request is fine but the data in the database is not complete
STATUS_CODES = {
    ServiceNotFoundError: 404,
    NoDataError: 404,
    TariffNotFoundError: 409,
    MissingPriceError: 409,
}


async def billing_error_handler(request: Request, exc: BillingError) -> JSONResponse:
    """Answer with the status code of the error and ``{"detail": message}``.

    The 409 errors are logged as warnings because they mean that some data is
    missing in the database and someone should check it.

    Args:
        request: Request that raised the error.
        exc: The domain error.

    Returns:
        JSON response with the same format FastAPI uses for its own errors.
    """
    status_code = STATUS_CODES.get(type(exc), 400)
    if status_code == 409:
        logger.warning("Data problem on %s: %s", request.url.path, exc)
    return JSONResponse(status_code=status_code, content={"detail": str(exc)})


def register_error_handlers(app: FastAPI) -> None:
    """Register the handler for all the errors that inherit from ``BillingError``."""
    app.add_exception_handler(BillingError, billing_error_handler)
