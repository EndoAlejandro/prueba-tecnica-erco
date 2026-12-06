from decimal import Decimal

from app.domain.models import Concept, HourlyInjection, Tariff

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


# surplus energy type 2
def calculate_ee2(total_consumption: Decimal, hours: list[HourlyInjection]) -> Concept:
    hours = sorted(hours, key=lambda h: h.timestamp)
    total_injection = sum((h.injection for h in hours), ZERO)

    if total_injection <= total_consumption:
        return Concept(name="EE2", quantity=ZERO, rate=None, value=ZERO)

    accumulated = ZERO
    quantity = ZERO
    value = ZERO
    for hour in hours:
        before = accumulated
        accumulated += hour.injection
        if accumulated <= total_consumption:
            continue

        # in the hour where it goes over the consumption only the extra part counts
        excess = accumulated - max(before, total_consumption)
        quantity += excess
        value += excess * -hour.price

    return Concept(name="EE2", quantity=quantity, rate=None, value=value)
