"""Explicit editor sessions with private drafts and optimistic target validation.

Only the user's chosen editor is executed, never catalogue contents. The editor
runs outside project locks. Application operations remain the sole publishers.
"""
from __future__ import annotations
from copy import deepcopy
from dataclasses import dataclass
import os
from pathlib import Path
import re
import shlex
import shutil
import stat
import subprocess
import sys
import tempfile
from typing import Protocol
from .catalogue import ID
from .errors import TaskError, require
from .tracker import Tracker


def _signature(tracker, ident, sequence):
    from .references import bindings
    if sequence:
        item = tracker.sequences.get(ident)
        return None if item is None else (item.title, item.description, item.items,
            tracker.state.get('sequence_epochs', {}).get('sequences', {}).get(ident, 0),
            _signature(tracker, item.items[-1], False) if item.items and tracker.tasks[item.items[-1]].gate else None)
    if ident in tracker.aliases:
        resolved = tracker.resolve_id(ident)
        return (resolved, _signature(tracker, resolved, False))
    item = tracker.tasks.get(ident)
    from .disposition_state import latest_decisions
    decision = latest_decisions(tracker.state).get(ident)
    return deepcopy({
        'body': None if item is None else item.body,
        'edges': tracker.edges.get(ident),
        'references': bindings(tracker).get(ident),
        'members': None if item is None else tracker.units[item.key],
        'sequence': tracker.sequence_membership.get(ident),
        # A managed transfer away and back is a new reviewed generation, even
        # when it restores the original description, membership and edges.
        'sequence_epoch': tracker.state.get('sequence_epochs', {}).get('tasks', {}).get(ident, 0),
        'archive': tracker.state.get('removed', {}).get(ident),
        'completions': tracker.state.get('completions', {}).get(ident, []),
        'lifecycle': [e for e in tracker.state.get('lifecycle', []) if ident in e['tasks']],
        # A new delivery commitment must not reuse a draft from an earlier
        # commitment even when a round trip restores identical source text.
        # Mixed no-op participants keep their actual applicable decision ID.
        'planning_decision': decision['operation_id'] if decision else None,
        'acceptance': _acceptance_signature(tracker, ident),
    })


def _acceptance_signature(tracker, ident):
    if ident not in tracker.acceptance_gates:
        return None
    from .acceptance import proposal
    from .validation import validate_journal
    return proposal(tracker, validate_journal(tracker, tracker.file_bytes('done')), ident)


@dataclass(frozen=True)
class EditorRevision:
    root: Path
    operation: str
    ident: str | None
    sequence: bool
    config: bytes | None
    policy: bytes | None
    signature: object
    parent_reference: tuple[str, str] | None = None

    def validate(self, tracker, *, operation, ident, sequence=False):
        require((tracker.root, operation, ident, sequence) ==
                (self.root, self.operation, self.ident, self.sequence),
                'editor revision belongs to a different operation or target')
        require(tracker.config.raw == self.config and tracker.policy_bytes == self.policy,
                'project configuration or policy changed during editor session; review before retrying', code='conflict')
        require(_signature(tracker, ident, sequence) == self.signature,
                f'{ident or "new item"}: target changed during editor session; review the saved draft and retry', code='conflict')
        if self.parent_reference is not None:
            requested, expected = self.parent_reference
            actual = tracker.aliases.get(requested, requested)
            if actual not in tracker.tasks:
                actual = None
            require(actual == expected,
                    f'{requested}: selected parent changed during editor session; review the saved draft and retry',
                    code='conflict', details={'relationship': 'parent', 'reference': requested,
                                              'expected_parent': expected, 'actual_parent': actual})


class DraftRevision(Protocol):
    """The captured target or managed generation accepted by a draft's publisher."""
    def validate(self, tracker, *, operation, ident, sequence=False) -> None: ...


@dataclass
class EditorDraft:
    path: Path
    revision: DraftRevision
    text: str = ''
    editor_output: Path | None = None

    def replay_diagnostics(self):
        if self.editor_output is not None:
            # Stream only after publication; a failure must retain one JSON
            # error on redirected stderr, not an unparseable diagnostic prefix.
            with self.editor_output.open(encoding='utf-8', errors='replace') as stream:
                shutil.copyfileobj(stream, sys.stderr)

    def discard(self):
        shutil.rmtree(self.path.parent)

    def retained_error(self, error):
        return TaskError(f'{error}; draft retained at {self.path}',
                         code=getattr(error, 'code', 'io_error' if isinstance(error, OSError) else 'invalid_data'),
                         details={**getattr(error, 'details', {}), 'draft_path': str(self.path),
                                  **({'editor_output_path': str(self.editor_output)} if self.editor_output else {})})


def _read_draft(path: Path, *, max_utf8_bytes=None, kind='editor description') -> str:
    # Editors often save by rename. Accept a new regular inode, but not a symlink
    # or a FIFO that would make reading hang or silently read a managed output.
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    try:
        require(stat.S_ISREG(os.fstat(fd).st_mode), 'editor draft must be a regular file')
        with os.fdopen(fd, 'rb', closefd=False) as stream:
            if max_utf8_bytes is None:
                raw = stream.read()
            else:
                from .text_input import _bounded_read
                raw = _bounded_read(stream, max_utf8_bytes, kind)
            return raw.decode('utf-8')
    finally:
        os.close(fd)


def _editor_argv():
    """Resolve only the explicitly configured editor, without a shell."""
    command = os.environ.get('VISUAL', '').strip() or os.environ.get('EDITOR', '').strip()
    require(bool(command), 'set VISUAL or EDITOR before using --editor or --reason-editor; no editor is launched by default')
    try:
        argv = shlex.split(command)
    except ValueError as error:
        raise TaskError(f'invalid editor command: {error}') from error
    require(bool(argv) and bool(argv[0]) and all('\0' not in a for a in argv), 'invalid editor command')
    return argv


