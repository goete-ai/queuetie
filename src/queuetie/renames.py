"""Native container renames (47.04 releases, 47.05 milestones and sequences; docs/CONTAINER-RENAMES.md).

One operation renames a set of releases, milestones and sequences
simultaneously, so names can be swapped without temporary names and a release,
its milestone and its sequence can be renamed together. It rewrites every live
reference (typed references in task and gate prerequisites and in container
start barriers, release commitments naming a milestone, and the roadmap filters
in queuetie.toml) in the same publication, advances renamed sequences' epochs,
and records one `renamed` scope-history event so history, baselines and change
reports follow the container. Retained records (DONE.md snapshots, ledgers,
archived definitions) keep the names of their time. A rename never changes an
accepted contract: a container whose closing gate is complete, or a rename that
would change another accepted scope, is refused until those gates are reopened.
"""
from __future__ import annotations

from contextlib import nullcontext
from dataclasses import replace
import json
from pathlib import Path
import re
import tomllib

from .errors import TaskError, require
from .sequences import SEQUENCE_ID

KINDS = ('release', 'milestone', 'sequence')
MAX_RENAMES = 1000
_HEADINGS = {'release': '## Release ', 'milestone': '## Milestone ', 'sequence': '## Sequence '}
_FILTERS = {'release': 'releases', 'milestone': 'milestones'}  # roadmap filter keys in queuetie.toml


def _invalid(message, **details):
    raise TaskError(message, code='invalid_arguments', details={'reason': 'invalid_request', **details})


def normalize(renames):
    """Validated pairs as [{'kind', 'from', 'to'}], sorted; the set applies simultaneously."""
    if not isinstance(renames, (list, tuple)) or not renames:
        _invalid('renames must be a nonempty list of {kind, from, to} objects')
    require(len(renames) <= MAX_RENAMES, f'at most {MAX_RENAMES} renames per operation', code='invalid_arguments',
            details={'reason': 'limit_exceeded', 'limit': MAX_RENAMES})
    rows = []
    for row in renames:
        if not isinstance(row, dict) or set(row) != {'kind', 'from', 'to'}:
            _invalid('each rename is an object with exactly kind, from and to')
        kind, old, new = row['kind'], row['from'], row['to']
        if kind not in KINDS:
            _invalid(f'unsupported rename kind {kind!r}; native renames cover: {", ".join(KINDS)}', kind=kind)
        for value in (old, new):
            if not isinstance(value, str) or not re.fullmatch(SEQUENCE_ID, value):
                _invalid(f'invalid {kind} name {value!r}; names are lowercase kebab-case', name=value)
        if old == new:
            _invalid(f'{kind} {old} is renamed to itself', name=old)
        rows.append(dict(kind=kind, **{'from': old}, to=new))
    for field in ('from', 'to'):
        seen = set()
        for row in rows:
            key = (row['kind'], row[field])
            if key in seen:
                _invalid(f'{row["kind"]} {row[field]} appears twice as a rename {"source" if field == "from" else "target"}',
                         name=row[field])
            seen.add(key)
    return sorted(rows, key=lambda r: (KINDS.index(r['kind']), r['from']))


def cli_pairs(args):
    """--release/--milestone/--sequence OLD=NEW values (repeatable, mixable) as rename objects."""
    rows = []
    for kind in KINDS:
        for value in getattr(args, 'rename_' + kind) or ():
            old, sign, new = value.partition('=')
            require(sign == '=' and old and new, f'--{kind} takes OLD=NEW, not {value!r}', code='invalid_arguments')
            rows.append({'kind': kind, 'from': old, 'to': new})
    require(rows, 'rename needs at least one --release, --milestone or --sequence OLD=NEW', code='invalid_arguments')
    return rows


def _containers(tracker, kind):
    return {'release': tracker.releases, 'milestone': tracker.milestones, 'sequence': tracker.sequences}[kind]


def _closing_gate(tracker, kind, container):
    """A release's or milestone's acceptance gate; a sequence's final gate, if it ends in one."""
    if kind != 'sequence':
        return container.gate
    last = container.items[-1] if container.items else None
    return last if last in tracker.tasks and tracker.tasks[last].gate else None


def _accepted_names(tracker):
    """{(kind, name): gates} for every name an acceptance snapshot in DONE.md records."""
    from .validation import validate_journal
    journal = validate_journal(tracker, tracker.file_bytes('done'))
    names = {}
    for records in journal.by_task.values():
        for record in records:
            scope = (record.acceptance or {}).get('scope')
            if not isinstance(scope, dict):
                continue
            for gate, contract in (scope.get('contracts') or {}).items():
                for kind in ('release', 'milestone'):
                    value = contract.get(kind) if isinstance(contract, dict) else None
                    if isinstance(value, dict) and isinstance(value.get('id'), str):
                        names.setdefault((kind, value['id']), set()).add(gate)
    return names


