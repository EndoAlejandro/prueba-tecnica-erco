from decimal import Decimal

import psycopg
from psycopg.rows import dict_row

from app.domain.exceptions import MissingPriceError
from app.domain.models import HourlyInjection, Service, Tariff
from app.domain.periods import month_range


class BillingRepository:
    def __init__(self, conn: psycopg.Connection):
        self.conn = conn

    def get_service(self, service_id: int) -> Service | None:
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
        return Service(**row) if row else None

    def get_tariff(self, service: Service) -> Tariff | None:
        # cdi only matters for voltage level 1, for 2 and 3 the tariff has cdi NULL
        cdi = service.cdi if service.voltage_level == 1 else None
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
        return Tariff(**row) if row else None

    def get_monthly_totals(
        self, service_id: int, year: int, month: int
    ) -> tuple[Decimal, Decimal] | None:
        """Total consumption and injection of the month, None if there is no data"""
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

        if row["hours"] == 0:
            return None
        return row["consumption"], row["injection"]

    def get_hourly_injection(
        self, service_id: int, year: int, month: int
    ) -> list[HourlyInjection]:
        start, end = month_range(year, month)

        with self.conn.cursor(row_factory=dict_row) as cur:
            cur.execute(
                """
                SELECT r.record_timestamp, i.value AS injection, x.value AS price
                FROM records r
                JOIN injection i ON i.id_record = r.id_record
                LEFT JOIN xm_data_hourly_per_agent x
                       ON x.record_timestamp = r.record_timestamp
                WHERE r.id_service = %s
                  AND r.record_timestamp >= %s
                  AND r.record_timestamp < %s
                ORDER BY r.record_timestamp
                """,
                (service_id, start, end),
            )
            rows = cur.fetchall()

        hours = []
        for row in rows:
            if row["price"] is None:
                raise MissingPriceError(f"Missing XM price for {row['record_timestamp']}")
            hours.append(
                HourlyInjection(
                    timestamp=row["record_timestamp"],
                    injection=row["injection"],
                    price=row["price"],
                )
            )
        return hours
