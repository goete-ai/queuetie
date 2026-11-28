"""Frozen scoped-gate claims, carried by the native completion journal.

The ledger retains only the snapshot digest. Definitions own current scope;
these records are immutable historical evidence, never an editable owner map.
"""
from __future__ import annotations

from copy import deepcopy
import hashlib
import json
import re

from .catalogue import ID
from .errors import require
from .lifecycle_state import evidence_cutoff


def canonical(value):
    return json.dumps(value, sort_keys=True, ensure_ascii=True, separators=(',', ':'))


def fingerprint(value):
    return hashlib.sha256(canonical(value).encode('utf-8')).hexdigest()


def scope(tracker, gate, *, gates=None, typed=None, coverages=None):
    """Canonical effective closure; unordered source order and labels are inert.

    A caller computing many scopes of one tracker may pass its project-wide
    `acceptance_gates` and `references.bindings` once; the scope only reads them.
    `coverages` caches release coverage by release for that one tracker (46.01).
    """
    name = tracker.milestone_gates.get(gate)
    release_name = tracker.release_gates.get(gate)
    require(gate in (tracker.acceptance_gates if gates is None else gates), f'{gate}: no scoped acceptance contract',
            code='invalid_arguments')
    milestone = tracker.milestones.get(name)
    reached, pending = set(), [gate]
    while pending:
        ident = pending.pop()
        if ident in reached:
            continue
        reached.add(ident)
        pending.extend(tracker.units[tracker.tasks[ident].key])
        pending.extend(tracker.edges[ident])
    contracts = {}
    extended = bool(reached.intersection(tracker.release_gates))
    def release_contract(ident):
        from .releases import coverage
        release = tracker.releases[tracker.release_gates[ident]]
        if coverages is None:
            covered = coverage(tracker, release.id)
        else:
            if release.id not in coverages:
                coverages[release.id] = coverage(tracker, release.id)
            covered = deepcopy(coverages[release.id])
        # A declared version joins the contract (47.08); without one, snapshots are unchanged.
        return dict(id=release.id, description=release.description,
                    commitments=deepcopy(list(release.commitments)), coverage=covered,
                    **({} if release.version is None else {'version': release.version}))
    for ident in sorted(reached):
        if tracker.tasks[ident].gate:
            member = tracker.milestone_gates.get(ident)
            contracts[ident] = dict(description=tracker.tasks[ident].description,
                milestone=None if member is None else dict(id=member,
                    description=tracker.milestones[member].description,
                    members=sorted(tracker.milestones[member].items)))
            if extended:
                contracts[ident]['release'] = release_contract(ident) if ident in tracker.release_gates else None
    result = dict(milestone=name, gate=gate,
        members=(sorted(milestone.items) if milestone else release_contract(gate)['coverage']['implementation']
                 if release_name is not None else sorted(i for i in reached if not tracker.tasks[i].gate)),
        units={i: sorted(tracker.units[tracker.tasks[i].key]) for i in sorted(reached)},
        edges={i: {t: sorted(k) for t, k in sorted(tracker.edges[i].items())} for i in sorted(reached)},
        sequences={name: [i for i in seq.items if i in reached]
                   for name, seq in sorted(tracker.sequences.items()) if reached.intersection(seq.items)},
        contracts=contracts)
    if extended:
        result['release'] = release_contract(gate) if release_name is not None else None
    if typed is None:
        from .references import bindings
        typed = bindings(tracker)
    references = {i: rows for i, rows in typed.items() if i in reached}
    if references or gate not in tracker.scoped_gates:
        result['references'] = references
        result['boundary'] = (None if gate in tracker.scoped_gates else dict(
            sequences={n: dict(items=list(s.items), description=s.description)
                       for n, s in tracker.sequences.items() if s.items and s.items[-1] == gate}))
    return result


def shared(tracker):
    """Project-wide inputs of every scope of one tracker, computed once for a loop over gates."""
    from .references import bindings
    return dict(gates=tracker.acceptance_gates, typed=bindings(tracker), coverages={})


def scope_changes(before, after, *, fingerprints=True):
    """Gates whose scope differs, with before/after fingerprints unless only the gates are needed."""
    old_shared, new_shared = shared(before), shared(after)
    result = {}
    for gate in old_shared['gates'] | new_shared['gates']:
        old = scope(before, gate, **old_shared) if gate in old_shared['gates'] else None
        new = scope(after, gate, **new_shared) if gate in new_shared['gates'] else None
        if old != new:
            result[gate] = (dict(before=fingerprint(old) if old else None, after=fingerprint(new) if new else None)
                            if fingerprints else {})
    return result


def current_record(tracker, journal, ident):
    rows = journal.by_task.get(ident, ())
    return rows[-1] if len(rows) > evidence_cutoff(tracker.state, ident) else None


