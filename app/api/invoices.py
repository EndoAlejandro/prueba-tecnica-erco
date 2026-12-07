"""Endpoint to calculate the full invoice."""

import psycopg
from fastapi import APIRouter, Depends

from app.api.schemas import InvoiceRequest, InvoiceResponse, to_invoice_response
from app.db import get_db
from app.repositories.billing_repository import BillingRepository
from app.services.invoice_service import InvoiceService

# tag for docs
router = APIRouter(tags=["invoices"])


@router.post("/calculate-invoice", response_model=InvoiceResponse)
def calculate_invoice(request: InvoiceRequest, conn: psycopg.Connection = Depends(get_db)):
    """Calculate the invoice of a service for one month.

    Returns the four concepts (EA, EC, EE1 and EE2) and the total. EE1 and EE2
    are negative because they are paid back to the client.

    Errors: 404 if the service does not exist or has no data in that month,
    409 if its tariff or an XM price is missing, 422 if the body is not valid.
    """
    service = InvoiceService(BillingRepository(conn))
    invoice = service.calculate_invoice(request.service_id, request.year, request.month)
    return to_invoice_response(invoice)
