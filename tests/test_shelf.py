from datetime import date, timedelta

import pytest

from parasta_ennen.shelf import group_entries

TODAY = date(2026, 12, 14)


@pytest.mark.parametrize(
    ("days_left", "status", "discount_days", "expected"),
    [
        (-1, "active", 14, "expired"),
        (-1, "discounted", 14, "expired"),
        (0, "active", 14, "due"),
        (14, "active", 14, "due"),
        (15, "active", 14, "later"),
        (7, "active", 7, "due"),
        (8, "active", 7, "soon"),
        (14, "active", 7, "soon"),
        (20, "active", 20, "due"),
        (10, "discounted", 14, "discounted"),
        (20, "discounted", 14, "discounted"),
    ],
)
def test_grouping(days_left, status, discount_days, expected):
    best_before = (TODAY + timedelta(days=days_left)).isoformat()
    entry = {"best_before": best_before, "status": status}

    groups = group_entries([entry], TODAY, discount_days)

    assert [name for name, items in groups.items() if items] == [expected]
