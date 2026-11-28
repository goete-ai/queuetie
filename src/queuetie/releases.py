"""Explicit release commitments; only gate prerequisites create graph edges."""
from __future__ import annotations

from collections import deque
from dataclasses import dataclass, field
import json
import re

from .catalogue import ID, RELEASE_START, SCOPE_START, structure_text
from .errors import require
from .impact import effective_dependencies
from .sequences import SEQUENCE_ID
from .storage import decode_json

HEADER = re.compile(r'^## Release (' + SEQUENCE_ID + r') — (.+?)[ \t]*\r?$', re.M)
META = re.compile(r'<!-- release:[ \t\r\n]*(\{(?:(?!-->).)*?\})[ \t\r\n]*-->', re.S)


@dataclass(frozen=True)
class Release:
    id: str
    title: str
    commitments: tuple[dict, ...]
    gate: str
    description: str
    start: int
    end: int
    metadata_start: int
    metadata_end: int
    description_start: int
    title_start: int
    title_end: int
    start_barrier: dict = field(default_factory=dict)
    version: str | None = None  # declared release version (47.08); absent when not declared


def commitments(value, resolve=lambda i: i):
    require(isinstance(value, (list, tuple)), 'release commitments must be a list', code='invalid_arguments')
    result = []
    for row in value:
        require(isinstance(row, dict) and set(row) in ({'milestone'}, {'task'}, {'task', 'milestone'}),
                'commitment must name a milestone or an ordinary task with optional milestone context', code='invalid_arguments')
        row = dict(row)
        if 'milestone' in row:
            require(isinstance(row['milestone'], str) and re.fullmatch(SEQUENCE_ID, row['milestone']),
                    'invalid commitment milestone', code='invalid_arguments')
        if 'task' in row:
            require(isinstance(row['task'], str), 'invalid commitment task', code='invalid_arguments')
            row['task'] = resolve(row['task'])
            require(re.fullmatch(ID, row['task']) and not row['task'].startswith('G'),
                    'release task commitments must name ordinary task IDs', code='invalid_arguments')
        result.append(row)
    keys = [json.dumps(row, sort_keys=True) for row in result]
    require(len(keys) == len(set(keys)), 'duplicate release commitment', code='invalid_arguments')
    return [row for _, row in sorted(zip(keys, result), key=lambda pair: pair[0])]


MAX_VERSION = 200


def version_value(value, *, code='invalid_data', where='release version'):
    """A declared version: nonblank single-line text, kept exactly as written (47.08)."""
    require(isinstance(value, str) and value.strip() and value == value.strip() and len(value) <= MAX_VERSION and
            not any(ch in value for ch in '\r\n\x00') and all(ch.isprintable() for ch in value),
            f'{where} must be nonblank single-line printable text without surrounding whitespace '
            f'(at most {MAX_VERSION} characters)', code=code)
    return value


def metadata(rows, gate, start=None, version=None):
    from .barriers import field as barrier
    return json.dumps(dict(commitments=commitments(rows), gate=gate, **({} if version is None else {'version': version}),
                           **barrier(start)), ensure_ascii=True).replace('<', r'\u003c').replace('>', r'\u003e')


def read_releases(text):
    visible = structure_text(text)
    starts = {m.start() for m in re.finditer(RELEASE_START, visible, re.M)}
    result = {}
    for header in HEADER.finditer(visible):
        if header.start() not in starts:
            continue
        ident = header[1]
        require(ident not in result, f'duplicate release {ident}', code='conflict')
        boundary = re.search(r'^<a id=|^## Sequence |' + SCOPE_START + r'|^#{2,3} (?:G)?[0-9]{2} — ', visible[header.end():], re.M)
        end = header.end() + boundary.start() if boundary else len(text)
        matches = list(META.finditer(visible, header.end(), end))
        require(len(matches) == 1, f'{ident}: exactly one release metadata block required')
        marker = matches[0]
        require(not visible[header.end():marker.start()].strip(), f'{ident}: release metadata must precede description')
        raw = text[marker.start(1):marker.end(1)]
        require('<!--' not in raw, f'{ident}: nested release comment')
        data = decode_json(raw, f'{ident}: release metadata')
        require(isinstance(data, dict) and {'commitments', 'gate'} <= set(data) <= {'commitments', 'gate', 'version', 'start'},
                'release fields must be commitments, gate and optional version and start barriers')
        if 'version' in data:
            version_value(data['version'], where=f'{ident}: release version')
        gate = data['gate']
        require(isinstance(gate, str) and re.fullmatch(ID, gate) and gate.startswith('G'), 'invalid release gate')
        result[ident] = Release(ident, text[header.start(2):header.end(2)], tuple(commitments(data['commitments'])), gate,
            text[marker.end():end].strip(), header.start(), end, marker.start(1), marker.end(1), marker.end(),
            header.start(2), header.end(2), _start(data, ident), data.get('version'))
    require(len(META.findall(visible)) == len(result) == len(re.findall(r'<!--\s*release:', visible)), 'orphan or malformed release metadata')
    return result


