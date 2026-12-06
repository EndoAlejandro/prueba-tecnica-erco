from datetime import datetime
from decimal import Decimal
from enum import StrEnum

import psycopg
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

from app.api.invoices import ConceptResponse, InvoiceRequest, round_2, to_concept_response
from app.db import get_db
from app.repositories.billing_repository import BillingRepository
from app.services.invoice_service import InvoiceService

router = APIRouter(tags=["concepts"])


class ConceptName(StrEnum):
    EA = "ea"
    EC = "ec"
    EE1 = "ee1"
    EE2 = "ee2"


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


@router.post("/calculate-concept/{concept}", response_model=ConceptCalculationResponse)
def calculate_concept(
    concept: ConceptName,
    request: InvoiceRequest,
    conn: psycopg.Connection = Depends(get_db),
):
    service = InvoiceService(BillingRepository(conn))
    result = service.calculate_concept(
        request.service_id, request.year, request.month, concept.value
    )
    if result is None:
        raise HTTPException(status_code=404, detail="Service not found or no data for that month")

    excess_hours = None
    if concept == ConceptName.EE2:
        excess_hours = [
            HourlyExcessResponse(
                timestamp=h.timestamp,
                quantity=h.quantity,
                price=h.price,
                value=round_2(h.value),
            )
            for h in result.excess_hours
        ]

    return ConceptCalculationResponse(
        service_id=request.service_id,
        year=request.year,
        month=request.month,
        concept=to_concept_response(result),
        excess_hours=excess_hours,
    )
