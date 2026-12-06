from datetime import datetime
from decimal import Decimal

import pytest

from app.domain.calculations import (
    calculate_ea,
    calculate_ec,
    calculate_ee1,
    calculate_ee2,
)
from app.domain.models import HourlyExcess, Tariff


@pytest.fixture
def tariff():
    return Tariff(cu=Decimal("700"), c=Decimal("20"))


def test_ea_uses_consumption_and_cu(tariff):
    concept = calculate_ea(Decimal("100"), tariff)

    assert concept.name == "EA"
    assert concept.quantity == Decimal("100")
    assert concept.rate == Decimal("700")
    assert concept.value == Decimal("70000")


def test_ec_uses_injection_and_c(tariff):
    concept = calculate_ec(Decimal("150"), tariff)

    assert concept.quantity == Decimal("150")
    assert concept.rate == Decimal("20")
    assert concept.value == Decimal("3000")


@pytest.mark.parametrize(
    "consumption, injection, expected_quantity",
    [
        ("100", "80", "80"),  # injection lower than consumption
        ("100", "100", "100"),  # same amount
        ("100", "150", "100"),  # injection higher, only up to consumption
    ],
)
def test_ee1_quantity(tariff, consumption, injection, expected_quantity):
    concept = calculate_ee1(Decimal(consumption), Decimal(injection), tariff)

    assert concept.quantity == Decimal(expected_quantity)
    assert concept.rate == Decimal("-700")
    assert concept.value == Decimal(expected_quantity) * Decimal("-700")


def test_ee2_adds_the_excess_hours():
    # the hours with excess of the example in the requirements, prices 7 to 10
    excess_hours = [
        HourlyExcess(datetime(2023, 9, 1, 6), Decimal("5"), Decimal("7")),
        HourlyExcess(datetime(2023, 9, 1, 7), Decimal("15"), Decimal("8")),
        HourlyExcess(datetime(2023, 9, 1, 8), Decimal("15"), Decimal("9")),
        HourlyExcess(datetime(2023, 9, 1, 9), Decimal("15"), Decimal("10")),
    ]

    concept = calculate_ee2(excess_hours)

    assert concept.name == "EE2"
    assert concept.quantity == Decimal("50")
    assert concept.rate is None
    assert concept.value == -(5 * 7 + 15 * 8 + 15 * 9 + 15 * 10)
    assert concept.excess_hours == tuple(excess_hours)


def test_ee2_is_zero_without_excess_hours():
    concept = calculate_ee2([])

    assert concept.quantity == 0
    assert concept.value == 0
    assert concept.excess_hours == ()
