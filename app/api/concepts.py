import psycopg
from fastapi import APIRouter, Depends, HTTPException

from app.api.schemas import (
    ConceptCalculationResponse,
    ConceptName,
    InvoiceRequest,
    to_concept_response,
    to_hourly_excess_response,
)
from app.db import get_db
from app.repositories.billing_repository import BillingRepository
from app.services.invoice_service import InvoiceService

router = APIRouter(tags=["concepts"])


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
        excess_hours = [to_hourly_excess_response(h) for h in result.excess_hours]

    return ConceptCalculationResponse(
        service_id=request.service_id,
        year=request.year,
        month=request.month,
        concept=to_concept_response(result),
        excess_hours=excess_hours,
    )