def evidence(tracker, journal, ids):
    result = {}
    for ident in sorted(ids):
        record = current_record(tracker, journal, ident)
        row = dict(complete=ident in tracker.done, kind='unknown', cycle=None, digest=None,
                   recorded_at=None, head=None, acceptance_digest=None)
        if record is not None and ident in tracker.done:
            row.update(kind='cycle' if record.cycle else 'legacy', cycle=record.cycle,
                digest=record.digest, recorded_at=record.recorded_at, head=record.head,
                acceptance_digest=record.acceptance_digest)
        result[ident] = row
    return result


def proposal(tracker, journal, gate, **context):
    captured = scope(tracker, gate, **context)
    references = evidence(tracker, journal, set(captured['edges']) - {gate})
    history = dict(records=[dict(cycle=r.cycle, digest=r.digest) for r in journal.by_task.get(gate, ())],
                   cutoff=evidence_cutoff(tracker.state, gate))
    result = dict(schema=3 if 'references' in captured else 2 if 'release' in captured else 1,
                  scope=captured, scope_revision=fingerprint(captured),
                  evidence=references, gate_history=history)
    result['revision'] = fingerprint(dict(scope_revision=result['scope_revision'],
                                          evidence=references, gate_history=history))
    return result


def freeze(tracker, journal, gate, event):
    result = proposal(tracker, journal, gate)
    from .references import require_acceptance
    require_acceptance(tracker, journal, gate)
    if gate in tracker.release_gates:
        covered = result['scope']['release']['coverage']
        require(covered['valid'], f'{gate}: release acceptance coverage is incomplete',
                code='conflict', details={'reason': 'release_coverage', 'coverage': covered})
        unaccepted = [i for i in result['scope']['edges'] if i != gate and i in tracker.acceptance_gates and
                      not status(tracker, journal, i)['accepted']]
        require(not unaccepted, f'{gate}: prerequisite acceptance is pending or unknown: {unaccepted}',
                code='unmet_prerequisites', details={'reason': 'acceptance_pending', 'gates': unaccepted})
    missing = [i for i, row in result['evidence'].items() if not row['complete']]
    require(not missing, f'{gate}: scoped acceptance has unfinished prerequisites: {missing}',
            code='unmet_prerequisites', details={'task': gate, 'blockers': missing})
    result['event'] = {k: event[k] for k in ('cycle', 'digest', 'recorded_at', 'head')}
    return result


def validate_snapshot(value):
    """Validate frozen structure without interpreting today's changed definitions."""
    fields = {'schema', 'scope', 'scope_revision', 'evidence', 'gate_history', 'revision', 'event'}
    require(isinstance(value, dict) and set(value) == fields and type(value['schema']) is int and value['schema'] in (1, 2, 3),
            'invalid acceptance snapshot fields')
    s = value['scope']
    typed = value['schema'] == 3
    extended = value['schema'] == 2 or typed and isinstance(s, dict) and 'release' in s
    require(isinstance(s, dict) and set(s) == ({'milestone', 'gate', 'members', 'units', 'edges', 'sequences', 'contracts'} |
                                             ({'release'} if extended else set()) |
                                             ({'references', 'boundary'} if typed else set())),
            'invalid acceptance scope fields')
    def ids(items):
        return isinstance(items, list) and all(isinstance(i, str) and re.fullmatch(ID, i) for i in items) and len(items) == len(set(items))
    require((s['milestone'] is None and (extended and s['release'] is not None or typed and s['boundary'] is not None) or
             isinstance(s['milestone'], str) and re.fullmatch(r'[a-z][a-z0-9]*(?:-[a-z0-9]+)*', s['milestone'])) and
            isinstance(s['gate'], str) and re.fullmatch(ID, s['gate']) and s['gate'].startswith('G') and ids(s['members']),
            'invalid acceptance identities')
    require(isinstance(s['units'], dict) and isinstance(s['edges'], dict) and s['units'].keys() == s['edges'].keys() and
            ids(list(s['edges'])) and s['gate'] in s['edges'] and set(s['members']) <= s['edges'].keys(),
            'invalid acceptance closure')
    for ident, members in s['units'].items():
        require(ids(members) and members == sorted(members) and ident in members and set(members) <= s['units'].keys() and
                all(s['units'][i] == members for i in members), 'invalid acceptance joint unit')
    for targets in s['edges'].values():
        require(isinstance(targets, dict) and targets.keys() <= s['edges'].keys() and
                all(isinstance(k, list) and k and all(isinstance(v, str) and v for v in k) and k == sorted(set(k))
                    for k in targets.values()), 'invalid acceptance edges')
    require(isinstance(s['sequences'], dict) and all(isinstance(n, str) and ids(items) and set(items) <= s['edges'].keys()
            for n, items in s['sequences'].items()), 'invalid acceptance sequence order')
    require(isinstance(s['contracts'], dict) and s['contracts'].keys() == {i for i in s['edges'] if i.startswith('G')},
            'invalid acceptance gate contracts')
    for contract in s['contracts'].values():
        require(isinstance(contract, dict) and set(contract) == ({'description', 'milestone'} | ({'release'} if extended else set())) and
                isinstance(contract['description'], str), 'invalid acceptance contract')
        m = contract['milestone']
        require(m is None or isinstance(m, dict) and set(m) == {'id', 'description', 'members'} and
                isinstance(m['id'], str) and isinstance(m['description'], str) and ids(m['members']) and
                set(m['members']) <= s['edges'].keys(), 'invalid acceptance milestone contract')
    if s['milestone'] is not None:
        require(s['contracts'][s['gate']]['milestone'] is not None and
                s['contracts'][s['gate']]['milestone']['id'] == s['milestone'] and
                s['contracts'][s['gate']]['milestone']['members'] == s['members'], 'acceptance association differs')
    if extended:
        from .releases import validate_frozen
        for gate, contract in s['contracts'].items():
            if contract['release'] is not None:
                require(contract['milestone'] is None, 'gate cannot accept both milestone and release')
                validate_frozen(contract['release'], s, gate)
        require(s['release'] == s['contracts'][s['gate']]['release'] and
                (s['release'] is None or s['release']['coverage']['implementation'] == s['members']),
                'release acceptance association differs')
    if typed:
        from .references import validate_frozen
        validate_frozen(s)
    refs = value['evidence']
    require(isinstance(refs, dict) and refs.keys() == s['edges'].keys() - {s['gate']}, 'invalid acceptance evidence closure')
    for row in refs.values():
        require(isinstance(row, dict) and set(row) == {'complete', 'kind', 'cycle', 'digest', 'recorded_at', 'head', 'acceptance_digest'} and
                row['complete'] is True and row['kind'] in ('cycle', 'legacy', 'unknown'), 'invalid acceptance evidence reference')
        require((row['kind'] == 'cycle') == (row['cycle'] is not None) and
                (row['kind'] == 'unknown') == (row['digest'] is None), 'invalid acceptance evidence identity')
        if row['kind'] == 'unknown':
            require(all(row[k] is None for k in ('recorded_at', 'head', 'acceptance_digest')), 'invented historical provenance')
    h = value['gate_history']
    require(isinstance(h, dict) and set(h) == {'records', 'cutoff'} and isinstance(h['records'], list) and
            type(h['cutoff']) is int and 0 <= h['cutoff'] <= len(h['records']) and
            all(isinstance(r, dict) and set(r) == {'cycle', 'digest'} for r in h['records']), 'invalid acceptance history binding')
    require(value['scope_revision'] == fingerprint(s) and value['revision'] == fingerprint(dict(
        scope_revision=value['scope_revision'], evidence=refs, gate_history=h)), 'acceptance revision mismatch')
    from .completion_state import validate_event
    validate_event(value['event'], 'acceptance')


