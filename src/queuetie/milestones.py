"""Exact unordered delivery membership over the ordinary task/gate graph."""
from __future__ import annotations

from dataclasses import dataclass, field
import json
import re

from .catalogue import ID, MILESTONE_START, SCOPE_START, structure_text
from .errors import require
from .sequences import SEQUENCE_ID
from .storage import decode_json

HEADER = re.compile(r'^## Milestone (' + SEQUENCE_ID + r') — (.+?)[ \t]*\r?$', re.M)
META = re.compile(r'<!-- milestone:[ \t\r\n]*(\{(?:(?!-->).)*?\})[ \t\r\n]*-->', re.S)


@dataclass(frozen=True)
class Milestone:
    id: str
    title: str
    items: tuple[str, ...]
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


def metadata(items, gate, start=None):
    """One comment-safe authority; serialized order has no graph meaning."""
    from .barriers import field as barrier
    return json.dumps(dict(items=sorted(items), gate=gate, **barrier(start)), ensure_ascii=True).replace('<', r'\u003c').replace('>', r'\u003e')


def read_milestones(text):
    visible = structure_text(text)
    starts = {m.start() for m in re.finditer(MILESTONE_START, visible, re.M)}
    result = {}
    for header in HEADER.finditer(visible):
        if header.start() not in starts:
            # Older catalogues may have ordinary description headings with this
            # spelling. Only an explicit metadata marker adopts the new syntax.
            continue
        ident = header[1]
        require(ident not in result, f'duplicate milestone {ident}', code='conflict')
        boundary = re.search(r'^<a id=|^## Sequence |' + SCOPE_START +
                             r'|^#{2,3} (?:G)?[0-9]{2} — ', visible[header.end():], re.M)
        end = header.end() + boundary.start() if boundary else len(text)
        matches = list(META.finditer(visible, header.end(), end))
        require(len(matches) == 1, f'{ident}: exactly one milestone metadata block required')
        marker = matches[0]
        require(not visible[header.end():marker.start()].strip(), f'{ident}: milestone metadata must precede description')
        raw = text[marker.start(1):marker.end(1)]
        require('<!--' not in raw, f'{ident}: nested milestone comment; escape angle brackets')
        data = decode_json(raw, f'{ident}: milestone metadata')
        require(isinstance(data, dict) and {'items', 'gate'} <= set(data) <= {'items', 'gate', 'start'},
                f'{ident}: milestone metadata fields must be items, gate and optional start barriers')
        items, gate = data['items'], data['gate']
        require(isinstance(items, list) and all(isinstance(i, str) and re.fullmatch(ID, i) for i in items),
                f'{ident}: milestone items must be canonical task IDs')
        require(len(items) == len(set(items)), f'{ident}: duplicate milestone member', code='conflict')
        require(isinstance(gate, str) and re.fullmatch(ID, gate) and gate.startswith('G'),
                f'{ident}: milestone gate must be a canonical gate ID')
        result[ident] = Milestone(ident, text[header.start(2):header.end(2)], tuple(items), gate,
            text[marker.end():end].strip(), header.start(), end, marker.start(1), marker.end(1),
            marker.end(), header.start(2), header.end(2), _start(data, ident))
    require(len(META.findall(visible)) == len(result) == len(re.findall(r'<!--\s*milestone:', visible)),
            'orphan or malformed milestone metadata')
    return result


def _start(data, ident):
    if 'start' not in data:
        return {}
    from .barriers import validate
    return validate(data['start'], ident)


def validate_milestones(milestones, tasks):
    """Reject overlapping pending ownership and incomplete *live* joint units."""
    owners, gates, units = {}, {}, {}
    for task in tasks.values():
        units.setdefault(task.key, set()).add(task.id)
    for milestone in milestones.values():
        gate = milestone.gate
        require(gate in tasks, f'{milestone.id}: unknown milestone gate {gate}', code='unknown_identity')
        require(gate not in gates, f'{gate}: gate belongs to multiple milestones', code='conflict')
        gates[gate] = milestone.id
        members = set(milestone.items)
        for ident in milestone.items:
            require(ident in tasks, f'{milestone.id}: unknown milestone member {ident}', code='unknown_identity')
            task = tasks[ident]
            require(not task.gate, f'{milestone.id}: gates are not implementation members')
            require(task.disposition == 'planned', f'{milestone.id}: off-plan member {ident} requires fresh planning',
                    code='conflict', details={'reason': 'off_plan_member', 'task': ident})
            missing = sorted(units[task.key] - members)
            require(not missing, f'{milestone.id}: split joint unit {task.key}; missing {missing}', code='conflict',
                    details={'reason': 'partial_unit', 'milestone': milestone.id, 'missing': missing})
            owners.setdefault(ident, []).append(milestone.id)
    duplicates = {i: names for i, names in owners.items() if not tasks[i].done and len(names) > 1}
    require(not duplicates, f'duplicate pending milestone ownership: {duplicates}', code='conflict',
            details={'reason': 'duplicate_ownership', 'owners': duplicates})
    return owners, gates


def index_milestones(tracker):
    tracker.milestone_membership, tracker.milestone_gates = validate_milestones(tracker.milestones, tracker.tasks)


def ownership_coverage(tracker):
    missing = [t.id for t in tracker.tasks.values() if not t.gate and not t.done and
               t.disposition == 'planned' and not tracker.milestone_membership.get(t.id)]
    mode = tracker.config.delivery['ownership']
    return dict(policy=mode, scope='catalogue', unowned=missing,
                valid=not missing, enforced=mode == 'required')


def require_ownership(tracker, ids=None):
    coverage = ownership_coverage(tracker)
    missing = coverage['unowned'] if ids is None else [i for i in coverage['unowned'] if i in ids]
    require(not coverage['enforced'] or not missing,
            'milestone ownership required; assign pending commitments: ' + ', '.join(missing),
            code='conflict', details={'reason': 'missing_owner', 'unowned': missing, 'scope': 'catalogue'})


def append_member(text, name, ident):
    require(isinstance(name, str) and re.fullmatch(SEQUENCE_ID, name),
            'milestone placement must name a lowercase kebab-case ID', code='invalid_arguments')
    milestones = read_milestones(text)
    require(name in milestones, f'unknown milestone {name}', code='unknown_identity')
    item = milestones[name]
    require(ident not in item.items, f'{ident}: already a milestone member', code='conflict')
    return text[:item.metadata_start] + metadata([*item.items, ident], item.gate, item.start_barrier) + text[item.metadata_end:]


def milestone_status(tracker, ident=None, **filters):
    from .delivery_reports import milestone_status as report
    return report(tracker, ident, **filters)