def _refuse_accepted(tracker, pairs):
    gates = [_closing_gate(tracker, r['kind'], _containers(tracker, r['kind'])[r['from']]) for r in pairs]
    complete = sorted({gate for gate in gates if gate is not None and gate in tracker.done})
    require(not complete, 'reopen the completed acceptance gate before renaming its container: ' + ', '.join(complete),
            code='conflict', details={'reason': 'completed_claims', 'tasks': complete, 'reopen_required': complete})
    accepted = _accepted_names(tracker)
    for row in pairs:
        if row['kind'] not in _FILTERS:
            continue  # legacy sequence-name reuse is unchanged; epochs tell incarnations apart
        gate = _closing_gate(tracker, row['kind'], _containers(tracker, row['kind'])[row['from']])
        holders = accepted.get((row['kind'], row['to']), set())
        require(not holders or holders == {gate},
                f'{row["kind"]} name {row["to"]} is a historically accepted identity of {", ".join(sorted(holders))}; '
                'it cannot be recycled for another container', code='conflict',
                details={'reason': 'recycled_identity', 'kind': row['kind'], 'name': row['to'], 'gates': sorted(holders)})


def _reference_pattern(kind):
    return re.compile(r'"' + kind + r':(' + SEQUENCE_ID + r'):([a-z]+)"')


def _rewrite_references(text, spans, mapping):
    """Edits replacing typed references to renamed containers inside metadata spans only."""
    edits = []
    for kind, names in mapping.items():
        pattern = _reference_pattern(kind)
        for start, end in spans:
            for match in pattern.finditer(text, start, end):
                if match[1] in names:
                    edits.append((match.start(1), match.end(1), names[match[1]]))
    return edits


def _mapped(value, mapping):
    kind, _, rest = value.partition(':')
    name, sep, boundary = rest.partition(':')
    if sep and name in mapping.get(kind, {}):
        return f'{kind}:{mapping[kind][name]}:{boundary}'
    return value


def _rewrite_config(config, mapping):
    """The configuration with renamed roadmap filter names, rewritten in place, or itself."""
    filters = (config.views or {}).get('roadmap_filters') or {}
    changes = {}
    for kind, key in _FILTERS.items():
        values = filters.get(key) or []
        names = mapping.get(kind, {})
        if any(v in names for v in values):
            changes[key] = [names.get(v, v) for v in values]
    if not changes:
        return config
    text = config.raw.decode('utf-8')
    for key, wanted in changes.items():
        names = mapping[{v: k for k, v in _FILTERS.items()}[key]]
        def quoted(match):
            return match[1] + names.get(match[2], match[2]) + match[1]
        def array(match):
            return match[1] + re.sub(r'(["\'])(' + SEQUENCE_ID + r')\1', quoted, match[2]) + match[3]
        text = re.sub(r'(\b' + key + r'[ \t]*=[ \t]*\[)([^\]]*)(\])', array, text)
    try:
        data = tomllib.loads(text)
        original = tomllib.loads(config.raw.decode('utf-8'))
    except ValueError:
        data = original = None
    expected = None
    if original is not None:
        expected = dict(original)
        views = dict(expected.get('views', {}))
        views['roadmap_filters'] = {**views.get('roadmap_filters', {}), **changes}
        expected['views'] = views
    require(data is not None and data == expected,
            'queuetie.toml names a renamed container in views.roadmap_filters in a form that cannot be rewritten in '
            'place; edit that filter first', code='conflict', details={'reason': 'configuration_rewrite'})
    return replace(config, raw=text.encode('utf-8'), views=data.get('views', {}))


def _check_names(tracker, pairs):
    for row in pairs:
        require(row['from'] in _containers(tracker, row['kind']), f'unknown {row["kind"]} {row["from"]}',
                code='unknown_identity', details={'kind': row['kind'], 'name': row['from']})
    for row in pairs:
        sources = {r['from'] for r in pairs if r['kind'] == row['kind']}
        require(row['to'] not in _containers(tracker, row['kind']) or row['to'] in sources,
                f'{row["kind"]} {row["to"]} already exists; rename it away in the same operation to swap names',
                code='conflict', details={'reason': 'duplicate_identity', 'kind': row['kind'], 'name': row['to']})


