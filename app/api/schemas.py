"""Request and response models of the API and the functions to build them.

The responses round quantities and money values to 2 decimals. The domain
keeps the full precision and the rounding is done only here, at the end.
``Decimal`` values are serialized as strings in the JSON so no precision is
lost on the client side.
"""

from datetime import datetime
from decimal import ROUND_HALF_UP, Decimal
from enum import StrEnum

from pydantic import BaseModel, Field

from app.domain.models import (
    ClientStatistics,
    Concept,
    HourlyExcess,
    HourlyLoad,
    HourOfDayLoad,
    Invoice,
    MeasureStats,
)

# --- requests ---------------------------------------------------------------


class InvoiceRequest(BaseModel):
    """Service and month to calculate."""

    service_id: int = Field(gt=0, description="Id of the service.", examples=[2478])
    year: int = Field(ge=2000, le=2100, description="Year of the invoice.", examples=[2023])
    month: int = Field(ge=1, le=12, description="Month of the invoice, 1 to 12.", examples=[9])


class ConceptName(StrEnum):
    """Concepts that can be calculated one by one."""

    EA = "ea"
    EC = "ec"
    EE1 = "ee1"
    EE2 = "ee2"


# --- invoice and concepts ---------------------------------------------------


class ConceptResponse(BaseModel):
    """One concept of the invoice."""

    name: str = Field(description="EA, EC, EE1 or EE2.")
    quantity: Decimal = Field(description="Energy in kWh, rounded to 2 decimals.")
    rate: Decimal | None = Field(description="Rate in $/kWh. Null for EE2, it changes every hour.")
    value: Decimal = Field(description="Value in $, rounded to 2 decimals. Negative is a credit.")


class InvoiceResponse(BaseModel):
    """Invoice of a service for one month."""

    service_id: int
    year: int
    month: int
    concepts: list[ConceptResponse] = Field(description="EA, EC, EE1 and EE2, in that order.")
    total: Decimal = Field(description="Sum of the concepts, rounded to 2 decimals.")


class HourlyExcessResponse(BaseModel):
    """One hour with injection above the consumption of the month."""

    timestamp: datetime = Field(description="Start of the hour.")
    quantity: Decimal = Field(description="kWh of excess in that hour.")
    price: Decimal = Field(description="XM price of that hour in $/kWh.")
    value: Decimal = Field(description="Value of the hour in $, negative, rounded to 2 decimals.")


class ConceptCalculationResponse(BaseModel):
    """Result of calculating a single concept."""

    service_id: int
    year: int
    month: int
    concept: ConceptResponse
    excess_hours: list[HourlyExcessResponse] | None = Field(
        default=None,
        description="Hour by hour detail. Only for EE2, null for the other concepts.",
    )


# --- statistics -------------------------------------------------------------


class MeasureStatsResponse(BaseModel):
    """Statistics of consumption or injection."""

    total: Decimal = Field(description="Sum of all the hours in kWh, rounded to 2 decimals.")
    average: Decimal = Field(description="Average per hour in kWh, rounded to 2 decimals.")
    max: Decimal = Field(description="Highest hourly value in kWh.")
    min: Decimal = Field(description="Lowest hourly value in kWh.")
    peak_hour: datetime = Field(description="Hour of the highest value.")


class ClientStatisticsResponse(BaseModel):
    """Consumption and injection statistics of a service."""

    service_id: int
    first_hour: datetime = Field(description="First hour with data in the range.")
    last_hour: datetime = Field(description="Last hour with data in the range.")
    hours: int = Field(description="Number of hours with data.")
    consumption: MeasureStatsResponse
    injection: MeasureStatsResponse
    net_balance: Decimal = Field(
        description="Consumption minus injection. Negative when the client injected more."
    )


class HourlyLoadResponse(BaseModel):
    """Load of the system in one hour."""

    timestamp: datetime = Field(description="Start of the hour.")
    consumption: Decimal = Field(description="Consumption of all the services in kWh.")
    services: int = Field(description="Number of services with data in that hour.")


class SystemLoadResponse(BaseModel):
    """Load of the system hour by hour."""

    hours: list[HourlyLoadResponse]
    peak_hour: HourlyLoadResponse | None = Field(
        description="Hour with the highest consumption. Null if there is no data."
    )


class HourOfDayLoadResponse(BaseModel):
    """Average load of the system at one hour of the day."""

    hour: int = Field(description="Hour of the day, from 0 to 23.", examples=[17])
    average_consumption: Decimal = Field(
        description="Average consumption of all the services at that hour in kWh."
    )
    days: int = Field(description="Number of days used in the average.")


class SystemLoadByHourResponse(BaseModel):
    """Average load of the system by hour of the day."""

    hours: list[HourOfDayLoadResponse]
    peak_hour: HourOfDayLoadResponse | None = Field(
        description="Hour of the day with the highest average. Null if there is no data."
    )


# --- conversion from the domain ---------------------------------------------


def round_2(value: Decimal) -> Decimal:
    """Round to 2 decimals, half up (0.005 goes to 0.01)."""
    return value.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def to_concept_response(concept: Concept) -> ConceptResponse:
    """Convert a domain concept, rounding quantity and value. The rate is kept as is."""
    return ConceptResponse(
        name=concept.name,
        quantity=round_2(concept.quantity),
        rate=concept.rate,
        value=round_2(concept.value),
    )


def to_invoice_response(invoice: Invoice) -> InvoiceResponse:
    """Convert a domain invoice. The total is rounded after adding the full values."""
    return InvoiceResponse(
        service_id=invoice.service_id,
        year=invoice.year,
        month=invoice.month,
        concepts=[to_concept_response(concept) for concept in invoice.concepts],
        total=round_2(invoice.total),
    )


def to_hourly_excess_response(hour: HourlyExcess) -> HourlyExcessResponse:
    """Convert one hour of EE2, rounding only its value."""
    return HourlyExcessResponse(
        timestamp=hour.timestamp,
        quantity=hour.quantity,
        price=hour.price,
        value=round_2(hour.value),
    )


def to_measure_stats_response(stats: MeasureStats) -> MeasureStatsResponse:
    """Convert the statistics of one measure, rounding total and average."""
    return MeasureStatsResponse(
        total=round_2(stats.total),
        average=round_2(stats.average),
        max=stats.max,
        min=stats.min,
        peak_hour=stats.peak_hour,
    )


def to_client_statistics_response(stats: ClientStatistics) -> ClientStatisticsResponse:
    """Convert the statistics of a service."""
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
    """Convert the hourly load and find the hour with the highest consumption."""
    items = [
        HourlyLoadResponse(
            timestamp=hour.timestamp,
            consumption=hour.consumption,
            services=hour.services,
        )
        for hour in hours
    ]

    peak_hour = None
    if items:
        peak_hour = max(items, key=lambda item: item.consumption)

    return SystemLoadResponse(hours=items, peak_hour=peak_hour)


def to_system_load_by_hour_response(hours: list[HourOfDayLoad]) -> SystemLoadByHourResponse:
    """Convert the load by hour of the day, rounding the averages, and find its peak."""
    items = [
        HourOfDayLoadResponse(
            hour=hour.hour,
            average_consumption=round_2(hour.average_consumption),
            days=hour.days,
        )
        for hour in hours
    ]

    peak_hour = None
    if items:
        peak_hour = max(items, key=lambda item: item.average_consumption)

    return SystemLoadByHourResponse(hours=items, peak_hour=peak_hour)
