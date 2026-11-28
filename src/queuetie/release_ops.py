"""Release declarations use the native catalogue snapshot and publication path."""
from contextlib import nullcontext
from pathlib import Path
import re

from .errors import require
from .milestone_ops import _effects, _reachable, _revision, validate_active_scope, validate_completed_scopes
from .operations import _description, _load, _publish, _title
from .releases import commitments as normalize_commitments, coverage, metadata, version_value
from .sequences import SEQUENCE_ID
from .storage import state_lock
from .tracker import Tracker


def change_release(root, operation, ident, *, title=None, description=None, description_file=None,
                   commitments=None, commitments_file=None, gate=None, convert_gate=False,
                   requires=None, after=None, dry_run=False, expected_revision=None, start_requires=None, start_after=None,
                   version=None):
    """One explicit declaration; no inferred edges, completion or reconciliation.

    `version` (47.08) sets the release's declared version; an empty string clears it.
    """
    require(operation in ('add', 'edit') and isinstance(ident, str) and re.fullmatch(SEQUENCE_ID, ident),
            'release operation needs add/edit and a lowercase kebab-case ID', code='invalid_arguments')
    require(type(dry_run) is bool and type(convert_gate) is bool, 'release flags must be booleans', code='invalid_arguments')
    require(commitments is None or commitments_file is None, 'choose one commitments source', code='invalid_arguments')
    require(description is None or description_file is None, 'choose one description source', code='invalid_arguments')
    require(operation != 'edit' or any(v is not None for v in (title, description, description_file, commitments,
            commitments_file, gate, requires, after, start_requires, start_after, version)), 'edit release requires a change', code='invalid_arguments')
    require(version is None or version == '' or version_value(version, code='invalid_arguments'),
            'invalid release version', code='invalid_arguments')
    from .text_input import acquire_text
    from .storage import decode_json
    source = acquire_text(root, description_file, 'description') if description_file is not None else None
    declared = acquire_text(root, commitments_file, 'release commitments', max_utf8_bytes=1048576) if commitments_file is not None else None
    with (nullcontext() if dry_run else state_lock(Path(root).resolve())):
        tracker, files = _load(root, read_only=dry_run)
        old = tracker.releases.get(ident)
        require(old is None if operation == 'add' else old is not None,
                f'duplicate release {ident}' if operation == 'add' else f'unknown release {ident}',
                code='conflict' if operation == 'add' else 'unknown_identity')
        if source is not None:
            source.validate(tracker.config); description = source.text
        if declared is not None:
            declared.validate(tracker.config); commitments = decode_json(declared.text, 'release commitments')
        title = _title(title) if title is not None else old.title if old else None
        require(title is not None, 'add release requires a title', code='invalid_arguments')
        description = _description(description) if description is not None else old.description if old else ''
        rows = normalize_commitments(commitments, tracker.resolve_id) if commitments is not None else list(old.commitments) if old else []
        gate = tracker.resolve_id(gate) if gate is not None else old.gate if old else None
        require(gate in tracker.tasks and tracker.tasks[gate].gate, 'name an existing release gate', code='unknown_identity')
        require(old is None or old.gate == gate, 'release gate identity cannot be silently reassigned', code='conflict')
        converting = gate not in tracker.scoped_gates
        require(convert_gate == converting and (old is not None or converting),
                'new release needs an unassociated gate and explicit --convert-gate', code='conflict')
        require(not converting or not tracker.tasks[gate].done, 'reopen a completed legacy gate before release conversion', code='conflict')
        for name, values in (('requires', requires), ('after', after), ('start_requires', start_requires), ('start_after', start_after)):
            require(values is None or isinstance(values, (list, tuple)) and all(isinstance(i, str) for i in values),
                    name + ' must be a list of references', code='invalid_arguments')
        request = dict(operation=operation, release=ident, title=title, description=description,
                       commitments=rows, gate=gate, convert_gate=convert_gate, requires=requires, after=after)
        if start_requires is not None or start_after is not None:
            request.update(start_requires=start_requires, start_after=start_after)
        if version is not None:
            request['version'] = version
        declared = (version or None) if version is not None else old.version if old else None
        revision = _revision(tracker, request)
        from .barriers import assign
        start = assign(tracker, old.start_barrier if old else {}, start_requires, start_after)
        require(expected_revision is None or expected_revision == revision, 'release proposal changed; preview again',
                code='conflict', details={'reason':'stale_revision'})
        text = tracker.catalogue_text
        newline = '\r\n' if '\r\n' in text else '\n'
        edits = []
        if old is None:
            ending = (len(text) - len(text.rstrip('\r\n'))) // len(newline)
            text = text + newline * max(0, 2 - ending) + (
                f'## Release {ident} — {title}\n\n<!-- release: {metadata(rows, gate, start, declared)} -->\n\n' +
                description.replace('\r\n', '\n').replace('\r', '\n').strip('\n') + '\n\n').replace('\n', newline)
        else:
            if title != old.title: edits.append((old.title_start, old.title_end, title))
            if rows != list(old.commitments) or start != old.start_barrier or declared != old.version:
                edits.append((old.metadata_start, old.metadata_end, metadata(rows, gate, start, declared)))
            if description != old.description:
                value = description.replace('\r\n', '\n').replace('\r', '\n').strip('\n').replace('\n', newline)
                edits.append((old.description_start, old.end, newline * 2 + value + newline * 2))
        if requires is not None or after is not None:
            from copy import deepcopy
            from .catalogue import serialize_metadata
            task = tracker.tasks[gate]; data = deepcopy(task.metadata)
            for name, values in (('requires', requires), ('after', after)):
                if values is not None: data[name] = [tracker.resolve_reference(i) for i in values]
            edits.append((task.metadata_start, task.metadata_end, serialize_metadata(data, ident=gate)))
        for start, end, value in sorted(edits, reverse=True): text = text[:start] + value + text[end:]
        updated = Tracker(tracker.root, config=tracker.config, catalogue_text=text, state=tracker.state,
                          policy=(tracker.optional_policy, tracker.policy_bytes), _head=tracker.head, _today=tracker.today, _now=tracker.now)
        validate_completed_scopes(tracker, updated)
        effects = _effects(tracker, updated)
        for owner in effects:
            lost = _reachable(tracker, owner) - _reachable(updated, owner)
            require(not lost, f'{owner}: preserve removed prerequisites explicitly: {sorted(lost)}', code='conflict')
        validate_active_scope(tracker, updated)
        outputs = [(updated.config.tasks, text), (updated.config.todo, updated.markdown())]
        from .preview import describe
        report = describe(tracker, updated, outputs, operation=operation, tasks=[gate])
        report.update(release=ident, revision=revision, coverage=coverage(updated, ident), gate_effects=effects,
                      completion_evidence=False, changed=text != tracker.catalogue_text, dry_run=dry_run)
        if not dry_run and report['changed']: _publish(updated, files, outputs, operation='release-' + operation)
        return updated, report
