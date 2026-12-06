from decimal import Decimal

from app.domain.models import Concept, HourlyExcess, HourlyInjection, Tariff

ZERO = Decimal("0")


def _concept(name: str, quantity: Decimal, rate: Decimal) -> Concept:
    return Concept(name=name, quantity=quantity, rate=rate, value=quantity * rate)


# active energy
def calculate_ea(total_consumption: Decimal, tariff: Tariff) -> Concept:
    return _concept("EA", total_consumption, tariff.cu)


# commercialization of surplus energy
def calculate_ec(total_injection: Decimal, tariff: Tariff) -> Concept:
    return _concept("EC", total_injection, tariff.c)


# surplus energy type 1
def calculate_ee1(total_consumption: Decimal, total_injection: Decimal, tariff: Tariff) -> Concept:
    return _concept("EE1", min(total_injection, total_consumption), -tariff.cu)


def excess_by_hour(
    total_consumption: Decimal, hours: list[HourlyInjection]
) -> list[HourlyExcess]:
    """Hours where the accumulated injection is above the total consumption"""
    hours = sorted(hours, key=lambda h: h.timestamp)

    accumulated = ZERO
    result = []
    for hour in hours:
        before = accumulated
        accumulated += hour.injection
        if accumulated <= total_consumption:
            continue

        # in the hour where it goes over the consumption only the extra part counts
        excess = accumulated - max(before, total_consumption)
        result.append(HourlyExcess(timestamp=hour.timestamp, quantity=excess, price=hour.price))

    return result


# surplus energy type 2
def calculate_ee2(total_consumption: Decimal, hours: list[HourlyInjection]) -> Concept:
    excess_hours = excess_by_hour(total_consumption, hours)
    return Concept(
        name="EE2",
        quantity=sum((h.quantity for h in excess_hours), ZERO),
        rate=None,
        value=sum((h.value for h in excess_hours), ZERO),
        excess_hours=tuple(excess_hours),
    )
