from datetime import datetime

from app.domain.exceptions import NoDataError, ServiceNotFoundError
from app.domain.models import ClientStatistics, HourlyLoad
from app.repositories.billing_repository import BillingRepository
from app.repositories.statistics_repository import StatisticsRepository


class StatisticsService:
    def __init__(self, billing: BillingRepository, statistics: StatisticsRepository):
        self.billing = billing
        self.statistics = statistics

    def client_statistics(
        self, service_id: int, start: datetime | None, end: datetime | None
    ) -> ClientStatistics:
        if self.billing.get_service(service_id) is None:
            raise ServiceNotFoundError(service_id)

        stats = self.statistics.get_client_statistics(service_id, start, end)
        if stats is None:
            raise NoDataError(f"Service {service_id} has no data in that date range")
        return stats

    def system_load(self, start: datetime | None, end: datetime | None) -> list[HourlyLoad]:
        return self.statistics.get_system_load(start, end)
