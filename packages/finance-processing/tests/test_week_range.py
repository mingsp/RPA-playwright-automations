from datetime import date

from finance_automation.dates import last_complete_week, parse_week_start


def test_last_complete_week_returns_previous_monday_to_sunday_for_a_monday():
    start, end = last_complete_week(date(2026, 5, 25))

    assert start == date(2026, 5, 18)
    assert end == date(2026, 5, 24)


def test_last_complete_week_returns_same_previous_week_for_midweek():
    start, end = last_complete_week(date(2026, 5, 27))

    assert start == date(2026, 5, 18)
    assert end == date(2026, 5, 24)


def test_parse_week_start_requires_monday():
    assert parse_week_start("2026-05-18") == date(2026, 5, 18)

    try:
        parse_week_start("2026-05-19")
    except ValueError as exc:
        assert "must be a Monday" in str(exc)
    else:
        raise AssertionError("Expected non-Monday week start to fail")
