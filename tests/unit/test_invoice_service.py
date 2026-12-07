from datetime import datetime
from decimal import Decimal

import pytest

from app.domain.exceptions import NoDataError, ServiceNotFoundError, TariffNotFoundError
from app.domain.models import HourlyExcess, Service, Tariff
from app.services.invoice_service import InvoiceService


class FakeRepository:
    """Same methods as BillingRepository but with data in memory"""

    def __init__(self, service=None, totals=None, tariff=None, excess_hours=None):
        self.service = service
        self.totals = totals
        self.tariff = tariff
        self.excess_hours = excess_hours or []

    def get_service(self, service_id):
        return self.service

    def get_monthly_totals(self, service_id, year, month):
        return self.totals

    def get_tariff(self, service):
        return self.tariff

    def get_excess_hours(self, service_id, year, month, total_consumption):
        return self.excess_hours


SERVICE = Service(id_service=1, id_market=1, cdi=0, voltage_level=1)
TARIFF = Tariff(cu=Decimal("700"), c=Decimal("20"))


def test_invoice_with_fake_data():
    excess_hours = [
        HourlyExcess(datetime(2023, 9, 1, 6), Decimal("5"), Decimal("1")),
        HourlyExcess(datetime(2023, 9, 1, 7), Decimal("45"), Decimal("1")),
    ]
    repository = FakeRepository(SERVICE, (Decimal("100"), Decimal("150")), TARIFF, excess_hours)

    invoice = InvoiceService(repository).calculate_invoice(1, 2023, 9)

    values = {c.name: c.value for c in invoice.concepts}
    assert values == {
        "EA": Decimal("70000"),
        "EC": Decimal("3000"),
        "EE1": Decimal("-70000"),
        "EE2": Decimal("-50"),
    }


def test_service_not_found():
    service = InvoiceService(FakeRepository())

    with pytest.raises(ServiceNotFoundError, match="Service 1 not found"):
        service.calculate_invoice(1, 2023, 9)


def test_no_data_for_the_month():
    service = InvoiceService(FakeRepository(SERVICE))

    with pytest.raises(NoDataError, match="2023-09"):
        service.calculate_invoice(1, 2023, 9)


def test_tariff_not_found():
    service = InvoiceService(FakeRepository(SERVICE, (Decimal("100"), Decimal("150"))))

    with pytest.raises(TariffNotFoundError):
        service.calculate_invoice(1, 2023, 9)


def test_ee2_does_not_need_the_tariff():
    # the tariff is missing but ee2 only uses the XM prices
    service = InvoiceService(FakeRepository(SERVICE, (Decimal("100"), Decimal("150"))))

    concept = service.calculate_concept(1, 2023, 9, "ee2")

    assert concept.name == "EE2"
