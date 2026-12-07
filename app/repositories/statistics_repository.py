"""Queries for the client statistics and the system load."""

from datetime import datetime
from typing import Any

import psycopg
from psycopg.rows import dict_row

from app.domain.models import ClientStatistics, HourlyLoad, HourOfDayLoad, MeasureStats


def _date_filter(start: datetime | None, end: datetime | None) -> tuple[list[str], list[datetime]]:
    """Build the optional filter by ``record_timestamp``.

    Only the conditions for the given dates are added, so PostgreSQL can use
    the indexes. ``start`` is included and ``end`` is excluded.

    Args:
        start: First hour to include, or None for no lower limit.
        end: First hour to exclude, or None for no upper limit.

    Returns:
        The SQL conditions and their parameters, in the same order.
    """
    conditions = []
    params = []
    if start is not None:
        conditions.append("r.record_timestamp >= %s")
        params.append(start)
    if end is not None:
        conditions.append("r.record_timestamp < %s")
        params.append(end)
    return conditions, params


def _measure_stats(row: dict[str, Any], prefix: str) -> MeasureStats:
    """Read the columns of one measure from the statistics query.

    Args:
        row: Row returned by the query of ``get_client_statistics``.
        prefix: "consumption" or "injection".

    Returns:
        The statistics of that measure.
    """
    return MeasureStats(
        total=row[f"{prefix}_total"],
        average=row[f"{prefix}_average"],
        max=row[f"{prefix}_max"],
        min=row[f"{prefix}_min"],
        peak_hour=row[f"{prefix}_peak_hour"],
    )


class StatisticsRepository:
    """Reads aggregated data of consumption and injection.

    Args:
        conn: Open connection. The repository does not commit or close it.
    """

    def __init__(self, conn: psycopg.Connection):
        self.conn = conn

    def get_client_statistics(
        self, service_id: int, start: datetime | None, end: datetime | None
    ) -> ClientStatistics | None:
        """Calculate the statistics of one service in a single query.

        Args:
            service_id: Id of the service.
            start: First hour to include, or None.
            end: First hour to exclude, or None.

        Returns:
            The statistics, or None if there are no records in that range.
        """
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

        return ClientStatistics(
            service_id=service_id,
            first_hour=row["first_hour"],
            last_hour=row["last_hour"],
            hours=row["hours"],
            consumption=_measure_stats(row, "consumption"),
            injection=_measure_stats(row, "injection"),
        )

    def get_system_load(self, start: datetime | None, end: datetime | None) -> list[HourlyLoad]:
        """Sum the consumption of all the services hour by hour.

        Args:
            start: First hour to include, or None.
            end: First hour to exclude, or None.

        Returns:
            One item per hour, sorted by time. Empty if there is no data.
        """
        conditions, params = _date_filter(start, end)
        where = "WHERE " + " AND ".join(conditions) if conditions else ""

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
            rows = cur.fetchall()

        return [HourlyLoad(**row) for row in rows]

    def get_system_load_by_hour(
        self, start: datetime | None, end: datetime | None
    ) -> list[HourOfDayLoad]:
        """Average the system load by hour of the day.

        First the consumption of all the services is added hour by hour, like
        in ``get_system_load``. Then those totals are averaged by hour of the
        day, so the hour 14 is the average of every day at 14:00.

        Args:
            start: First hour to include, or None.
            end: First hour to exclude, or None.

        Returns:
            One item per hour of the day with data, from 0 to 23. Empty if there
            is no data.
        """
        conditions, params = _date_filter(start, end)
        where = "WHERE " + " AND ".join(conditions) if conditions else ""

        # the services are added first, if not it would be the average of one service
        query = f"""
            WITH hourly AS (
                SELECT r.record_timestamp, sum(c.value) AS consumption
                FROM records r
                JOIN consumption c ON c.id_record = r.id_record
                {where}
                GROUP BY r.record_timestamp
            )
            SELECT extract(hour FROM record_timestamp)::int AS hour,
                   avg(consumption) AS average_consumption,
                   count(*) AS days
            FROM hourly
            GROUP BY 1
            ORDER BY 1
        """
        with self.conn.cursor(row_factory=dict_row) as cur:
            cur.execute(query, params)
            rows = cur.fetchall()

        return [HourOfDayLoad(**row) for row in rows]
