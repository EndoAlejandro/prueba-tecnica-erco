"""Request and response models of the API and the functions to build them"""

from datetime import datetime
from decimal import ROUND_HALF_UP, Decimal
from enum import StrEnum

from pydantic import BaseModel, Field

from app.domain.models import Concept, HourlyExcess, Invoice


class InvoiceRequest(BaseModel):
    service_id: int
    year: int
    month: int = Field(ge=1, le=12)


class ConceptName(StrEnum):
    EA = "ea"
    EC = "ec"
    EE1 = "ee1"
    EE2 = "ee2"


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


class HourlyExcessResponse(BaseModel):
    timestamp: datetime
    quantity: Decimal
    price: Decimal
    value: Decimal


class ConceptCalculationResponse(BaseModel):
    service_id: int
    year: int
    month: int
    concept: ConceptResponse
    # hour by hour detail, only for ee2
    excess_hours: list[HourlyExcessResponse] | None = None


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


def to_hourly_excess_response(hour: HourlyExcess) -> HourlyExcessResponse:
    return HourlyExcessResponse(
        timestamp=hour.timestamp,
        quantity=hour.quantity,
        price=hour.price,
        value=round_2(hour.value),
    )
