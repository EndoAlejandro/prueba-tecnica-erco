from datetime import datetime

from app.domain.periods import month_range


def test_month_range():
    assert month_range(2023, 9) == (datetime(2023, 9, 1), datetime(2023, 10, 1))


def test_month_range_december_goes_to_next_year():
    assert month_range(2023, 12) == (datetime(2023, 12, 1), datetime(2024, 1, 1))
