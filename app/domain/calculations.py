from decimal import Decimal

from app.domain.models import Concept, HourlyInjection, Tariff

ZERO = Decimal("0")


# active energy
def calculate_ea(total_consumption: Decimal, tariff: Tariff) -> Concept:
    quantity = total_consumption
    rate = tariff.cu
    return Concept(name="EA", quantity=quantity, rate=rate, value=quantity * rate)


# commercialization of surplus energy
def calculate_ec(total_injection: Decimal, tariff: Tariff) -> Concept:
    quantity = total_injection
    rate = tariff.c
    return Concept(name="EC", quantity=quantity, rate=rate, value=quantity * rate)


# surplus energy type 1
def calculate_ee1(total_consumption: Decimal, total_injection: Decimal, tariff: Tariff) -> Concept:
    quantity = min(total_injection, total_consumption)
    rate = -tariff.cu
    return Concept(name="EE1", quantity=quantity, rate=rate, value=quantity * rate)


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
