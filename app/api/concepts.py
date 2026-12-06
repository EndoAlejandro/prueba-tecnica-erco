"""Endpoint to calculate one concept of the invoice."""

import psycopg
from fastapi import APIRouter, Depends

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
    """Calculate only one concept (ea, ec, ee1 or ee2) of the invoice.

    For EE2 the response also has `excess_hours`, the hours whose injection is
    above the consumption of the month, with the kWh and the XM price of each
    one.

    Errors: 404 if the service does not exist or has no data in that month,
    409 if the tariff or an XM price is missing, 422 if the concept or the body
    is not valid.
    """
    service = InvoiceService(BillingRepository(conn))
    result = service.calculate_concept(
        request.service_id, request.year, request.month, concept.value
    )

    excess_hours = None
    if concept == ConceptName.EE2:
        excess_hours = [to_hourly_excess_response(hour) for hour in result.excess_hours]

    return ConceptCalculationResponse(
        service_id=request.service_id,
        year=request.year,
        month=request.month,
        concept=to_concept_response(result),
        excess_hours=excess_hours,
    )
