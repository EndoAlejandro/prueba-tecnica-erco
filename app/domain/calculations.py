"""Calculation of the four concepts of the invoice.

Every concept is a quantity in kWh multiplied by a rate in $/kWh:

- EA (active energy): total consumption at CU.
- EC (commercialization of surplus energy): total injection at C.
- EE1 (surplus energy type 1): injection up to the total consumption, paid
  back to the client at CU, so the rate is negative.
- EE2 (surplus energy type 2): injection above the total consumption. Each
  hour is paid back at the XM price of that hour, also negative.

The functions only do math. Getting the data from the database is the job of
the services and repositories. The excess of every hour for EE2 is found in
SQL by ``BillingRepository.get_excess_hours``, here it is only added up.
"""

from decimal import Decimal

from app.domain.models import Concept, HourlyExcess, Tariff

ZERO = Decimal("0")


def _concept(name: str, quantity: Decimal, rate: Decimal) -> Concept:
    """Build a concept whose value is ``quantity * rate``."""
    return Concept(name=name, quantity=quantity, rate=rate, value=quantity * rate)


def calculate_ea(total_consumption: Decimal, tariff: Tariff) -> Concept:
    """Calculate EA, the active energy.

    Args:
        total_consumption: Consumed energy of the month in kWh.
        tariff: Tariff of the service.

    Returns:
        Total consumption multiplied by CU.
    """
    return _concept("EA", total_consumption, tariff.cu)


def calculate_ec(total_injection: Decimal, tariff: Tariff) -> Concept:
    """Calculate EC, the commercialization of surplus energy.

    Args:
        total_injection: Injected energy of the month in kWh.
        tariff: Tariff of the service.

    Returns:
        Total injection multiplied by C.
    """
    return _concept("EC", total_injection, tariff.c)


def calculate_ee1(total_consumption: Decimal, total_injection: Decimal, tariff: Tariff) -> Concept:
    """Calculate EE1, the surplus energy type 1.

    The client gets back, at CU, the injected energy up to what it consumed.

    Args:
        total_consumption: Consumed energy of the month in kWh.
        total_injection: Injected energy of the month in kWh.
        tariff: Tariff of the service.

    Returns:
        The smallest of both totals multiplied by -CU.
    """
    quantity = min(total_injection, total_consumption)
    rate = -tariff.cu
    return _concept("EE1", quantity, rate)


def calculate_ee2(excess_hours: list[HourlyExcess]) -> Concept:
    """Calculate EE2, the surplus energy type 2.

    Args:
        excess_hours: Hours whose injection is above the total consumption of
            the month, with the excess and the XM price of each one.

    Returns:
        The sum of the excess of every hour and the sum of their values. The
        rate is None because it changes every hour, and ``excess_hours`` has
        the detail.
    """
    quantity = sum((hour.quantity for hour in excess_hours), ZERO)
    value = sum((hour.value for hour in excess_hours), ZERO)
    return Concept(
        name="EE2",
        quantity=quantity,
        rate=None,
        value=value,
        excess_hours=tuple(excess_hours),
    )
