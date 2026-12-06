"""Calculation of the four concepts of the invoice.

Every concept is a quantity in kWh multiplied by a rate in $/kWh:

- EA (active energy): total consumption at CU.
- EC (commercialization of surplus energy): total injection at C.
- EE1 (surplus energy type 1): injection up to the total consumption, paid
  back to the client at CU, so the rate is negative.
- EE2 (surplus energy type 2): injection above the total consumption. Each
  hour is paid back at the XM price of that hour, also negative.

The functions only do math. Getting the data from the database is the job of
the services and repositories.
"""

from decimal import Decimal

from app.domain.models import Concept, HourlyExcess, HourlyInjection, Tariff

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


def excess_by_hour(total_consumption: Decimal, hours: list[HourlyInjection]) -> list[HourlyExcess]:
    """Find the hours whose injection is above the total consumption of the month.

    The hours are walked in order accumulating the injection. Once the
    accumulated injection goes over the total consumption, the rest of the
    injection is excess. In the hour where it crosses, only the part above the
    consumption counts.

    Example: with a consumption of 100 and 15 kWh injected every hour, the
    accumulated injection is 105 in the 7th hour, so that hour has 5 kWh of
    excess and the next hours have 15 each.

    Args:
        total_consumption: Consumed energy of the month in kWh.
        hours: Injection and XM price of every hour. They do not need to be
            sorted.

    Returns:
        Only the hours with excess, sorted by time. Empty when the injection
        never goes over the consumption.
    """
    sorted_hours = sorted(hours, key=lambda hour: hour.timestamp)

    accumulated = ZERO
    result = []
    for hour in sorted_hours:
        accumulated_before = accumulated
        accumulated += hour.injection
        if accumulated <= total_consumption:
            continue

        # in the hour where it goes over the consumption only the extra part counts
        excess = accumulated - max(accumulated_before, total_consumption)
        result.append(HourlyExcess(timestamp=hour.timestamp, quantity=excess, price=hour.price))

    return result


def calculate_ee2(total_consumption: Decimal, hours: list[HourlyInjection]) -> Concept:
    """Calculate EE2, the surplus energy type 2.

    Args:
        total_consumption: Consumed energy of the month in kWh.
        hours: Injection and XM price of every hour of the month.

    Returns:
        The sum of the excess of every hour and the sum of their values. The
        rate is None because it changes every hour, and ``excess_hours`` has
        the detail.
    """
    excess_hours = excess_by_hour(total_consumption, hours)
    quantity = sum((hour.quantity for hour in excess_hours), ZERO)
    value = sum((hour.value for hour in excess_hours), ZERO)
    return Concept(
        name="EE2",
        quantity=quantity,
        rate=None,
        value=value,
        excess_hours=tuple(excess_hours),
    )
