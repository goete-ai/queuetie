"""Numbered identity allocation over a writer-locked authoritative snapshot."""
from __future__ import annotations
import re
from .catalogue import ID, structure_text
from .errors import require


def _decimal(value: str) -> str:
    return value.lstrip('0') or '0'


def _increment(value: str) -> str:
    # Avoid machine-width limits and Python's decimal-to-int conversion limit.
    digits = list(value)
    for offset in range(len(digits) - 1, -1, -1):
        if digits[offset] != '9':
            digits[offset] = chr(ord(digits[offset]) + 1)
            return ''.join(digits)
        digits[offset] = '0'
    return '1' + ''.join(digits)


def reserved_ids(tracker):
    """Capture native live/retired/anchor reservations once for one generation."""
    reserved = set(tracker.tasks) | set(tracker.state.get('removed', {}))
    anchors = re.findall(r'<a id="todo-((?:g)?[0-9]{2}-[0-9]+(?:-[0-9]+)*)"></a>',
                         structure_text(tracker.catalogue_text))
    reserved.update(a.replace('-', '.').replace('g', 'G', 1) for a in anchors)
    return reserved


class AllocationPool:
    """Invocation-local native numeric reservations; never a durable ID lease."""
    def __init__(self, reserved):
        self.largest = {}
        for ident in reserved:
            self.reserve(ident)

    def reserve(self, ident):
        parts = ident.split('.')
        for offset in range(1, len(parts)):
            prefix, number = '.'.join(parts[:offset]), _decimal(parts[offset])
            old = self.largest.get(prefix, '0')
            self.largest[prefix] = max((old, number), key=lambda n: (len(n), n))

    def allocate(self, prefix):
        ident = prefix + '.' + _increment(self.largest.get(prefix, '0')).zfill(2)
        self.reserve(ident)
        return ident


def allocate_id(tracker, *, group=None, parent=None) -> str:
    """Allocate above the largest reserved child, never fill numeric holes.

    Caller holds the insertion lock. IDs remain strings and are not renumbered.
    Gate IDs have their own explicit namespace, never allocated automatically.
    A descendant also reserves its ancestors' number even if those aren't tasks.
    """
    require(group is None or isinstance(group, str) and re.fullmatch(r'[0-9]{2}', group),
            'group must be an ASCII two-digit ID')
    require(group is None or parent is None, 'choose group or parent, not both')
    if parent is not None:
        require(isinstance(parent, str) and re.fullmatch(ID, parent), 'parent must be a numbered task ID')
        require(parent in tracker.tasks, f'unknown or removed parent {parent}', code='unknown_identity')
        require(not tracker.tasks[parent].gate, 'a gate cannot be a parent for automatic child IDs')
        prefix = parent
    else:
        prefix = tracker.config.defaults['group'] if group is None else group
    return AllocationPool(reserved_ids(tracker)).allocate(prefix)
