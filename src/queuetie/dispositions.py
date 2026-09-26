"""Provider-free planning-disposition values; TASKS metadata is the authority.

These primitives validate storage only. Decision events, reconciled transitions,
and scheduling eligibility are owned by later planning-lifecycle increments.
"""
from __future__ import annotations

from .errors import require

DISPOSITIONS = frozenset({'planned', 'unplanned', 'rejected'})
DEFAULT_DISPOSITION = 'planned'


def validate_disposition(value, *, name: str = 'disposition') -> str:
    """Accept an exact native string, without coercion or normalization."""
    require(isinstance(value, str) and value in DISPOSITIONS,
            f'{name}: must be planned, unplanned or rejected')
    return value
