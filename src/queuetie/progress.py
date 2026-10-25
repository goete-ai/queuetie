"""Opt-in progress phases of long operations (46.04).

A caller that asks for progress receives one event when each top-level phase
starts and one when it ends, in order. A phase inside another phase belongs to
the outer one, so events never overlap. Without a receiver nothing is measured
or reported, and results are the same either way.

Phases, at the boundaries 46.03 profiled:
- `validation`: building and validating a tracker generation, its scope checks and journal;
- `report`: building a preview or a bulk proposal;
- `rendering`: rendering TODO and configured views;
- `publication`: recording scope history, encoding state and writing authoritative files;
- `views`: writing generated views (TODO and configured views).

Progress only observes. A receiver may run while the writer lock is held, so
it must return promptly and must not call queuetie; an exception it raises is
ignored rather than allowed to interrupt a publication.
"""
from __future__ import annotations

import contextvars
import functools
import json
import sys
import time
from contextlib import contextmanager

PHASES = ('validation', 'report', 'rendering', 'publication', 'views')


class _Receiver:
    def __init__(self, callback):
        self.callback = callback
        self.started = time.monotonic()
        self.sequence = 0
        self.active = None

    def emit(self, phase, status, since=None):
        self.sequence += 1
        now = time.monotonic()
        event = dict(event='progress', sequence=self.sequence, phase=phase, status=status,
                     elapsed_seconds=round(now - self.started, 3))
        if since is not None:
            event['duration_seconds'] = round(now - since, 3)
        try:
            self.callback(event)
        except Exception:
            pass  # observation never changes the operation's outcome


_RECEIVER = contextvars.ContextVar('queuetie_progress', default=None)


@contextmanager
def reporting(callback):
    """Report this context's phases to `callback(event)`; None reports nothing."""
    if callback is None:
        yield
        return
    token = _RECEIVER.set(_Receiver(callback))
    try:
        yield
    finally:
        _RECEIVER.reset(token)


@contextmanager
def phase(name):
    receiver = _RECEIVER.get()
    if receiver is None or receiver.active is not None:
        yield
        return
    receiver.active = name
    started = time.monotonic()
    receiver.emit(name, 'started')
    try:
        yield
    except BaseException as error:
        receiver.active = None
        receiver.emit(name, 'interrupted' if isinstance(error, KeyboardInterrupt) else 'failed', started)
        raise
    receiver.active = None
    receiver.emit(name, 'finished', started)


def phased(name):
    """Decorate a function whose whole call is one phase."""
    def decorate(function):
        @functools.wraps(function)
        def wrapper(*args, **kwargs):
            with phase(name):
                return function(*args, **kwargs)
        return wrapper
    return decorate


def stderr_lines(event):
    """The CLI receiver: one compact JSON object per line on stderr, flushed at once."""
    sys.stderr.write(json.dumps(event, sort_keys=True, separators=(',', ':')) + '\n')
    sys.stderr.flush()
