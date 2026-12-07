"""Consumption statistics of a service and load of the whole system."""

from datetime import datetime

from app.domain.exceptions import NoDataError, ServiceNotFoundError
from app.domain.models import ClientStatistics, HourlyLoad, HourOfDayLoad
from app.repositories.billing_repository import BillingRepository
from app.repositories.statistics_repository import StatisticsRepository


class StatisticsService:
    """Validates the service and gets its statistics.

    Args:
        billing: Used to check that the service exists.
        statistics: Used to run the aggregated queries.
    """

    def __init__(self, billing: BillingRepository, statistics: StatisticsRepository):
        self.billing = billing
        self.statistics = statistics

    def client_statistics(
        self, service_id: int, start: datetime | None, end: datetime | None
    ) -> ClientStatistics:
        """Get the consumption and injection statistics of a service.

        Args:
            service_id: Id of the service.
            start: First hour to include, or None for all the data.
            end: First hour to exclude, or None for all the data.

        Returns:
            The statistics of the service in that range.

        Raises:
            ServiceNotFoundError: If the service does not exist.
            NoDataError: If the service has no records in that range.
        """
        if self.billing.get_service(service_id) is None:
            raise ServiceNotFoundError(service_id)

        stats = self.statistics.get_client_statistics(service_id, start, end)
        if stats is None:
            raise NoDataError(f"Service {service_id} has no data in that date range")
        return stats

    def system_load(self, start: datetime | None, end: datetime | None) -> list[HourlyLoad]:
        """Get the consumption of all the services together, hour by hour.

        Args:
            start: First hour to include, or None for all the data.
            end: First hour to exclude, or None for all the data.

        Returns:
            One item per hour, sorted by time. Empty if there is no data.
        """
        return self.statistics.get_system_load(start, end)

    def system_load_by_hour(
        self, start: datetime | None, end: datetime | None
    ) -> list[HourOfDayLoad]:
        """Get the average consumption of the system at each hour of the day.

        Args:
            start: First hour to include, or None for all the data.
            end: First hour to exclude, or None for all the data.

        Returns:
            One item per hour of the day, from 0 to 23. Empty if there is no data.
        """
        return self.statistics.get_system_load_by_hour(start, end)
