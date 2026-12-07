"""Helpers to work with periods of time."""

from datetime import datetime


def month_range(year: int, month: int) -> tuple[datetime, datetime]:
    """Return the start of a month and the start of the next one.

    The range is meant to be used as ``start <= timestamp < end``, so it works
    for months of any length and for December.

    Args:
        year: Year of the month, for example 2023.
        month: Month number from 1 to 12.

    Returns:
        A tuple ``(start, end)``. For September 2023 it is
        ``(2023-09-01 00:00, 2023-10-01 00:00)``.
    """
    start = datetime(year, month, 1)
    end = datetime(year + 1, 1, 1) if month == 12 else datetime(year, month + 1, 1)
    return start, end
