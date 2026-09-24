"""Captured host policy for provider workers; never read project files or plugins.

The user-supplied limits are ceilings. Project requests can only lower them.
Storage/JSON hard maxima remain independent upper bounds, even for the user.
Configuration-file discovery and precedence belong to the provider registry.
"""
from __future__ import annotations

from dataclasses import dataclass, fields
import math
from threading import Event

from .model_overrides import SPEC_MAX_UTF8_BYTES
from .provider_json import DESCRIPTION_MAX_DEPTH, RESULT_MAX_BYTES


@dataclass(frozen=True, slots=True)
class WorkerLimits:
    """Immutable effective limits, also used as an explicit user's ceiling set.

    Time covers process startup, import, parsing, reply transfer and normal exit.
    Cleanup has its own grace and reap budgets; it is never skipped by a shorter
    project timeout. Capture limits are per incidental binary stream. A zero
    capture budget permits silence, not unlimited discarded output.
    """

    timeout_seconds: float = 5.0
    spec_max_bytes: int = SPEC_MAX_UTF8_BYTES
    result_max_bytes: int = RESULT_MAX_BYTES
    capture_max_bytes: int = 65_536
    description_max_depth: int = DESCRIPTION_MAX_DEPTH
    terminate_grace_seconds: float = 0.2
    reap_timeout_seconds: float = 1.0

    def __post_init__(self) -> None:
        for name, low, high in (
            ('timeout_seconds', 0.001, 300.0),
            ('terminate_grace_seconds', 0.0, 5.0),
            ('reap_timeout_seconds', 0.001, 5.0),
        ):
            value = getattr(self, name)
            if type(value) not in (int, float) or not low <= value <= high or not math.isfinite(value):
                raise ValueError(f'{name} must be a finite number from {low} through {high}')
            object.__setattr__(self, name, float(value))
        for name, low, high in (
            ('spec_max_bytes', 1, SPEC_MAX_UTF8_BYTES),
            ('result_max_bytes', 1, RESULT_MAX_BYTES),
            ('capture_max_bytes', 0, RESULT_MAX_BYTES),
            ('description_max_depth', 1, DESCRIPTION_MAX_DEPTH),
        ):
            value = getattr(self, name)
            if type(value) is not int or not low <= value <= high:
                raise ValueError(f'{name} must be an integer from {low} through {high}')

    def to_dict(self) -> dict:
        return {f.name: getattr(self, f.name) for f in fields(self)}


def resolve_worker_limits(*, user: WorkerLimits | None = None,
                          project: dict | None = None) -> WorkerLimits:
    """Reject invalid or raised project limits, rather than silently clamp them.

    Omitted project fields inherit the user's value. Projects cannot configure
    shutdown grace/reaping: those remain trusted host policy even when execution
    or output budgets are reduced. No mutable caller object survives this call.
    """
    if user is None:
        user = WorkerLimits()
    if type(user) is not WorkerLimits:
        raise ValueError('user limits must be a WorkerLimits record')
    # Recheck even an illicitly mutated frozen record before trusting its values.
    user = WorkerLimits(**user.to_dict())
    if project is None:
        return user
    allowed = {'timeout_seconds', 'spec_max_bytes', 'result_max_bytes',
               'capture_max_bytes', 'description_max_depth'}
    if type(project) is not dict or any(type(k) is not str for k in project) or not set(project) <= allowed:
        raise ValueError('project limits must be an object of supported execution limits')
    requested = WorkerLimits(**(user.to_dict() | project))
    for name in project:
        if getattr(requested, name) > getattr(user, name):
            raise ValueError(f'project {name} exceeds the user ceiling')
    return requested


class CancellationToken:
    """One-way, thread-safe host cancellation. Never sent to a plugin process."""

    __slots__ = ('_event',)

    def __init__(self) -> None:
        self._event = Event()

    def cancel(self) -> None:
        self._event.set()

    @property
    def cancelled(self) -> bool:
        return self._event.is_set()


__all__ = ['WorkerLimits', 'resolve_worker_limits', 'CancellationToken']
