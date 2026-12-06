"""Queries needed to calculate an invoice."""

from decimal import Decimal

import psycopg
from psycopg.rows import dict_row

from app.domain.exceptions import MissingPriceError
from app.domain.models import HourlyExcess, Service, Tariff
from app.domain.periods import month_range


class BillingRepository:
    """Reads services, tariffs and hourly measures from the database.

    Args:
        conn: Open connection. The repository does not commit or close it.
    """

    def __init__(self, conn: psycopg.Connection):
        self.conn = conn

    def get_service(self, service_id: int) -> Service | None:
        """Find a service by its id.

        Args:
            service_id: Id of the service.

        Returns:
            The service, or None if it does not exist.
        """
        with self.conn.cursor(row_factory=dict_row) as cur:
            cur.execute(
                """
                SELECT id_service, id_market, cdi, voltage_level
                FROM services
                WHERE id_service = %s
                """,
                (service_id,),
            )
            row = cur.fetchone()

        if row is None:
            return None
        return Service(**row)

    def get_tariff(self, service: Service) -> Tariff | None:
        """Find the tariff of a service.

        The tariff is searched by market, voltage level and cdi. The cdi only
        matters for voltage level 1. For levels 2 and 3 the tariffs have cdi
        NULL, whatever cdi the service has.

        Args:
            service: Service whose tariff is needed.

        Returns:
            The tariff, or None if there is no tariff for that combination.
        """
        cdi = service.cdi if service.voltage_level == 1 else None

        # IS NOT DISTINCT FROM works like = but also matches NULL with NULL
        with self.conn.cursor(row_factory=dict_row) as cur:
            cur.execute(
                """
                SELECT cu, c
                FROM tariffs
                WHERE id_market = %s
                  AND voltage_level = %s
                  AND cdi IS NOT DISTINCT FROM %s
                """,
                (service.id_market, service.voltage_level, cdi),
            )
            row = cur.fetchone()

        if row is None:
            return None
        return Tariff(**row)

    def get_monthly_totals(
        self, service_id: int, year: int, month: int
    ) -> tuple[Decimal, Decimal] | None:
        """Get the total consumption and injection of a service in one month.

        Args:
            service_id: Id of the service.
            year: Year of the month.
            month: Month from 1 to 12.

        Returns:
            A tuple ``(consumption, injection)`` in kWh, or None if the service
            has no records in that month.
        """
        start, end = month_range(year, month)

        # dic_row to get rows as dictionary instead of tuple
        with self.conn.cursor(row_factory=dict_row) as cur:
            cur.execute(
                """
                SELECT count(*) AS hours,
                       coalesce(sum(c.value), 0) AS consumption,
                       coalesce(sum(i.value), 0) AS injection
                FROM records r
                JOIN consumption c ON c.id_record = r.id_record
                JOIN injection i ON i.id_record = r.id_record
                WHERE r.id_service = %s
                  AND r.record_timestamp >= %s
                  AND r.record_timestamp < %s
                """,
                (service_id, start, end),
            )
            row = cur.fetchone()

        # count is used instead of the sums because a real consumption can be 0
        if row["hours"] == 0:
            return None
        return row["consumption"], row["injection"]

    def get_excess_hours(
        self, service_id: int, year: int, month: int, total_consumption: Decimal
    ) -> list[HourlyExcess]:
        """Get the hours of a month whose injection goes over the total consumption.

        The injection is accumulated hour by hour with a window function. Once
        the accumulated injection is above the total consumption, the rest is
        excess. In the hour where it crosses, only the part above the
        consumption counts.

        Example: with a consumption of 100 and 15 kWh injected every hour, the
        accumulated injection is 105 in the 7th hour, so that hour has 5 kWh of
        excess and the next hours have 15 each.

        Args:
            service_id: Id of the service.
            year: Year of the month.
            month: Month from 1 to 12.
            total_consumption: Consumed energy of the month in kWh.

        Returns:
            Only the hours with excess, sorted by time, with the XM price of
            each one. Empty when the injection never goes over the consumption.

        Raises:
            MissingPriceError: If an hour with excess has no XM price.
        """
        start, end = month_range(year, month)

        # the window sum adds the injection of all the previous hours plus the current one
        # there are no ties in the order because (id_service, record_timestamp) is unique
        # it is filtered outside because WHERE runs before the window functions
        # LEFT JOIN so a missing price is detected instead of losing the hour
        with self.conn.cursor(row_factory=dict_row) as cur:
            cur.execute(
                """
                WITH hourly AS (
                    SELECT r.record_timestamp,
                           i.value AS injection,
                           sum(i.value) OVER (ORDER BY r.record_timestamp) AS accumulated
                    FROM records r
                    JOIN injection i ON i.id_record = r.id_record
                    WHERE r.id_service = %(service_id)s
                      AND r.record_timestamp >= %(start)s
                      AND r.record_timestamp < %(end)s
                )
                SELECT h.record_timestamp,
                       h.accumulated
                           - greatest(h.accumulated - h.injection, %(consumption)s) AS quantity,
                       x.value AS price
                FROM hourly h
                LEFT JOIN xm_data_hourly_per_agent x
                       ON x.record_timestamp = h.record_timestamp
                WHERE h.accumulated > %(consumption)s
                ORDER BY h.record_timestamp
                """,
                {
                    "service_id": service_id,
                    "start": start,
                    "end": end,
                    "consumption": total_consumption,
                },
            )
            rows = cur.fetchall()

        hours = []
        for row in rows:
            if row["price"] is None:
                raise MissingPriceError(f"Missing XM price for {row['record_timestamp']}")
            hours.append(
                HourlyExcess(
                    timestamp=row["record_timestamp"],
                    quantity=row["quantity"],
                    price=row["price"],
                )
            )
        return hours
