"""Calculation of the invoice and of each concept for a service and a month."""

from decimal import Decimal

from app.domain.calculations import (
    calculate_ea,
    calculate_ec,
    calculate_ee1,
    calculate_ee2,
)
from app.domain.exceptions import NoDataError, ServiceNotFoundError, TariffNotFoundError
from app.domain.models import Concept, Invoice, Service, Tariff
from app.repositories.billing_repository import BillingRepository


class InvoiceService:
    """Gets the data from the repository and runs the domain calculations.

    Args:
        repository: Source of services, tariffs and measures. In the unit tests
            it is replaced by a fake repository with data in memory.
    """

    def __init__(self, repository: BillingRepository):
        self.repository = repository

    def calculate_invoice(self, service_id: int, year: int, month: int) -> Invoice:
        """Calculate the four concepts of the invoice of a month.

        Args:
            service_id: Id of the service.
            year: Year of the invoice.
            month: Month of the invoice, from 1 to 12.

        Returns:
            The invoice with EA, EC, EE1 and EE2, in that order.

        Raises:
            ServiceNotFoundError: If the service does not exist.
            NoDataError: If the service has no records in that month.
            TariffNotFoundError: If there is no tariff for the service.
            MissingPriceError: If an hour with excess has no XM price.
        """
        service, consumption, injection = self._get_month_data(service_id, year, month)
        tariff = self._get_tariff(service)
        excess_hours = self.repository.get_excess_hours(service_id, year, month, consumption)

        concepts = [
            calculate_ea(consumption, tariff),
            calculate_ec(injection, tariff),
            calculate_ee1(consumption, injection, tariff),
            calculate_ee2(excess_hours),
        ]
        return Invoice(service_id=service_id, year=year, month=month, concepts=concepts)

    def calculate_concept(self, service_id: int, year: int, month: int, concept: str) -> Concept:
        """Calculate only one concept of the invoice.

        Only the data that the concept needs is loaded: EE2 does not use the
        tariff and the other concepts do not use the hourly prices.

        Args:
            service_id: Id of the service.
            year: Year of the invoice.
            month: Month of the invoice, from 1 to 12.
            concept: "ea", "ec", "ee1" or "ee2".

        Returns:
            The calculated concept.

        Raises:
            ServiceNotFoundError: If the service does not exist.
            NoDataError: If the service has no records in that month.
            TariffNotFoundError: If the concept needs the tariff and there is none.
            MissingPriceError: If the concept is EE2 and an hour with excess has
                no XM price.
            ValueError: If the concept name is not one of the four.
        """
        service, consumption, injection = self._get_month_data(service_id, year, month)

        # ee2 does not use the tariff, only the hourly XM prices
        if concept == "ee2":
            excess_hours = self.repository.get_excess_hours(service_id, year, month, consumption)
            return calculate_ee2(excess_hours)

        tariff = self._get_tariff(service)
        if concept == "ea":
            return calculate_ea(consumption, tariff)
        if concept == "ec":
            return calculate_ec(injection, tariff)
        if concept == "ee1":
            return calculate_ee1(consumption, injection, tariff)
        raise ValueError(f"Unknown concept {concept}")

    def _get_month_data(
        self, service_id: int, year: int, month: int
    ) -> tuple[Service, Decimal, Decimal]:
        """Load the service and its totals of the month, or raise if they are missing."""
        service = self.repository.get_service(service_id)
        if service is None:
            raise ServiceNotFoundError(service_id)

        totals = self.repository.get_monthly_totals(service_id, year, month)
        if totals is None:
            raise NoDataError(f"Service {service_id} has no data for {year}-{month:02d}")

        consumption, injection = totals
        return service, consumption, injection

    def _get_tariff(self, service: Service) -> Tariff:
        """Load the tariff of the service, or raise if it is missing."""
        tariff = self.repository.get_tariff(service)
        if tariff is None:
            raise TariffNotFoundError(
                f"No tariff for market {service.id_market}, voltage level "
                f"{service.voltage_level} and cdi {service.cdi}"
            )
        return tariff
