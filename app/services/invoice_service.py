from decimal import Decimal

from app.domain.calculations import (
    calculate_ea,
    calculate_ec,
    calculate_ee1,
    calculate_ee2,
)
from app.domain.models import Concept, Invoice, Service, Tariff
from app.repositories.billing_repository import BillingRepository


class InvoiceService:
    def __init__(self, repository: BillingRepository):
        self.repository = repository

    def calculate_invoice(self, service_id: int, year: int, month: int) -> Invoice | None:
        """Returns None when the service does not exist or has no data for that month"""
        data = self._get_month_data(service_id, year, month)
        if data is None:
            return None
        service, consumption, injection = data

        tariff = self._get_tariff(service)
        hours = self.repository.get_hourly_injection(service_id, year, month)

        concepts = [
            calculate_ea(consumption, tariff),
            calculate_ec(injection, tariff),
            calculate_ee1(consumption, injection, tariff),
            calculate_ee2(consumption, hours),
        ]
        return Invoice(service_id=service_id, year=year, month=month, concepts=concepts)

    def calculate_concept(
        self, service_id: int, year: int, month: int, concept: str
    ) -> Concept | None:
        """Same as calculate_invoice but only for one concept (ea, ec, ee1 or ee2)"""
        data = self._get_month_data(service_id, year, month)
        if data is None:
            return None
        service, consumption, injection = data

        # ee2 does not use the tariff, only the hourly XM prices
        if concept == "ee2":
            hours = self.repository.get_hourly_injection(service_id, year, month)
            return calculate_ee2(consumption, hours)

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
    ) -> tuple[Service, Decimal, Decimal] | None:
        service = self.repository.get_service(service_id)
        if service is None:
            return None

        totals = self.repository.get_monthly_totals(service_id, year, month)
        if totals is None:
            return None
        consumption, injection = totals
        return service, consumption, injection

    def _get_tariff(self, service: Service) -> Tariff:
        tariff = self.repository.get_tariff(service)
        if tariff is None:
            raise ValueError(f"No tariff found for service {service.id_service}")
        return tariff
