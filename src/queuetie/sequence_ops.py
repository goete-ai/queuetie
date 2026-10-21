"""Sequence authoring through the ordinary add/edit/remove verbs and writer lock."""
from __future__ import annotations
from contextlib import nullcontext
from pathlib import Path
import re
from .errors import require
from .operations import _description, _load, _publish, _require_planned, _title, _updated
from .sequences import SEQUENCE_ID
from .state_storage import dumps_state
from .storage import state_lock


def change_sequence(root, operation, ident, *, title=None, description=None,
                    description_file=None, items=None, dry_run=False, expected_revision=None,
                    start_requires=None, start_after=None):
    """Validate the complete graph before publishing TASKS then regenerating TODO.

    Empty sequences are permitted. Removing a sequence only removes its container
    and implicit ordering; members, explicit task dependencies and DONE survive.
    """
    require(operation in {'add', 'edit', 'remove'}, 'invalid sequence operation')
    require(isinstance(ident, str) and re.fullmatch(SEQUENCE_ID, ident),
            'sequence ID must be lowercase kebab-case, such as trust-and-correction')
    require(type(dry_run) is bool, 'dry_run must be a boolean', code='invalid_arguments')
    require(description is None or description_file is None, 'choose description or description file, not both')
    require(items is None or isinstance(items, (list, tuple)), 'sequence items must be a list of task IDs')
    if operation == 'remove':
        require(all(v is None for v in (title, description, description_file, items, start_requires, start_after)),
                'remove sequence does not accept editable fields')
    if operation == 'edit':
        require(any(v is not None for v in (title, description, description_file, items, start_requires, start_after)),
                'edit sequence requires at least one field change')
    from .text_input import acquire_text
    source = acquire_text(root, description_file, 'description') if description_file is not None else None
    with (nullcontext() if dry_run else state_lock(Path(root).resolve())):
        tracker, files = _load(root, read_only=dry_run)
        if expected_revision is not None:
            expected_revision.validate(tracker, operation=operation, ident=ident, sequence=True)
        if items is not None:
            items = [tracker.resolve_id(i) for i in items]
            for member in items:
                if member in tracker.tasks:
                    _require_planned(tracker, member, operation='sequence membership')
        text = tracker.catalogue_text
        exists = ident in tracker.sequences
        require(not exists if operation == 'add' else exists,
                f'duplicate sequence {ident}' if operation == 'add' else f'unknown sequence {ident}',
                code='conflict' if operation == 'add' else 'unknown_identity')
        if source is not None:
            source.validate(tracker.config)
            description = source.text
        if title is not None:
            title = _title(title)
        if description is not None:
            description = _description(description)
        newline = '\r\n' if '\r\n' in text else '\n'
        from .barriers import assign
        from .sequences import metadata
        start = (assign(tracker, tracker.sequences[ident].start_barrier if exists else {}, start_requires, start_after)
                 if operation != 'remove' else {})
        if operation == 'add':
            require(title is not None, 'add sequence requires a title')
            block = (f'## Sequence {ident} — {title}\n\n' +
                     '<!-- sequence: ' + metadata([] if items is None else items, start) + ' -->\n\n' +
                     (description or '').replace('\r\n', '\n').strip('\n') + '\n\n').replace('\n', newline)
            text = text.rstrip('\r\n') + newline * 2 + block
        else:
            sequence = tracker.sequences[ident]
            replacements = []
            if operation == 'remove':
                replacements.append((sequence.start, sequence.end, ''))
            else:
                if title is not None:
                    replacements.append((sequence.title_start, sequence.title_end, title))
                if items is not None and tuple(items) != sequence.items or start != sequence.start_barrier:
                    replacements.append((sequence.metadata_start, sequence.metadata_end,
                                         metadata(sequence.items if items is None else items, start)))
                if description is not None and description.strip() != sequence.description:
                    value = description.replace('\r\n', '\n').replace('\r', '\n').strip('\n')
                    replacements.append((sequence.description_start, sequence.end,
                                         newline * 2 + value.replace('\n', newline) + newline * 2))
            for start, end, value in sorted(replacements, reverse=True):
                text = text[:start] + value + text[end:]
        updated = _updated(tracker, catalogue=text)
        require(updated.tasks == tracker.tasks or
                {i: (t.title, t.done, t.metadata, t.description) for i, t in updated.tasks.items()} ==
                {i: (t.title, t.done, t.metadata, t.description) for i, t in tracker.tasks.items()},
                'sequence authoring must not alter task definitions')
        from .sequence_transfer_state import track_sequence_edit
        updated = track_sequence_edit(tracker, updated)
        from .sequence_size import admit, annotate
        admit(tracker, updated)
        active = updated.active()
        if active:
            require(not updated.blockers(updated.tasks[active['task']].key),
                    'sequence change would block active work; clear its selection explicitly first', code='conflict')
        outputs = [(updated.config.tasks, text), (updated.config.todo, updated.markdown())]
        if updated.state != tracker.state:
            outputs.insert(0, (updated.config.state, dumps_state(updated.state)))
        if not dry_run:
            _publish(updated, files, outputs, operation='sequence-' + operation)
        report = {'operation': operation, 'result': 'ok', 'sequence': ident, 'dry_run': dry_run}
        if operation == 'remove':
            report.update(items=list(tracker.sequences[ident].items), tasks_preserved=True, done_preserved=True)
        else:
            report.update(updated.sequence_status(ident))
        if dry_run:
            from .preview import describe
            report.update(describe(tracker, updated, outputs, operation=operation, sequence=ident,
                          tasks=list(dict.fromkeys([*(tracker.sequences[ident].items if ident in tracker.sequences else ()),
                                                   *(updated.sequences[ident].items if ident in updated.sequences else ())]))))
        return updated, annotate(updated, report)
