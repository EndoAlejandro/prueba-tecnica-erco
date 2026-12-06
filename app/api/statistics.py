from datetime import datetime

import psycopg
from fastapi import APIRouter, Depends, HTTPException, Path

from app.api.schemas import (
    ClientStatisticsResponse,
    SystemLoadResponse,
    to_client_statistics_response,
    to_system_load_response,
)
from app.db import get_db
from app.repositories.billing_repository import BillingRepository
from app.repositories.statistics_repository import StatisticsRepository
from app.services.statistics_service import StatisticsService

router = APIRouter(tags=["statistics"])


def get_statistics_service(conn: psycopg.Connection = Depends(get_db)) -> StatisticsService:
    return StatisticsService(BillingRepository(conn), StatisticsRepository(conn))


def date_range(
    start: datetime | None = None, end: datetime | None = None
) -> tuple[datetime | None, datetime | None]:
    """start is included and end is not"""
    if start is not None and end is not None and start >= end:
        raise HTTPException(status_code=422, detail="start must be before end")
    return start, end


@router.get("/client-statistics/{service_id}", response_model=ClientStatisticsResponse)
def client_statistics(
    service_id: int = Path(gt=0),
    dates: tuple[datetime | None, datetime | None] = Depends(date_range),
    service: StatisticsService = Depends(get_statistics_service),
):
    """Consumption and injection stats of a service. start is included, end is not"""
    start, end = dates
    return to_client_statistics_response(service.client_statistics(service_id, start, end))


@router.get("/system-load", response_model=SystemLoadResponse)
def system_load(
    dates: tuple[datetime | None, datetime | None] = Depends(date_range),
    service: StatisticsService = Depends(get_statistics_service),
):
    """Total consumption of all the services hour by hour. start is included, end is not"""
    start, end = dates
    return to_system_load_response(service.system_load(start, end))
