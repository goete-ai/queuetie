"""Explicit rejection-reason drafts over a captured, read-only project snapshot.

A reason editor may run for an arbitrary time. Unlike a reason file (captured
once immediately before proposal), this draft deliberately binds the complete
managed generation. Any concurrent tracker change requires review and retry;
no changed generation or interrupted operation is implicitly accepted.
"""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import re

from .authoring import _editor_argv, _edit_snapshot
from .catalogue import ID
from .errors import require
from .text_input import CAPTURE_REASON_MAX_BYTES


def _generation(tracker):
    require(tracker._files is not None, 'reason editor requires a published snapshot')
    return (tuple(sorted((str(path.relative_to(tracker.root)), raw)
                         for path, raw in tracker._files.items())), tracker.head, tracker.today)


@dataclass(frozen=True)
class ReasonEditorRevision:
    root: Path
    operation: str
    ident: str | tuple[str, ...] | None
    generation: tuple

    def validate(self, tracker, *, operation, ident, sequence=False):
        require(not sequence and (tracker.root, operation, ident) ==
                (self.root, self.operation, self.ident),
                'reason draft belongs to a different operation or target', code='invalid_arguments')
        require(_generation(tracker) == self.generation,
                'project changed during reason editor session; review the retained draft and retry',
                code='conflict', details={'reason': 'stale_reason_draft', 'publication': 'not-started'})


def prepare_reason_editor(root, operation, ident, *, group=None, parent=None,
                          include_optional=False, json_mode=False):
    """Capture before launching an explicitly requested editor, with no writer lock.

    The empty draft does not recycle historical rejection or completion prose.
    The ordinary add/transition operation remains the only publisher. Invalid,
    oversized, cancelled, stale or failed drafts retain the private original.
    """
    require(operation in ('add', 'disposition'), 'reason editor requires add or disposition',
            code='invalid_arguments')
    argv = _editor_argv()
    from .operations import _load
    tracker, _ = _load(root, read_only=True)
    if operation == 'disposition':
        from .disposition_operations import _ids
        targets = _ids(tracker, ident, 'reason editor targets')
        require(bool(targets), 'reason editor requires a target', code='invalid_arguments')
        require(all(not tracker.tasks[i].gate for i in targets),
                'gates cannot be rejected', code='conflict')
    else:
        from .hierarchy import resolve_parent
        from .allocation import allocate_id
        resolved_parent = resolve_parent(tracker, parent)
        require(ident is None or isinstance(ident, str) and re.fullmatch(ID, ident),
                'invalid numbered task ID', code='invalid_arguments')
        require(ident is None or not ident.startswith('G'), 'gates cannot be rejected', code='conflict')
        require(ident not in tracker.tasks and ident not in tracker.state.get('removed', {}),
                'rejected capture requires a fresh task identity', code='conflict')
        require(ident is None or group is None, 'explicit ID cannot be combined with group', code='invalid_arguments')
        require(group is None or parent is None, 'choose group or parent, not both', code='invalid_arguments')
        if ident is None:
            allocate_id(tracker, group=group, parent=resolved_parent)  # validate; never reserve
    revision = ReasonEditorRevision(tracker.root, operation, ident, _generation(tracker))
    return _edit_snapshot(argv, revision, '', operation='reason', json_mode=json_mode,
                          max_utf8_bytes=CAPTURE_REASON_MAX_BYTES)
