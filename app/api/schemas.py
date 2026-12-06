"""Request and response models of the API and the functions to build them"""

from datetime import datetime
from decimal import ROUND_HALF_UP, Decimal
from enum import StrEnum

from pydantic import BaseModel, Field

from app.domain.models import (
    ClientStatistics,
    Concept,
    HourlyExcess,
    HourlyLoad,
    Invoice,
    MeasureStats,
)


class InvoiceRequest(BaseModel):
    service_id: int = Field(gt=0)
    year: int = Field(ge=2000, le=2100)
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


class MeasureStatsResponse(BaseModel):
    total: Decimal
    average: Decimal
    max: Decimal
    min: Decimal
    peak_hour: datetime


class ClientStatisticsResponse(BaseModel):
    service_id: int
    first_hour: datetime
    last_hour: datetime
    hours: int
    consumption: MeasureStatsResponse
    injection: MeasureStatsResponse
    net_balance: Decimal  # consumption - injection


class HourlyLoadResponse(BaseModel):
    timestamp: datetime
    consumption: Decimal
    services: int


class SystemLoadResponse(BaseModel):
    hours: list[HourlyLoadResponse]
    peak_hour: HourlyLoadResponse | None  # hour with the highest consumption


def to_measure_stats_response(stats: MeasureStats) -> MeasureStatsResponse:
    return MeasureStatsResponse(
        total=round_2(stats.total),
        average=round_2(stats.average),
        max=stats.max,
        min=stats.min,
        peak_hour=stats.peak_hour,
    )


def to_client_statistics_response(stats: ClientStatistics) -> ClientStatisticsResponse:
    return ClientStatisticsResponse(
        service_id=stats.service_id,
        first_hour=stats.first_hour,
        last_hour=stats.last_hour,
        hours=stats.hours,
        consumption=to_measure_stats_response(stats.consumption),
        injection=to_measure_stats_response(stats.injection),
        net_balance=round_2(stats.net_balance),
    )


def to_system_load_response(hours: list[HourlyLoad]) -> SystemLoadResponse:
    items = [
        HourlyLoadResponse(timestamp=h.timestamp, consumption=h.consumption, services=h.services)
        for h in hours
    ]
    peak = max(items, key=lambda h: h.consumption) if items else None
    return SystemLoadResponse(hours=items, peak_hour=peak)