def stage(tracker, renames, *, configuration=True):
    """The renamed generation as a staged tracker, without I/O (47.04, 47.05; bulk 47.09).

    Returns (updated, details): `details` has the normalized `renames`, the
    `rewritten_references` rows and the `mapping`. With `configuration=False`
    (bulk requests, whose publication never writes queuetie.toml) a rename
    that a roadmap filter names is refused instead of rewriting the filter.
    """
    from .milestone_ops import validate_active_scope, validate_completed_scopes
    from .tracker import Tracker
    pairs = normalize(renames)
    _check_names(tracker, pairs)
    _refuse_accepted(tracker, pairs)
    mapping = {}
    for row in pairs:
        mapping.setdefault(row['kind'], {})[row['from']] = row['to']
    text = tracker.catalogue_text
    edits = []
    for row in pairs:
        container = _containers(tracker, row['kind'])[row['from']]
        start = container.start + len(_HEADINGS[row['kind']])
        require(text[start:start + len(row['from'])] == row['from'], f'{row["kind"]} {row["from"]}: unexpected heading',
                code='conflict')
        edits.append((start, start + len(row['from']), row['to']))
    # A release whose commitments name a renamed milestone gets its metadata
    # rewritten whole (commitments stay sorted); other metadata spans keep their
    # bytes and only their typed references change.
    from .releases import metadata as release_metadata
    milestones = mapping.get('milestone', {})
    rewritten = {}
    for name, release in tracker.releases.items():
        if any(row.get('milestone') in milestones for row in release.commitments):
            rows = [{**row, 'milestone': milestones[row['milestone']]} if row.get('milestone') in milestones else dict(row)
                    for row in release.commitments]
            start = {relation: [_mapped(v, mapping) for v in values] for relation, values in release.start_barrier.items()}
            rewritten[name] = (release.metadata_start, release.metadata_end,
                               release_metadata(rows, release.gate, start, release.version))
    edits += rewritten.values()
    spans = [(t.metadata_start, t.metadata_end) for t in tracker.tasks.values()]
    spans += [(c.metadata_start, c.metadata_end) for group in (tracker.sequences, tracker.milestones)
              for c in group.values()]
    spans += [(r.metadata_start, r.metadata_end) for name, r in tracker.releases.items() if name not in rewritten]
    edits += _rewrite_references(text, spans, mapping)
    for start, end, value in sorted(edits, reverse=True):
        text = text[:start] + value + text[end:]
    config = _rewrite_config(tracker.config, mapping)
    require(configuration or config is tracker.config,
            'a bulk rename cannot rewrite views.roadmap_filters in queuetie.toml; use `queuetie rename`, or edit the '
            'filter first', code='conflict', details={'reason': 'configuration_rewrite'})
    updated = Tracker(tracker.root, config=config, catalogue_text=text, state=tracker.state,
                      policy=(tracker.optional_policy, tracker.policy_bytes), _head=tracker.head,
                      _today=tracker.today, _now=tracker.now, include_optional=tracker.include_optional)
    changes = _verify(tracker, updated, pairs, mapping)
    if 'sequence' in mapping:
        updated = _advance_epochs(tracker, updated, mapping['sequence'])
    try:
        validate_completed_scopes(tracker, updated)
    except TaskError as error:
        if error.details.get('reason') == 'completed_claims':
            error.details['reopen_required'] = list(error.details.get('tasks', ()))
        raise
    validate_active_scope(tracker, updated)
    return updated, dict(renames=pairs, rewritten_references=changes, mapping=mapping)


