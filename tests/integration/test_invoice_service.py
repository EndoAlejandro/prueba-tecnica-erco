from decimal import Decimal

import pytest

from app.domain.exceptions import NoDataError, ServiceNotFoundError
from app.repositories.billing_repository import BillingRepository
from app.services.invoice_service import InvoiceService

# expected values for september 2023, rounded to 2 decimals
EXPECTED = {
    3222: {
        "EA": ("29768.37", "17389790.46"),
        "EC": ("344.86", "8131.85"),
        "EE1": ("344.86", "-201458.03"),
        "EE2": ("0.00", "0.00"),
    },
    2256: {
        "EA": ("381.77", "294241.59"),
        "EC": ("594.97", "14243.58"),
        "EE1": ("381.77", "-294241.59"),
        "EE2": ("213.20", "-225869.29"),
    },
    2478: {
        "EA": ("562.97", "400620.71"),
        "EC": ("727.88", "17425.45"),
        "EE1": ("562.97", "-400620.71"),
        "EE2": ("164.91", "-174350.73"),
    },
}


def rounded(value: Decimal) -> Decimal:
    return value.quantize(Decimal("0.01"))


@pytest.fixture
def service(conn):
    return InvoiceService(BillingRepository(conn))


@pytest.mark.parametrize("service_id", EXPECTED.keys())
def test_invoice_matches_expected_values(service, service_id):
    invoice = service.calculate_invoice(service_id, 2023, 9)

    assert [c.name for c in invoice.concepts] == ["EA", "EC", "EE1", "EE2"]
    for concept in invoice.concepts:
        quantity, value = EXPECTED[service_id][concept.name]
        assert rounded(concept.quantity) == Decimal(quantity)
        assert rounded(concept.value) == Decimal(value)


def test_invoice_total_is_the_sum_of_concepts(service):
    invoice = service.calculate_invoice(2478, 2023, 9)

    assert invoice.total == sum(c.value for c in invoice.concepts)


def test_tariff_ignores_cdi_for_voltage_level_2(conn):
    repository = BillingRepository(conn)
    service = repository.get_service(3222)

    assert service.voltage_level == 2
    assert service.cdi == 101  # there is no tariff with cdi 101
    assert repository.get_tariff(service) is not None


def test_unknown_service(service):
    with pytest.raises(ServiceNotFoundError):
        service.calculate_invoice(9999, 2023, 9)


def test_month_without_data(service):
    with pytest.raises(NoDataError):
        service.calculate_invoice(2478, 2024, 1)