def validate_references(journal, records):
    """Use the caller's collected scoped records; do not rescan legacy history."""
    for record in records:
        prior = []
        for previous in journal.by_task[record.task]:
            if previous.cycle == record.cycle:
                break
            prior.append(dict(cycle=previous.cycle, digest=previous.digest))
        require(record.acceptance['gate_history']['records'] == prior,
                f'{record.task}: acceptance refers to changed prior gate history')
        for ident, ref in record.acceptance['evidence'].items():
            if ref['kind'] == 'unknown':
                continue
            candidates = journal.by_task.get(ident, ())
            found = next((r for r in candidates if r.cycle == ref['cycle'] and r.digest == ref['digest']), None)
            require(found is not None and found.recorded_at == ref['recorded_at'] and
                    found.head == ref['head'] and found.acceptance_digest == ref['acceptance_digest'],
                    f'{record.task}: acceptance references missing or changed evidence for {ident}')


def status(tracker, journal, gate, **context):
    """Acceptance state of one gate; loops over gates pass `shared(tracker)` as context."""
    current = proposal(tracker, journal, gate, **context)
    record = current_record(tracker, journal, gate) if gate in tracker.done else None
    accepted = record.acceptance if record is not None else None
    matches = accepted is not None and accepted['scope_revision'] == current['scope_revision'] and accepted['evidence'] == current['evidence']
    return dict(state='accepted' if matches else 'stale' if accepted else 'unknown' if gate in tracker.done else 'pending',
                accepted=bool(matches), scope_revision=current['scope_revision'],
                revision=accepted['revision'] if matches else current['revision'],
                cycle=record.cycle if record else None, snapshot=deepcopy(accepted))


def state(tracker, journal, gate, **context):
    """Just `state` and `accepted` of `status`, computing a proposal only when it decides them.

    A gate that is not done is pending, and a done gate without frozen acceptance
    is unknown, whatever its current scope; only an accepted record is compared.
    """
    record = current_record(tracker, journal, gate) if gate in tracker.done else None
    if record is None or record.acceptance is None:
        return dict(state='unknown' if gate in tracker.done else 'pending', accepted=False)
    value = status(tracker, journal, gate, **context)
    return dict(state=value['state'], accepted=value['accepted'])


def require_current(tracker, journal):
    context = shared(tracker)
    for gate in context['gates']:
        if gate in tracker.done:
            value = status(tracker, journal, gate, **context)
            require(value['state'] != 'stale', f'{gate}: accepted scope or completion evidence changed; explicitly reopen affected claims',
                    code='conflict', details={'reason': 'stale_acceptance', 'task': gate})
