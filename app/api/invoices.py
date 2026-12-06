from decimal import ROUND_HALF_UP, Decimal

import psycopg
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from app.db import get_db
from app.domain.models import Concept, Invoice
from app.repositories.billing_repository import BillingRepository
from app.services.invoice_service import InvoiceService

# tag for docs
router = APIRouter(tags=["invoices"])


class InvoiceRequest(BaseModel):
    service_id: int
    year: int
    month: int = Field(ge=1, le=12)


class ConceptResponse(BaseModel):
    name: str
    quantity: Decimal
    rate: Decimal | None
    value: Decimal


class InvoiceResponse(BaseModel):
    service_id: int
    year: int
    month: int
    concepts: list[ConceptResponse]
    total: Decimal


def round_2(value: Decimal) -> Decimal:
    return value.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def to_concept_response(concept: Concept) -> ConceptResponse:
    return ConceptResponse(
        name=concept.name,
        quantity=round_2(concept.quantity),
        rate=concept.rate,
        value=round_2(concept.value),
    )


def to_invoice_response(invoice: Invoice) -> InvoiceResponse:
    return InvoiceResponse(
        service_id=invoice.service_id,
        year=invoice.year,
        month=invoice.month,
        concepts=[to_concept_response(c) for c in invoice.concepts],
        total=round_2(invoice.total),
    )


@router.post("/calculate-invoice", response_model=InvoiceResponse)
def calculate_invoice(request: InvoiceRequest, conn: psycopg.Connection = Depends(get_db)):
    service = InvoiceService(BillingRepository(conn))
    invoice = service.calculate_invoice(request.service_id, request.year, request.month)
    if invoice is None:
        raise HTTPException(status_code=404, detail="Service not found or no data for that month")
    return to_invoice_response(invoice)
