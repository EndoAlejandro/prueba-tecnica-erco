from datetime import datetime, timedelta
from decimal import Decimal

import pytest

from app.domain.exceptions import MissingPriceError
from app.repositories.billing_repository import BillingRepository

# fake service in a month without real data, everything is rolled back at the end
SERVICE_ID = 9001
START = datetime(2030, 1, 1)


@pytest.fixture
def add_hours(conn):
    def add(injections, prices):
        with conn.cursor() as cur:
            cur.execute(
                "INSERT INTO services (id_service, id_market, cdi, voltage_level) "
                "VALUES (%s, 1, 0, 1)",
                (SERVICE_ID,),
            )
            for i, (injection, price) in enumerate(zip(injections, prices, strict=True)):
                timestamp = START + timedelta(hours=i)
                record_id = 900000 + i
                cur.execute(
                    "INSERT INTO records (id_record, id_service, record_timestamp) "
                    "VALUES (%s, %s, %s)",
                    (record_id, SERVICE_ID, timestamp),
                )
                cur.execute(
                    "INSERT INTO injection (id_record, value) VALUES (%s, %s)",
                    (record_id, injection),
                )
                if price is not None:
                    cur.execute(
                        "INSERT INTO xm_data_hourly_per_agent (record_timestamp, value) "
                        "VALUES (%s, %s)",
                        (timestamp, price),
                    )
        return BillingRepository(conn)

    yield add
    conn.rollback()


def test_example_from_requirements(add_hours):
    # consumption 100, 15 kWh every hour for 10 hours
    repository = add_hours([15] * 10, range(1, 11))

    excess = repository.get_excess_hours(SERVICE_ID, 2030, 1, Decimal("100"))

    # only hours 7 to 10 have excess, the 7th only the part above 100
    assert [h.timestamp.hour for h in excess] == [6, 7, 8, 9]
    assert [h.quantity for h in excess] == [5, 15, 15, 15]
    assert [h.price for h in excess] == [7, 8, 9, 10]


def test_consumption_reached_at_the_end_of_an_hour(add_hours):
    # after hour 4 the accumulated is exactly 100, so hour 5 counts complete
    repository = add_hours([25, 25, 25, 25, 30], [1, 1, 1, 1, 3])

    excess = repository.get_excess_hours(SERVICE_ID, 2030, 1, Decimal("100"))

    assert [h.quantity for h in excess] == [30]


@pytest.mark.parametrize("injection_per_hour", [5, 10])
def test_no_excess(add_hours, injection_per_hour):
    repository = add_hours([injection_per_hour] * 10, [1] * 10)

    assert repository.get_excess_hours(SERVICE_ID, 2030, 1, Decimal("100")) == []


def test_missing_price_in_an_hour_with_excess(add_hours):
    repository = add_hours([60, 60], [1, None])

    with pytest.raises(MissingPriceError, match="2030-01-01 01:00"):
        repository.get_excess_hours(SERVICE_ID, 2030, 1, Decimal("100"))


def test_missing_price_without_excess_is_not_needed(add_hours):
    # the first hour has no price but it does not go over the consumption
    repository = add_hours([60, 60], [None, 2])

    excess = repository.get_excess_hours(SERVICE_ID, 2030, 1, Decimal("100"))

    assert [h.quantity for h in excess] == [20]


def test_first_excess_hour_of_real_data(conn):
    # service 2478 goes over its consumption on 2023-09-22 at 11:00
    repository = BillingRepository(conn)
    consumption, _ = repository.get_monthly_totals(2478, 2023, 9)

    excess = repository.get_excess_hours(2478, 2023, 9, consumption)

    assert excess[0].timestamp == datetime(2023, 9, 22, 11)
    assert excess[0].quantity.quantize(Decimal("0.01")) == Decimal("1.48")
    assert sum(h.quantity for h in excess).quantize(Decimal("0.01")) == Decimal("164.91")
