from datetime import datetime, timedelta
from decimal import Decimal

import pytest

from app.domain.calculations import (
    calculate_ea,
    calculate_ec,
    calculate_ee1,
    calculate_ee2,
    excess_by_hour,
)
from app.domain.models import HourlyInjection, Tariff


@pytest.fixture
def tariff():
    return Tariff(cu=Decimal("700"), c=Decimal("20"))


def make_hours(injections, prices=None):
    start = datetime(2023, 9, 1)
    prices = prices or [Decimal("1")] * len(injections)
    return [
        HourlyInjection(start + timedelta(hours=i), Decimal(str(inj)), Decimal(str(price)))
        for i, (inj, price) in enumerate(zip(injections, prices, strict=True))
    ]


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


def test_ee2_example_from_requirements():
    # consumption 100, injection 15 every hour for 10 hours = 150
    # hour 7 has 5 kWh of excess and hours 8 to 10 have 15 each
    prices = list(range(1, 11))
    hours = make_hours([15] * 10, prices)

    concept = calculate_ee2(Decimal("100"), hours)

    assert concept.quantity == Decimal("50")
    assert concept.rate is None
    assert concept.value == -(5 * 7 + 15 * 8 + 15 * 9 + 15 * 10)


@pytest.mark.parametrize("injection_per_hour", [5, 10])
def test_ee2_is_zero_without_excess(injection_per_hour):
    hours = make_hours([injection_per_hour] * 10)

    concept = calculate_ee2(Decimal("100"), hours)

    assert concept.quantity == 0
    assert concept.value == 0


def test_ee2_when_consumption_is_reached_at_the_end_of_an_hour():
    # after hour 4 the accumulated is exactly 100, so hour 5 counts complete
    hours = make_hours([25, 25, 25, 25, 30], [1, 1, 1, 1, 3])

    concept = calculate_ee2(Decimal("100"), hours)

    assert concept.quantity == Decimal("30")
    assert concept.value == Decimal("-90")


def test_ee2_does_not_depend_on_input_order():
    hours = make_hours([15] * 10, list(range(1, 11)))

    ordered = calculate_ee2(Decimal("100"), hours)
    reversed_order = calculate_ee2(Decimal("100"), list(reversed(hours)))

    assert ordered == reversed_order


def test_excess_by_hour_example_from_requirements():
    hours = make_hours([15] * 10)

    excess = excess_by_hour(Decimal("100"), hours)

    # only hours 7 to 10 have excess
    assert [h.timestamp.hour for h in excess] == [6, 7, 8, 9]
    assert [h.quantity for h in excess] == [5, 15, 15, 15]


def test_ee2_quantity_is_the_sum_of_the_excess_hours():
    hours = make_hours([15] * 10, list(range(1, 11)))

    concept = calculate_ee2(Decimal("100"), hours)

    assert concept.quantity == sum(h.quantity for h in concept.excess_hours)
    assert concept.value == sum(h.value for h in concept.excess_hours)
