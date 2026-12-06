from datetime import datetime

import psycopg
from psycopg.rows import dict_row

from app.domain.models import ClientStatistics, HourlyLoad, MeasureStats


def _date_filter(
    start: datetime | None, end: datetime | None
) -> tuple[list[str], list[datetime]]:
    """Optional filter by record_timestamp, start included and end excluded"""
    conditions = []
    params = []
    if start is not None:
        conditions.append("r.record_timestamp >= %s")
        params.append(start)
    if end is not None:
        conditions.append("r.record_timestamp < %s")
        params.append(end)
    return conditions, params


class StatisticsRepository:
    def __init__(self, conn: psycopg.Connection):
        self.conn = conn

    def get_client_statistics(
        self, service_id: int, start: datetime | None, end: datetime | None
    ) -> ClientStatistics | None:
        conditions, params = _date_filter(start, end)
        where = " AND ".join(["r.id_service = %s", *conditions])

        # array_agg ordered by value and [1] gives the hour of the max value
        # (if two hours have the same value the first one wins)
        query = f"""
            SELECT count(*) AS hours,
                   min(r.record_timestamp) AS first_hour,
                   max(r.record_timestamp) AS last_hour,
                   sum(c.value) AS consumption_total,
                   avg(c.value) AS consumption_average,
                   max(c.value) AS consumption_max,
                   min(c.value) AS consumption_min,
                   (array_agg(r.record_timestamp ORDER BY c.value DESC, r.record_timestamp))[1]
                       AS consumption_peak_hour,
                   sum(i.value) AS injection_total,
                   avg(i.value) AS injection_average,
                   max(i.value) AS injection_max,
                   min(i.value) AS injection_min,
                   (array_agg(r.record_timestamp ORDER BY i.value DESC, r.record_timestamp))[1]
                       AS injection_peak_hour
            FROM records r
            JOIN consumption c ON c.id_record = r.id_record
            JOIN injection i ON i.id_record = r.id_record
            WHERE {where}
        """
        with self.conn.cursor(row_factory=dict_row) as cur:
            cur.execute(query, [service_id, *params])
            row = cur.fetchone()

        if row["hours"] == 0:
            return None

        def stats(prefix: str) -> MeasureStats:
            return MeasureStats(
                total=row[f"{prefix}_total"],
                average=row[f"{prefix}_average"],
                max=row[f"{prefix}_max"],
                min=row[f"{prefix}_min"],
                peak_hour=row[f"{prefix}_peak_hour"],
            )

        return ClientStatistics(
            service_id=service_id,
            first_hour=row["first_hour"],
            last_hour=row["last_hour"],
            hours=row["hours"],
            consumption=stats("consumption"),
            injection=stats("injection"),
        )

    def get_system_load(
        self, start: datetime | None, end: datetime | None
    ) -> list[HourlyLoad]:
        conditions, params = _date_filter(start, end)
        where = f"WHERE {' AND '.join(conditions)}" if conditions else ""

        query = f"""
            SELECT r.record_timestamp AS timestamp,
                   sum(c.value) AS consumption,
                   count(*) AS services
            FROM records r
            JOIN consumption c ON c.id_record = r.id_record
            {where}
            GROUP BY r.record_timestamp
            ORDER BY r.record_timestamp
        """
        with self.conn.cursor(row_factory=dict_row) as cur:
            cur.execute(query, params)
            return [HourlyLoad(**row) for row in cur.fetchall()]
