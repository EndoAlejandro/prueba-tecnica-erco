from datetime import datetime


def month_range(year: int, month: int) -> tuple[datetime, datetime]:
    """Start of the month and start of the next one, to filter with >= and <"""
    start = datetime(year, month, 1)
    end = datetime(year + 1, 1, 1) if month == 12 else datetime(year, month + 1, 1)
    return start, end
