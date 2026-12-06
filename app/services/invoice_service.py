from app.domain.calculations import (
    calculate_ea,
    calculate_ec,
    calculate_ee1,
    calculate_ee2,
)
from app.domain.models import Invoice
from app.repositories.billing_repository import BillingRepository


class InvoiceService:
    def __init__(self, repository: BillingRepository):
        self.repository = repository

    def calculate_invoice(self, service_id: int, year: int, month: int) -> Invoice | None:
        """Returns None when the service does not exist or has no data for that month"""
        service = self.repository.get_service(service_id)
        if service is None:
            return None

        totals = self.repository.get_monthly_totals(service_id, year, month)
        if totals is None:
            return None
        consumption, injection = totals

        tariff = self.repository.get_tariff(service)
        if tariff is None:
            raise ValueError(f"No tariff found for service {service_id}")

        hours = self.repository.get_hourly_injection(service_id, year, month)

        concepts = [
            calculate_ea(consumption, tariff),
            calculate_ec(injection, tariff),
            calculate_ee1(consumption, injection, tariff),
            calculate_ee2(consumption, hours),
        ]
        return Invoice(service_id=service_id, year=year, month=month, concepts=concepts)