def rename_containers(root, renames, *, dry_run=False, expected_revision=None):
    """Rename containers as one previewed, revision-checked publication (47.04, 47.05)."""
    from .milestone_ops import _revision
    from .operations import _load, _publish
    from .storage import state_lock
    require(type(dry_run) is bool, 'dry_run must be a boolean', code='invalid_arguments')
    pairs = normalize(renames)
    with (nullcontext() if dry_run else state_lock(Path(root).resolve())):
        tracker, files = _load(root, read_only=dry_run)
        _check_names(tracker, pairs)
        request = dict(operation='rename', renames=pairs)
        revision = _revision(tracker, request)
        require(expected_revision is None or expected_revision == revision, 'rename proposal changed; preview again',
                code='conflict', details={'reason': 'stale_revision'})
        updated, staged = stage(tracker, pairs)
        changes, config, text = staged['rewritten_references'], updated.config, updated.catalogue_text
        outputs = [(config.tasks, text)]
        if updated.state != tracker.state:
            from .state_storage import dumps_state
            outputs.insert(0, (config.state, dumps_state(updated.state)))
        if config.raw != tracker.config.raw:
            outputs.append((config.config_file, config.raw.decode('utf-8')))
        outputs.append((config.todo, updated.markdown()))
        from .preview import describe
        report = describe(tracker, updated, outputs, operation='rename',
                          tasks=sorted({row['holder'].split(' ', 1)[1] for row in changes if row['holder'].startswith('task ')}))
        from .views import publication_outputs
        published = publication_outputs(updated, files, list(outputs))
        views = dict(removed=sorted(str(p.relative_to(tracker.root)) for p, value in published if value is None),
                     added=sorted(str(p.relative_to(tracker.root)) for p, value in published
                                  if value is not None and files.get(p) is None))
        report.update(renames=pairs, rewritten_references=changes, revision=revision,
                      configuration=(None if config.raw == tracker.config.raw else
                                     dict(roadmap_filters=dict(before=(tracker.config.views or {}).get('roadmap_filters'),
                                                               after=(config.views or {}).get('roadmap_filters')))),
                      views=views, history_event=dict(change='renamed', renames=pairs),
                      completion_evidence=False, changed=True, dry_run=dry_run)
        if not dry_run:
            _publish(updated, files, outputs, operation='rename', renames=pairs)
        return updated, report


def request_renames(request):
    """The rename pairs of a bulk request's leading `rename` operation, or None (47.09)."""
    rows = (request or {}).get('operations') or []
    return normalize(rows[0]['renames']) if rows and rows[0].get('kind') == 'rename' else None


def adjust_epochs(state, before_state, renames):
    """Apply the rename epoch rule to an already advanced state, in place (47.09 bulk path)."""
    if state.get('schema', 0) < 9 or not renames:
        return state
    epochs = state['sequence_epochs']['sequences']
    previous = (before_state.get('sequence_epochs') or {}).get('sequences', {})
    for row in renames:
        if row['kind'] == 'sequence':
            epochs[row['to']] = max(epochs.get(row['to'], 0), previous.get(row['from'], 0) + 1)
    return state


def _advance_epochs(before, after, renamed):
    """Sequence epochs after a rename (47.05): every changed context advances, as for any
    sequence edit, and each new name continues past its old name's counter. The old
    name's record is retained, so a later sequence reusing it is a new incarnation."""
    from .operations import _updated
    from .sequence_transfer_state import advance_epochs
    state = advance_epochs(after.state, before, after)
    if state['schema'] >= 9:
        epochs = state['sequence_epochs']['sequences']
        previous = (before.state.get('sequence_epochs') or {}).get('sequences', {})
        for old, new in renamed.items():
            epochs[new] = max(epochs.get(new, 0), previous.get(old, 0) + 1)
    return after if state == after.state else _updated(after, state=state)


def _verify(before, after, pairs, mapping):
    """Check the rewritten catalogue against the intended rename; return reference change rows."""
    for kind in KINDS:
        old, new = set(_containers(before, kind)), set(_containers(after, kind))
        renamed = {r['from']: r['to'] for r in pairs if r['kind'] == kind}
        require(new == {renamed.get(n, n) for n in old}, f'rename did not produce the expected {kind} names',
                code='conflict')
    rows = []
    for ident, task in before.tasks.items():
        for field in ('requires', 'after'):
            values = list(task.metadata.get(field) or [])
            expected = [_mapped(v, mapping) for v in values]
            actual = list(after.tasks[ident].metadata.get(field) or [])
            require(actual == expected, f'{ident}: {field} could not be rewritten safely', code='conflict')
            if expected != values:
                rows.append(dict(holder=f'task {ident}', field=field, before=values, after=expected))
    for kind, attribute in (('sequence', 'sequences'), ('milestone', 'milestones'), ('release', 'releases')):
        renamed = mapping.get(kind, {})
        for name, container in getattr(before, attribute).items():
            current = renamed.get(name, name)
            for field in ('requires', 'after'):
                values = list(container.start_barrier.get(field) or [])
                expected = [_mapped(v, mapping) for v in values]
                actual = list(getattr(after, attribute)[current].start_barrier.get(field) or [])
                require(actual == expected, f'{kind} {current}: start {field} could not be rewritten safely', code='conflict')
                if expected != values:
                    rows.append(dict(holder=f'{kind} {current}', field='start.' + field, before=values, after=expected))
            moved = getattr(after, attribute)[current]
            require((container.title, container.description, getattr(container, 'items', None), getattr(container, 'gate', None)) ==
                    (moved.title, moved.description, getattr(moved, 'items', None), getattr(moved, 'gate', None)),
                    f'{kind} {current}: a rename must not change its declaration', code='conflict')
    milestones = mapping.get('milestone', {})
    for name, release in before.releases.items():
        current = mapping.get('release', {}).get(name, name)
        values = [dict(row) for row in release.commitments]
        expected = sorted(({**row, 'milestone': milestones[row['milestone']]} if row.get('milestone') in milestones else row
                           for row in values), key=lambda row: json.dumps(row, sort_keys=True))
        actual = [dict(row) for row in after.releases[current].commitments]
        require(actual == expected, f'release {current}: commitments could not be rewritten safely', code='conflict')
        if expected != values:
            rows.append(dict(holder=f'release {current}', field='commitments',
                             before=[_commitment(r) for r in values], after=[_commitment(r) for r in expected]))
    return rows


