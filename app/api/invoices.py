import psycopg
from fastapi import APIRouter, Depends, HTTPException

from app.api.schemas import InvoiceRequest, InvoiceResponse, to_invoice_response
from app.db import get_db
from app.repositories.billing_repository import BillingRepository
from app.services.invoice_service import InvoiceService

# tag for docs
router = APIRouter(tags=["invoices"])


@router.post("/calculate-invoice", response_model=InvoiceResponse)
def calculate_invoice(request: InvoiceRequest, conn: psycopg.Connection = Depends(get_db)):
    service = InvoiceService(BillingRepository(conn))
    invoice = service.calculate_invoice(request.service_id, request.year, request.month)
    if invoice is None:
        raise HTTPException(status_code=404, detail="Service not found or no data for that month")
    return to_invoice_response(invoice)
