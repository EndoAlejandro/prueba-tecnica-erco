from datetime import datetime

from app.domain.models import ClientStatistics, HourlyLoad
from app.repositories.billing_repository import BillingRepository
from app.repositories.statistics_repository import StatisticsRepository


class StatisticsService:
    def __init__(self, billing: BillingRepository, statistics: StatisticsRepository):
        self.billing = billing
        self.statistics = statistics

    def client_statistics(
        self, service_id: int, start: datetime | None, end: datetime | None
    ) -> ClientStatistics | None:
        """Returns None when the service does not exist or has no data in that range"""
        if self.billing.get_service(service_id) is None:
            return None
        return self.statistics.get_client_statistics(service_id, start, end)

    def system_load(self, start: datetime | None, end: datetime | None) -> list[HourlyLoad]:
        return self.statistics.get_system_load(start, end)
