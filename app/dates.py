import datetime as dt

# BSON has no "date only" type: dates are stored as midnight datetimes (UTC).


def to_datetime(day: dt.date) -> dt.datetime:
    return dt.datetime(day.year, day.month, day.day)


def month_range(month: str) -> tuple[dt.datetime, dt.datetime]:
    """'2026-12' -> [2026-12-01, 2027-01-01)"""
    year, mon = (int(x) for x in month.split("-"))
    start = dt.datetime(year, mon, 1)
    end = dt.datetime(year + 1, 1, 1) if mon == 12 else dt.datetime(year, mon + 1, 1)
    return start, end
