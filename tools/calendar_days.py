"""Is a stretch of the calendar over? Price files end on some day; a month or window still running must not be scored."""
from datetime import date, timedelta

from dateutil.easter import easter


def may_trade(day):
    """A weekday that is neither Good Friday nor Memorial Day, the two US holidays that can end a month."""
    memorial = day.month == 5 and day.weekday() == 0 and day.day > 24
    return day.weekday() < 5 and not memorial and day != easter(day.year) - timedelta(days=2)


def weekday_between(last, end):
    """True when a trading day may still come after `last`, up to and including `end`."""
    return any(may_trade(last + timedelta(days=n)) for n in range(1, (end - last).days + 1))


def weekdays_left_in_month(last):
    next_month = date(last.year + last.month // 12, last.month % 12 + 1, 1)
    return weekday_between(last, next_month - timedelta(days=1))
