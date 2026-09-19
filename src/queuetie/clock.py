"""One explicit UTC calendar clock; callers retain a day for their whole snapshot.

No environment override or user-supplied clock can change production eligibility.
Tests replace this small boundary rather than sleeping or changing the host clock.
"""
from datetime import date, datetime, timezone


def today_utc() -> date:
    return datetime.now(timezone.utc).date()
