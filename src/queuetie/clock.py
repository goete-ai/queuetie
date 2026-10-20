"""Explicit UTC calendar and lease clocks, captured once per snapshot.

No environment override or user-supplied clock can change production eligibility.
Tests replace this small boundary rather than sleeping or changing the host clock.
"""
from datetime import date, datetime, timezone


def today_utc() -> date:
    return datetime.now(timezone.utc).date()


def now_utc() -> datetime:
    """Injectable second-resolution lease clock; no environment override."""
    return datetime.now(timezone.utc).replace(microsecond=0)
