"""Provider worker limits and host cancellation; no configuration or discovery.

The data-only limits share one implementation with core configuration. Importing
core configuration does not import this provider-facing module or cancellation.
"""
from threading import Event
from .execution_limits import WorkerLimits, resolve_worker_limits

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
