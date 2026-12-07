"""Data classes of the domain.

All of them are immutable (``frozen=True``). Energy quantities are in kWh,
rates and prices in $/kWh and money values in $. Every number is a
``Decimal`` to avoid float rounding errors.
"""

from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal


@dataclass(frozen=True)
class Service:
    """Energy service (meter) of a client, one row of the ``services`` table.

    Attributes:
        id_service: Id of the service.
        id_market: Market the service belongs to, used to find its tariff.
        cdi: Used to find the tariff only when ``voltage_level`` is 1.
        voltage_level: 1, 2 or 3.
    """

    id_service: int
    id_market: int
    cdi: int
    voltage_level: int


@dataclass(frozen=True)
class Tariff:
    """Tariff components used in the invoice.

    Attributes:
        cu: Unit cost, used for EA and, negative, for EE1.
        c: Commercialization component, used for EC.
    """

    cu: Decimal
    c: Decimal


@dataclass(frozen=True)
class HourlyExcess:
    """Part of the injection of one hour that counts for EE2.

    Attributes:
        timestamp: Start of the hour.
        quantity: kWh of that hour above the total consumption of the month.
        price: XM price of that hour in $/kWh.
    """

    timestamp: datetime
    quantity: Decimal
    price: Decimal

    @property
    def value(self) -> Decimal:
        """Value of the hour. Negative because it is paid back to the client."""
        return self.quantity * -self.price


@dataclass(frozen=True)
class Concept:
    """One concept of the invoice (EA, EC, EE1 or EE2).

    Attributes:
        name: "EA", "EC", "EE1" or "EE2".
        quantity: Energy in kWh.
        rate: Rate in $/kWh. None for EE2 because the price changes every hour.
        value: Money value of the concept. Negative values are a credit for the
            client.
        excess_hours: Hour by hour detail. Only filled for EE2.
    """

    name: str
    quantity: Decimal
    rate: Decimal | None
    value: Decimal
    excess_hours: tuple[HourlyExcess, ...] = ()


@dataclass(frozen=True)
class Invoice:
    """Invoice of one service for one month.

    Attributes:
        service_id: Id of the service.
        year: Year of the invoice.
        month: Month of the invoice, from 1 to 12.
        concepts: The four concepts in the order EA, EC, EE1, EE2.
    """

    service_id: int
    year: int
    month: int
    concepts: list[Concept]

    @property
    def total(self) -> Decimal:
        """Sum of the values of all the concepts, without rounding."""
        return sum((concept.value for concept in self.concepts), Decimal("0"))


@dataclass(frozen=True)
class MeasureStats:
    """Statistics of one hourly measure (consumption or injection) in a period.

    Attributes:
        total: Sum of all the hours in kWh.
        average: Average per hour in kWh.
        max: Highest hourly value in kWh.
        min: Lowest hourly value in kWh.
        peak_hour: Hour of the highest value. If several hours have the same
            value, the first one.
    """

    total: Decimal
    average: Decimal
    max: Decimal
    min: Decimal
    peak_hour: datetime


@dataclass(frozen=True)
class ClientStatistics:
    """Consumption and injection statistics of one service.

    Attributes:
        service_id: Id of the service.
        first_hour: First hour with data in the period.
        last_hour: Last hour with data in the period.
        hours: Number of hours with data.
        consumption: Statistics of the consumed energy.
        injection: Statistics of the injected energy.
    """

    service_id: int
    first_hour: datetime
    last_hour: datetime
    hours: int
    consumption: MeasureStats
    injection: MeasureStats

    @property
    def net_balance(self) -> Decimal:
        """Consumption minus injection. Negative when the client injected more."""
        return self.consumption.total - self.injection.total


@dataclass(frozen=True)
class HourlyLoad:
    """Load of the whole system in one hour.

    Attributes:
        timestamp: Start of the hour.
        consumption: Consumption of all the services together in kWh.
        services: Number of services with data in that hour.
    """

    timestamp: datetime
    consumption: Decimal
    services: int


@dataclass(frozen=True)
class HourOfDayLoad:
    """Average load of the whole system at one hour of the day.

    Attributes:
        hour: Hour of the day, from 0 to 23.
        average_consumption: Average of the system consumption at that hour,
            over all the days of the period, in kWh.
        days: Number of days used in the average.
    """

    hour: int
    average_consumption: Decimal
    days: int