def _start(data, ident):
    if 'start' not in data:
        return {}
    from .barriers import validate
    return validate(data['start'], ident)


def index_releases(tracker):
    gates = {}
    for name, release in tracker.releases.items():
        require(release.gate in tracker.tasks, f'{name}: unknown release gate {release.gate}', code='unknown_identity')
        require(release.gate not in gates and release.gate not in tracker.milestone_gates,
                f'{release.gate}: acceptance gate has multiple scope associations', code='conflict')
        gates[release.gate] = name
        for row in release.commitments:
            require('milestone' not in row or row['milestone'] in tracker.milestones,
                    f'{name}: unknown commitment milestone', code='unknown_identity')
            require('task' not in row or row['task'] in tracker.tasks or row['task'] in tracker.state.get('removed', {}),
                    f'{name}: unknown commitment task', code='unknown_identity')
    tracker.release_gates = gates
    tracker.scoped_gates = set(tracker.milestone_gates) | set(gates)


def prerequisite_paths(tracker, root):
    """Shortest expanded work-unit paths, retaining edge provenance."""
    paths, pending = {root: []}, deque([root])
    while pending:
        ident = pending.popleft()
        for edge in sorted(effective_dependencies(tracker, ident), key=lambda e:(e['prerequisite'],e['member'],e['kinds'])):
            target = edge['prerequisite']
            if target not in paths:
                paths[target] = paths[ident] + [edge]
                pending.append(target)
    return paths


def coverage(tracker, name):
    require(name in tracker.releases, f'unknown release {name}', code='unknown_identity')
    release = tracker.releases[name]
    paths = prerequisite_paths(tracker, release.gate)
    resolved, implementation, required, problems = [], set(), set(), []
    for original in release.commitments:
        row = dict(original)
        owner = row.get('milestone')
        if 'task' in row:
            ident = row['task']
            if ident in tracker.tasks and tracker.tasks[ident].disposition == 'planned':
                implementation.add(ident)
            owners = tracker.milestone_membership.get(ident, [])
            if owner is None and len(owners) == 1:
                owner = owners[0]
            if owner is None or owner not in owners:
                problems.append(dict(code='ambiguous-owner' if len(owners) > 1 else 'unowned-commitment', commitment=row))
            if ident not in tracker.tasks or tracker.tasks[ident].disposition != 'planned':
                problems.append(dict(code='off-plan-or-archived-commitment', commitment=row))
        else:
            implementation.update(tracker.milestones[owner].items)
        gate = tracker.milestones[owner].gate if owner in tracker.milestones else None
        if gate is not None:
            required.add(gate)
        resolved.append(dict(commitment=row, milestone=owner, required_gate=gate,
                             covered=gate is not None and gate in paths,
                             path=paths.get(gate)))
    for ident in sorted(implementation):
        if ident not in tracker.tasks:
            continue
        missing = set(tracker.units[tracker.tasks[ident].key]) - implementation
        if missing:
            problems.append(dict(code='split-unit', task=ident, missing=sorted(missing)))
    missing = sorted(required - paths.keys())
    problems.extend(dict(code='omitted-acceptance-gate', gate=g) for g in missing)
    return dict(valid=not problems, commitments=resolved, implementation=sorted(implementation),
                required_gates=sorted(required), missing_gates=missing, problems=problems,
                acceptance_closure=sorted(i for i in paths if i != release.gate and tracker.tasks[i].gate),
                additional_prerequisites=sorted(set(paths) - {release.gate} - implementation - required))


def validate_frozen(value, scope, gate):
    """Recompute coverage from the captured graph/contracts, never today's owners."""
    from types import SimpleNamespace
    require(isinstance(value, dict) and set(value) - {'version'} == {'id', 'description', 'commitments', 'coverage'} and
            ('version' not in value or isinstance(value['version'], str) and bool(value['version'].strip())) and
            isinstance(value['id'], str) and re.fullmatch(SEQUENCE_ID, value['id']) and
            isinstance(value['description'], str) and commitments(value['commitments']) == value['commitments'],
            'invalid frozen release contract')
    milestones = {c['milestone']['id']: SimpleNamespace(gate=g, items=c['milestone']['members'])
                  for g, c in scope['contracts'].items() if c['milestone'] is not None}
    owners = {}
    for name, milestone in milestones.items():
        for ident in milestone.items:
            owners.setdefault(ident, []).append(name)
    tasks = {i: SimpleNamespace(key=tuple(scope['units'][i]), disposition='planned', gate=i.startswith('G'))
             for i in scope['edges']}
    captured = SimpleNamespace(tasks=tasks, units={tuple(v): v for v in scope['units'].values()},
        edges=scope['edges'], state={'removed': {}}, milestones=milestones, milestone_membership=owners,
        releases={value['id']: SimpleNamespace(gate=gate, commitments=value['commitments'])})
    require(all('milestone' not in row or row['milestone'] in milestones for row in value['commitments']) and
            all('task' not in row or row['task'] in tasks for row in value['commitments']), 'missing frozen release commitments')
    expected = coverage(captured, value['id'])
    require(expected['valid'] and expected == value['coverage'], 'frozen release coverage differs from captured obligations')