def _commitment(row):
    """A commitment as one line of text for previews and human output."""
    return ' '.join(f'{key}:{row[key]}' for key in ('milestone', 'task') if key in row)


def human_lines(result):
    """Plain summary of a rename preview or publication."""
    verb = 'Would rename' if result['dry_run'] else 'Renamed'
    lines = [f'{verb} ' + ', '.join(f'{r["kind"]} {r["from"]} -> {r["to"]}' for r in result['renames']) + '.']
    for row in result['rewritten_references']:
        lines.append(f'  {row["holder"]} {row["field"]}: {", ".join(row["before"])} -> {", ".join(row["after"])}')
    if result['configuration'] is not None:
        lines.append('  queuetie.toml views.roadmap_filters rewritten.')
    for key in ('removed', 'added'):
        if result['views'][key]:
            lines.append(f'  Generated pages {key}: ' + ', '.join(result['views'][key]))
    if result['dry_run']:
        token = result.get('generation_revision')
        if token:
            lines.append(f'Apply with --expected-revision {token}')
    return lines


_TYPED = re.compile(r'"(sequence|milestone|release):(' + SEQUENCE_ID + r'):([a-z]+)"')


def _removal_position(tracker, ident):
    """The scope-history position of the task's latest removal (0 when it predates the history)."""
    history = tracker.state.get('scope_history')
    removal = next((row for row in reversed(tracker.state.get('lifecycle') or [])
                    if row.get('operation') == 'remove' and ident in row.get('tasks', ())), None)
    if history is None or removal is None or removal.get('operation_id') is None:
        return 0
    record = {'ledger': 'lifecycle', 'operation_id': removal['operation_id']}
    return next((e['position'] for e in history['events'] if e['change'] == 'record' and e['record'] == record), 0)


def restore_mapping(tracker, ident, block):
    """(block, rows): an archived definition with typed references following later renames (44.15).

    Archives are retained records and never rewritten. At restore, a typed
    reference naming a container that was renamed natively after the removal
    names the container's current name. A name that no longer belongs to the
    renamed container but to another one is refused, never silently rebound.
    """
    history = tracker.state.get('scope_history')
    if history is None or not any(e['change'] == 'renamed' for e in history['events']):
        return block, []
    current = {(kind, origin): name for (kind, name), origin in lineage_after(tracker, ident).items()}
    if not current:
        return block, []
    from .catalogue import read_tasks
    task = read_tasks(tracker.config.tasks, text=block)[ident]
    rows, edits = [], []
    for match in _TYPED.finditer(block, task.metadata_start, task.metadata_end):
        kind, name, boundary = match[1], match[2], match[3]
        renamed = current.get((kind, name))
        if renamed is None:
            continue
        held = name in _containers(tracker, kind)
        require(not held, f'{ident}: its archived reference {kind}:{name}:{boundary} named the {kind} now called '
                f'{renamed}, but {name} now names another {kind}; edit the restored reference explicitly',
                code='conflict', details={'reason': 'reused_reference', 'task': ident,
                                          'reference': f'{kind}:{name}:{boundary}', 'renamed_to': renamed})
        edits.append((match.start(2), match.end(2), renamed))
        rows.append(dict(reference=f'{kind}:{name}:{boundary}', restored=f'{kind}:{renamed}:{boundary}'))
    for start, end, value in sorted(edits, reverse=True):
        block = block[:start] + value + block[end:]
    return block, list({row['reference']: row for row in rows}.values())


def lineage_after(tracker, ident):
    """{(kind, current name): name at the task's removal} for containers renamed since then."""
    from .scope_history import lineage
    return lineage(tracker.state['scope_history'], _removal_position(tracker, ident))
