"""Endpoints of client statistics and system load."""

from datetime import datetime

import psycopg
from fastapi import APIRouter, Depends, HTTPException, Path, Query

from app.api.schemas import (
    ClientStatisticsResponse,
    SystemLoadByHourResponse,
    SystemLoadResponse,
    to_client_statistics_response,
    to_system_load_by_hour_response,
    to_system_load_response,
)
from app.db import get_db
from app.repositories.billing_repository import BillingRepository
from app.repositories.statistics_repository import StatisticsRepository
from app.services.statistics_service import StatisticsService

router = APIRouter(tags=["statistics"])


def get_statistics_service(conn: psycopg.Connection = Depends(get_db)) -> StatisticsService:
    """FastAPI dependency that builds the service with both repositories."""
    return StatisticsService(BillingRepository(conn), StatisticsRepository(conn))


def date_range(
    start: datetime | None = Query(
        default=None, description="First hour to include, without time zone."
    ),
    end: datetime | None = Query(
        default=None, description="First hour to exclude, without time zone."
    ),
) -> tuple[datetime | None, datetime | None]:
    """FastAPI dependency with the optional date filter of the statistics.

    The records are saved without time zone, so the dates must not have one
    either. A date like ``2023-09-01T00:00:00Z`` would be compared in a
    different time zone, and mixing dates with and without time zone can not be
    compared at all.

    Args:
        start: First hour to include, or None.
        end: First hour to exclude, or None.

    Returns:
        The tuple ``(start, end)``.

    Raises:
        HTTPException: 422 if a date has a time zone, or if both dates are given
            and start is not before end.
    """
    for name, value in (("start", start), ("end", end)):
        if value is not None and value.tzinfo is not None:
            raise HTTPException(status_code=422, detail=f"{name} must not include a time zone")

    if start is not None and end is not None and start >= end:
        raise HTTPException(status_code=422, detail="start must be before end")
    return start, end


@router.get("/client-statistics/{service_id}", response_model=ClientStatisticsResponse)
def client_statistics(
    service_id: int = Path(gt=0, description="Id of the service."),
    dates: tuple[datetime | None, datetime | None] = Depends(date_range),
    service: StatisticsService = Depends(get_statistics_service),
):
    """Consumption and injection statistics of a service.

    For each measure: total, average, max, min and peak hour. Also the number of
    hours, the first and last hour and the net balance (consumption minus
    injection). `start` and `end` are optional, `start` is included and `end`
    is not.

    Errors: 404 if the service does not exist or has no data in the range,
    422 if `start` is not before `end`.
    """
    start, end = dates
    stats = service.client_statistics(service_id, start, end)
    return to_client_statistics_response(stats)


@router.get("/system-load", response_model=SystemLoadResponse)
def system_load(
    dates: tuple[datetime | None, datetime | None] = Depends(date_range),
    service: StatisticsService = Depends(get_statistics_service),
):
    """Consumption of all the services together, hour by hour.

    Also returns the hour with the highest load. `start` and `end` are optional,
    `start` is included and `end` is not. Without data the list is empty.

    Errors: 422 if `start` is not before `end`.
    """
    start, end = dates
    hours = service.system_load(start, end)
    return to_system_load_response(hours)


@router.get("/system-load/by-hour", response_model=SystemLoadByHourResponse)
def system_load_by_hour(
    dates: tuple[datetime | None, datetime | None] = Depends(date_range),
    service: StatisticsService = Depends(get_statistics_service),
):
    """Average consumption of all the services by hour of the day.

    Shows at what time of the day the system usually has more load. For each
    hour from 0 to 23, the consumption of all the services is added and then
    averaged over the days of the range. Also returns the hour with the highest
    average. `start` and `end` are optional, `start` is included and `end` is
    not. Without data the list is empty.

    Errors: 422 if `start` is not before `end`.
    """
    start, end = dates
    hours = service.system_load_by_hour(start, end)
    return to_system_load_by_hour_response(hours)
