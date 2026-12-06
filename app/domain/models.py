from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal


@dataclass(frozen=True)
class Service:
    id_service: int
    id_market: int
    cdi: int
    voltage_level: int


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
class HourlyExcess:
    timestamp: datetime
    quantity: Decimal  # kWh above the consumption in that hour
    price: Decimal

    @property
    def value(self) -> Decimal:
        return self.quantity * -self.price


@dataclass(frozen=True)
class Concept:
    name: str
    quantity: Decimal
    rate: Decimal | None  # None for EE2 because it changes every hour
    value: Decimal
    excess_hours: tuple[HourlyExcess, ...] = ()  # only used by EE2


@dataclass(frozen=True)
class Invoice:
    service_id: int
    year: int
    month: int
    concepts: list[Concept]

    @property
    def total(self) -> Decimal:
        return sum((concept.value for concept in self.concepts), Decimal("0"))


@dataclass(frozen=True)
class MeasureStats:
    total: Decimal
    average: Decimal
    max: Decimal
    min: Decimal
    peak_hour: datetime  # hour of the max value


@dataclass(frozen=True)
class ClientStatistics:
    service_id: int
    first_hour: datetime
    last_hour: datetime
    hours: int
    consumption: MeasureStats
    injection: MeasureStats

    @property
    def net_balance(self) -> Decimal:
        """Positive when the client consumed more than it injected"""
        return self.consumption.total - self.injection.total


@dataclass(frozen=True)
class HourlyLoad:
    timestamp: datetime
    consumption: Decimal  # all the services together
    services: int
