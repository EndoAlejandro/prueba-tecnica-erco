from datetime import datetime

import psycopg
from fastapi import APIRouter, Depends, HTTPException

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


@router.get("/client-statistics/{service_id}", response_model=ClientStatisticsResponse)
def client_statistics(
    service_id: int,
    start: datetime | None = None,
    end: datetime | None = None,
    service: StatisticsService = Depends(get_statistics_service),
):
    """Consumption and injection stats of a service. start is included, end is not"""
    stats = service.client_statistics(service_id, start, end)
    if stats is None:
        raise HTTPException(status_code=404, detail="Service not found or no data in that range")
    return to_client_statistics_response(stats)


@router.get("/system-load", response_model=SystemLoadResponse)
def system_load(
    start: datetime | None = None,
    end: datetime | None = None,
    service: StatisticsService = Depends(get_statistics_service),
):
    """Total consumption of all the services hour by hour. start is included, end is not"""
    return to_system_load_response(service.system_load(start, end))
