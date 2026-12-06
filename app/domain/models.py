from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal


@dataclass(frozen=True)
class Tariff:
    cu: Decimal
    c: Decimal


@dataclass(frozen=True)
class HourlyInjection:
    timestamp: datetime
    injection: Decimal
    price: Decimal  # XM price for that hour


@dataclass(frozen=True)
class Concept:
    name: str
    quantity: Decimal  # kWh
    rate: Decimal | None  # $/kWh, None for EE2 because it changes every hour
    value: Decimal