def prepare_editor(root, operation, ident=None, *, sequence=False, group=None,
                   parent=None, include_optional=False, json_mode=False, max_utf8_bytes=None) -> EditorDraft:
    """Capture one target, edit without locks, return text plus its revision token.

    On failure, an existing draft stays in its private directory; the error names
    its path. On success the caller removes it only after ordinary publication.
    """
    require(operation in ('add', 'edit', 'done', 'note'), 'editor supports add, edit, done, and note only')
    require(not sequence or operation != 'note', 'sequence notes are not editor operations; address the gate task')
    require(max_utf8_bytes is None or type(max_utf8_bytes) is int and max_utf8_bytes > 0,
            'editor input byte limit must be a positive integer', code='invalid_arguments')
    argv = _editor_argv()
    tracker = Tracker(root, include_optional=include_optional)  # shared lock ends before launching
    requested_ident = ident
    if not sequence and operation != 'add':
        ident = tracker.resolve_id(ident)
    from .hierarchy import resolve_parent
    requested_parent = parent
    parent = resolve_parent(tracker, parent)
    items = tracker.sequences if sequence else tracker.tasks
    if sequence:
        from .sequences import SEQUENCE_ID
        require(isinstance(ident, str) and re.fullmatch(SEQUENCE_ID, ident), 'invalid sequence name')
    if operation == 'add':
        require(ident not in items, f'duplicate {"sequence" if sequence else "task"} {ident}', code='conflict')
        if not sequence:
            require(ident is None or isinstance(ident, str) and re.fullmatch(ID, ident), 'invalid numbered task ID')
            require(ident not in tracker.state.get('removed', {}), f'{ident} is a retired ID', code='conflict')
            require(ident is None or group is None,
                    'explicit ID cannot be combined with group')
            require(group is None or parent is None, 'choose group or parent, not both')
            if ident is None:
                from .allocation import allocate_id
                allocate_id(tracker, group=group, parent=parent)  # validate selectors; do not reserve
        seed = ''
    else:
        require(ident in items, f'unknown {"sequence" if sequence else "task"} {ident}', code='unknown_identity')
        if operation == 'done':
            task_id = tracker.closing_gate(ident) if sequence else ident
            task = tracker.tasks[task_id]
            from .operations import _require_planned
            _require_planned(tracker, task_id, operation='done')
            require(not task.done, f'{ident} is already complete; editor authoring cannot amend its evidence', code='conflict')
            require(tracker.enabled(task_id), f'{ident} is optional; explicitly enable optional work', code='conflict')
            require(not tracker.blockers(task.key), f'{ident} has unmet prerequisites', code='unmet_prerequisites')
            seed = ''  # Past evidence is never recycled as a new completion claim.
        elif operation == 'note':
            seed = ''  # Notes neither replace descriptions nor recycle completion evidence.
        else:
            seed = items[ident].description
            if not sequence and items[ident].disposition == 'unplanned':
                from .text_input import CAPTURE_DESCRIPTION_MAX_BYTES
                max_utf8_bytes = (CAPTURE_DESCRIPTION_MAX_BYTES if max_utf8_bytes is None else
                                  min(max_utf8_bytes, CAPTURE_DESCRIPTION_MAX_BYTES))
    # Preserve a selected parent's identity, not its title/body or ancestor chain.
    # An alias may be reassigned while the editor runs outside the writer lock;
    # silently resolving it to a different item would publish an unreviewed edge.
    revision = EditorRevision(tracker.root, operation, requested_ident, sequence, tracker.config.raw,
                              tracker.policy_bytes, _signature(tracker, requested_ident, sequence),
                              (requested_parent, parent) if parent is not None else None)
    return _edit_snapshot(argv, revision, seed, operation=operation, json_mode=json_mode,
                          max_utf8_bytes=max_utf8_bytes)


def _edit_snapshot(argv, revision, seed, *, operation, json_mode=False, max_utf8_bytes=None):
    """Run one private draft session after the caller captures its revision."""
    directory = Path(tempfile.mkdtemp(prefix=f'queuetie-{operation}-'))
    draft = EditorDraft(directory / 'draft.md', revision)
    try:
        with draft.path.open('xb') as stream:
            os.fchmod(stream.fileno(), 0o600)
            stream.write(seed.encode('utf-8'))
    except BaseException:
        draft.discard()
        raise
    try:
        # Shell syntax is parsed only into argv, not evaluated. A GUI editor can
        # run without a terminal; terminal-only editors report their own errors.
        # Keep JSON stdout clean even when the editor writes diagnostics there.
        if json_mode and not sys.stderr.isatty():
            # Capture both descriptors when stderr is a machine-readable pipe.
            # Interactive terminal editors retain the original TTY behavior.
            draft.editor_output = directory / 'editor-output.log'
            with draft.editor_output.open('xb') as diagnostics:
                os.fchmod(diagnostics.fileno(), 0o600)
                completed = subprocess.run([*argv, str(draft.path)], stdout=diagnostics,
                                           stderr=diagnostics, check=False)
        else:
            completed = subprocess.run([*argv, str(draft.path)], stdout=sys.stderr, check=False)
        require(completed.returncode == 0, f'editor exited with status {completed.returncode}; no publication attempted')
        draft.text = _read_draft(draft.path, max_utf8_bytes=max_utf8_bytes,
                                 kind='editor reason' if operation == 'reason' else 'editor description')
        return draft
    except KeyboardInterrupt as error:
        raise draft.retained_error(TaskError('editor cancelled; no publication attempted', code='interrupted')) from error
    except (TaskError, OSError, UnicodeError) as error:
        raise draft.retained_error(error) from error
