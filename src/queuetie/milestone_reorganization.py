"""Milestone proposals composed by the native transfer/planning transaction.

This module owns delivery semantics, not locks, publication or a second ledger.
The transfer engine captures, validates, records and recovers the final proposal.
"""
from __future__ import annotations

from copy import deepcopy
from dataclasses import replace
import re

import hashlib
from .acceptance import canonical, fingerprint
from .errors import require
from .milestones import metadata, read_milestones
from .sequences import SEQUENCE_ID


def normalize(value, resolve):
    """Canonical JSON intent, also usable with retained historical identities."""
    from .operations import _description, _title
    from .sequence_transfers import reason_text
    require(isinstance(value, dict) and not set(value) - {'milestones', 'gates', 'convert_gates', 'obligations'},
            'delivery requires milestone/gate definitions and exact obligation decisions', code='invalid_arguments')
    def name(value):
        require(isinstance(value, str) and re.fullmatch(SEQUENCE_ID, value),
                'milestone names must be lowercase kebab-case', code='invalid_arguments')
        return value
    def ids(values, gates=False):
        require(isinstance(values, list) and all(isinstance(i, str) for i in values),
                'delivery identities must be lists', code='invalid_arguments')
        result = [resolve(i) for i in values]
        require(len(result) == len(set(result)) and (not gates or all(i.startswith('G') for i in result)),
                'duplicate delivery identity or non-gate', code='invalid_arguments')
        return sorted(result)
    milestones, gates = {}, {}
    for key in ('milestones', 'gates'):
        require(isinstance(value.get(key, {}), dict), key + ' must be an object', code='invalid_arguments')
    for ident, row in value.get('milestones', {}).items():
        name(ident)
        require(isinstance(row, dict) and row and not set(row) - {'items', 'gate', 'title', 'description'},
                'invalid milestone proposal fields', code='invalid_arguments')
        result = {}
        for key, item in row.items():
            if key == 'items': result[key] = ids(item)
            elif key == 'gate': result[key] = ids([item], gates=True)[0]
            elif key == 'title': result[key] = _title(item)
            else: result[key] = _description(item)
        milestones[ident] = result
    for raw, row in value.get('gates', {}).items():
        gate = ids([raw], gates=True)[0]
        require(gate not in gates and isinstance(row, dict) and row and not set(row) - {'requires', 'after'},
                'gate edits must name unique gates and requires/after fields', code='invalid_arguments')
        from .references import normalize as reference
        values = {}
        for key, items in row.items():
            require(isinstance(items, list), 'gate prerequisites must be lists', code='invalid_arguments')
            refs = [reference(i, resolve) for i in items]
            require(len(refs) == len(set(refs)), 'duplicate gate prerequisite', code='invalid_arguments')
            values[key] = sorted(refs)
        gates[gate] = values
    conversions = ids(value.get('convert_gates', []), gates=True)
    obligations, seen = [], set()
    require(isinstance(value.get('obligations', []), list), 'obligations must be a list', code='invalid_arguments')
    for row in value.get('obligations', []):
        require(isinstance(row, dict) and set(row) in ({'gate', 'prerequisite', 'destination'},
                {'gate', 'prerequisite', 'withdrawal'}), 'invalid obligation decision fields', code='invalid_arguments')
        gate, target = ids([row['gate']], gates=True)[0], ids([row['prerequisite']])[0]
        require((gate, target) not in seen, 'duplicate obligation decision', code='invalid_arguments')
        seen.add((gate, target))
        result = dict(gate=gate, prerequisite=target)
        if 'destination' in row:
            dest = row['destination']
            require(isinstance(dest, dict) and set(dest) in ({'milestone'}, {'gate'}),
                    'destination must name one milestone owner or acceptance gate', code='invalid_arguments')
            result['destination'] = ({'milestone': name(dest['milestone'])} if 'milestone' in dest
                                     else {'gate': ids([dest['gate']], gates=True)[0]})
        else:
            withdrawal = row['withdrawal']
            require(isinstance(withdrawal, dict) and set(withdrawal) == {'reason', 'commitment'} and
                    type(withdrawal['commitment']) is bool, 'withdrawal must distinguish scope from commitment',
                    code='invalid_arguments')
            result['withdrawal'] = dict(reason=reason_text(withdrawal['reason'], required=True),
                                        commitment=withdrawal['commitment'])
        obligations.append(result)
    require(milestones or gates, 'delivery proposal needs milestone or gate changes', code='invalid_arguments')
    return dict(milestones=dict(sorted(milestones.items())), gates=dict(sorted(gates.items())),
                convert_gates=conversions, obligations=sorted(obligations, key=lambda r: (r['gate'], r['prerequisite'])))


def subjects(delivery):
    result = set(delivery['convert_gates']) | set(delivery['gates'])
    for row in delivery['milestones'].values():
        result.update(row.get('items', []))
        if 'gate' in row: result.add(row['gate'])
    for row in delivery['gates'].values():
        from .references import parse
        for items in row.values():
            for item in items:
                parts = parse(item)
                if parts is None: result.add(item)
                elif parts[0] == 'task': result.add(parts[1])
    for row in delivery['obligations']:
        result.update((row['gate'], row['prerequisite']))
        if 'gate' in row.get('destination', {}): result.add(row['destination']['gate'])
    return result


def stage(tracker, tasks, delivery):
    """Change declarations in memory; validate only the combined final graph."""
    source = tracker.catalogue_text
    newline = '\r\n' if '\r\n' in source else '\n'
    edits, added = [], []
    def edit(start, end, value):
        if source[start:end] != value:
            edits.append(dict(start=start, before=source[start:end], after=value))
    for name, row in delivery['milestones'].items():
        old = tracker.milestones.get(name)
        require(old is not None or {'title', 'items', 'gate'} <= row.keys(),
                f'{name}: a new milestone requires title, items and gate', code='invalid_arguments')
        title = row.get('title', old.title if old else '')
        description = row.get('description', old.description if old else '')
        items = row.get('items', list(old.items) if old else [])
        gate = row.get('gate', old.gate if old else None)
        if old is None:
            added.append((f'## Milestone {name} — {title}\n\n<!-- milestone: {metadata(items, gate)} -->\n\n' +
                          description.strip('\r\n') + '\n\n').replace('\r\n', '\n').replace('\n', newline))
        else:
            if title != old.title: edit(old.title_start, old.title_end, title)
            if set(items) != set(old.items) or gate != old.gate:
                edit(old.metadata_start, old.metadata_end, metadata(items, gate, old.start_barrier))
            if description != old.description:
                value = description.replace('\r\n', '\n').replace('\r', '\n').strip('\n').replace('\n', newline)
                edit(old.description_start, old.end, newline * 2 + value + newline * 2)
    if added:
        ending = (len(source) - len(source.rstrip('\r\n'))) // len(newline)
        edits.append(dict(start=len(source), before='', after=newline * max(0, 2 - ending) + ''.join(added)))
    from .lifecycle import _apply
    milestones = read_milestones(_apply(source, sorted(edits, key=lambda e: e['start'])))
    conversions = {m.gate for m in milestones.values()} - set(tracker.milestone_gates)
    require(conversions == set(delivery['convert_gates']), 'name exactly the legacy gates being converted',
            code='conflict', details={'reason': 'gate_conversion_required', 'gates': sorted(conversions)})
    require(set(tracker.milestone_gates) <= {m.gate for m in milestones.values()},
            'a scoped gate must retain an explicit milestone association', code='conflict')
    changed, tasks = [], dict(tasks)
    for gate, row in delivery['gates'].items():
        data = deepcopy(tasks[gate].metadata)
        data.update(row)
        if data != tasks[gate].metadata:
            tasks[gate] = replace(tasks[gate], metadata=data)
            changed.append(gate)
    return tasks, milestones, edits, changed


def closure(tracker, gate):
    reached, pending = set(), [gate]
    while pending:
        ident = pending.pop()
        if ident in reached: continue
        reached.add(ident)
        pending.extend(tracker.units[tracker.tasks[ident].key])
        pending.extend(tracker.edges[ident])
    return reached - {gate}


def _assembled(pieces):
    """canonical() of a dict, from its keys and their values' cached canonical texts."""
    return '{' + ','.join(canonical(key) + ':' + text for key, text in sorted(pieces.items())) + '}'


def review_contexts(tracker, contexts):
    """Extend only new delivery reviews; old transfer receipts keep their shape.

    Each scope_revision is exactly the fingerprint of the documented nested
    dict. Canonical JSON sorts keys, so the text is assembled from each task's,
    milestone's, release's and owner's canonical text, computed once (46.01).
    """
    from .acceptance import scope, shared
    result = deepcopy(contexts)
    common = shared(tracker) if result else None  # project-wide, so computed once for every gate
    cache = {}

    def text(kind, key, value):
        if (kind, key) not in cache:
            cache[kind, key] = canonical(value())
        return cache[kind, key]

    def digest(value):
        return hashlib.sha256(value.encode('utf-8')).hexdigest()
    for gate, context in result.items():
        reached = {gate, *closure(tracker, gate)}
        base = ('{"contracts":' + _assembled({i: text('contract', i, lambda i=i: tracker.tasks[i].description)
                                              for i in reached if tracker.tasks[i].gate}) +
                ',"edges":' + _assembled({i: text('edges', i, lambda i=i: tracker.edges[i]) for i in reached}) +
                ',"milestones":' + _assembled({name: text('milestone', name, lambda m=tracker.milestones[name]:
                                                         dict(gate=m.gate, items=sorted(m.items), description=m.description))
                                               for name, m in tracker.milestones.items() if m.gate in reached}) +
                ',"units":' + _assembled({i: text('unit', i, lambda i=i: sorted(tracker.units[tracker.tasks[i].key]))
                                          for i in reached}) + '}')
        context['scope_revision'] = digest(base)
        if reached.intersection(tracker.release_gates):
            context['scope_revision'] = digest('{"base":' + canonical(context['scope_revision']) + ',"releases":' +
                _assembled({g: text('release', g, lambda g=g: scope(tracker, g, **common)['release'])
                            for g in reached.intersection(tracker.release_gates)}) + '}')
        owners = {i: text('references', i, lambda i=i: common['typed'][i]) for i in common['typed'] if i in reached}
        if owners:
            context['scope_revision'] = digest('{"base":' + canonical(context['scope_revision']) +
                                               ',"references":' + _assembled(owners) + '}')
    return result


def declarations(tracker):
    return {name: dict(title=m.title, description=m.description, items=sorted(m.items), gate=m.gate)
            for name, m in sorted(tracker.milestones.items())}


RECORD_VERSION = 2


def review(before, after, delivery, leaving, *, version=RECORD_VERSION):
    """Account for direct and transitive lost obligations, including consumers.

    Version 2 (new reorganizations) keeps only what changed; version 1 is the
    complete record that earlier receipts retain, reproduced for their recovery.
    """
    gates = [i for i, t in before.tasks.items() if t.gate]
    old = {g: closure(before, g) for g in gates}
    new = {g: closure(after, g) for g in gates}
    removed_members = {(m.gate, i) for m in before.milestones.values()
                       for i in set(m.items) - set(after.milestones[after.milestone_gates[m.gate]].items)}
    removed_members.update((g, i) for g in delivery['convert_gates']
                           for i, kinds in before.edges.get(g, {}).items() if 'group implementation' in kinds
                           and i not in after.milestones[after.milestone_gates[g]].items)
    # Conversion can remove direct numeric-group obligations while the same task
    # remains reachable elsewhere; account for that explicit ownership decision.
    required = set(removed_members)
    for gate in gates:
        required.update((gate, i) for i in old[gate] - new[gate])
        required.update((gate, i) for i in set(before.edges[gate]) - set(after.edges[gate]))
    # A raw task dependency still proves implementation completion, but cannot
    # replace the transferred owner's acceptance in a consuming gate's scope.
    for gate, target in removed_members:
        owners = {after.milestones[n].gate for n in after.milestone_membership.get(target, ())}
        required.update((g, target) for g in gates if gate in old[g] and not owners.intersection(new[g] | {g}))
    decisions = {(row['gate'], row['prerequisite']): row for row in delivery['obligations']}
    missing = [dict(gate=g, prerequisite=i) for g, i in sorted(required - decisions.keys())]
    extra = [dict(gate=g, prerequisite=i) for g, i in sorted(decisions.keys() - required)]
    invalid, accounted = [], []
    for key in sorted(required & decisions.keys()):
        gate, target = key
        decision, problems = decisions[key], []
        dest = decision.get('destination')
        if dest is not None:
            owner = after.milestones.get(dest.get('milestone'))
            boundary = owner.gate if owner is not None else dest.get('gate')
            if not before.tasks[target].gate:
                if owner is None or target not in owner.items:
                    problems.append('ordinary obligations require their named destination milestone owner')
            elif boundary not in new or not ({i for i in old[target] if not before.tasks[i].gate} <= new[boundary]):
                problems.append('destination boundary does not retain the old implementation obligations')
            membership_transfer = key in removed_members or (
                'group implementation' in before.edges[gate].get(target, ()) and gate in delivery['convert_gates'])
            consumers = {g for g in gates if gate in old[g]}
            if not membership_transfer: consumers.add(gate)
            uncovered = sorted(g for g in consumers if boundary != g and boundary not in new[g] and
                               not ('withdrawal' in decisions.get((g, target), {})))
            if uncovered: problems.append('destination acceptance is absent from consuming gates: ' + ', '.join(uncovered))
        else:
            withdrawal = decision['withdrawal']
            if withdrawal['commitment']:
                if target not in leaving or after.tasks[target].disposition == 'planned':
                    problems.append('commitment withdrawal requires the explicit native planning companion')
            elif not before.tasks[target].gate and after.tasks[target].disposition == 'planned' and not after.milestone_membership.get(target):
                problems.append('scope withdrawal cannot leave planned implementation without a destination owner')
        if problems: invalid.append(dict(**decision, problems=problems))
        accounted.append(deepcopy(decision))
    # Retained direct endpoints whose automatic final-gate reason became explicit
    # are already named decisions; show them without asking for duplicate consent.
    explicit = [dict(gate=g, prerequisite=i) for g in gates for i, kinds in before.edges[g].items()
                if 'final group gate' in kinds and 'final group gate' not in after.edges[g].get(i, ()) and
                set(after.edges[g].get(i, ())).intersection({'requires', 'after'})]
    membership = {i: dict(before=sorted(before.milestone_membership.get(i, [])), after=sorted(after.milestone_membership.get(i, [])))
                  for i in after.tasks if set(before.milestone_membership.get(i, [])) != set(after.milestone_membership.get(i, []))}
    record = dict(version=1, milestones=dict(before=declarations(before), after=declarations(after)),
                gate_prerequisites={g: {side: {kind: list(t.tasks[g].metadata[kind]) for kind in ('requires', 'after')}
                                        for side, t in (('before', before), ('after', after))} for g in gates},
                ownership=membership, conversions=list(delivery['convert_gates']),
                obligations=accounted, missing_obligations=missing, unexpected_obligations=extra,
                invalid_obligations=invalid, decisions_valid=not (missing or extra or invalid),
                explicit_replacements=explicit,
                acceptance_closure={g: dict(before=sorted(old[g]), after=sorted(new[g]),
                    gates_before=sorted(i for i in old[g] if before.tasks[i].gate),
                    gates_after=sorted(i for i in new[g] if after.tasks[i].gate)) for g in gates},
                sequence_order={n: dict(before=list(s.items), after=list(after.sequences[n].items) if n in after.sequences else None)
                                for n, s in before.sequences.items()},
                holds={i: dict(before=deepcopy(v), after=deepcopy(after.state['deferrals'].get(i)))
                       for i, v in before.state['deferrals'].items()})
    require(version in (1, 2), 'unknown delivery record version', code='invalid_data')
    return record if version == 1 else changed_only(record, delivery)


def _sequence_references(prerequisites):
    """Sequences whose acceptance a retained prerequisite names; their order resolves it."""
    from .references import parse
    names = set()
    for row in prerequisites.values():
        for values in row['after'].values():
            for ref in values:
                parts = parse(ref) if isinstance(ref, str) else None
                if parts is not None and parts[0] == 'sequence' and parts[2] == 'acceptance':
                    names.add(parts[1])
    return names


def _kept_gates(record, delivery):
    closures, prerequisites = record['acceptance_closure'], record['gate_prerequisites']
    return ({g for g, pair in closures.items() if pair['before'] != pair['after'] or pair['gates_before'] != pair['gates_after']} |
            {g for g, pair in prerequisites.items() if pair['before'] != pair['after']} |
            set(delivery['gates']) | {row['gate'] for row in record['explicit_replacements']})


def changed_only(record, delivery):
    """Version 2: gates, sequence order and holds that changed, plus counts of the rest.

    A gate is kept when its acceptance closure or explicit prerequisites change,
    or the proposal or an explicit replacement names it. A sequence's order is
    kept when it changes or a kept prerequisite names its acceptance. Unchanged
    entries are implied by the captured generation the revision binds.
    """
    kept = _kept_gates(record, delivery)
    prerequisites = {g: pair for g, pair in record['gate_prerequisites'].items() if g in kept}
    referenced = _sequence_references(prerequisites)
    order = {n: pair for n, pair in record['sequence_order'].items() if pair['before'] != pair['after'] or n in referenced}
    holds = {i: pair for i, pair in record['holds'].items() if pair['before'] != pair['after']}
    return dict(record, version=2, gate_prerequisites=prerequisites,
                acceptance_closure={g: pair for g, pair in record['acceptance_closure'].items() if g in kept},
                sequence_order=order, holds=holds,
                unchanged=dict(gates=len(record['acceptance_closure']) - len(kept),
                               sequences=len(record['sequence_order']) - len(order),
                               holds=len(record['holds']) - len(holds)))


def validate_record(record, request, known):
    """Retained shape and authored bindings; recovery additionally recomputes it."""
    from .disposition_state import _ids
    fields = {'version', 'milestones', 'gate_prerequisites', 'ownership', 'conversions', 'obligations', 'missing_obligations',
              'unexpected_obligations', 'invalid_obligations', 'decisions_valid', 'explicit_replacements',
              'acceptance_closure', 'sequence_order', 'holds'}
    version = record.get('version') if isinstance(record, dict) else None
    require(type(version) is int and version in (1, 2) and set(record) == (fields | {'unchanged'} if version == 2 else fields) and
            record['decisions_valid'] is True and all(record[k] == [] for k in
            ('missing_obligations', 'unexpected_obligations', 'invalid_obligations')), 'invalid retained delivery decisions')
    require(record['obligations'] == request['obligations'] and record['conversions'] == request['convert_gates'],
            'delivery evidence differs from requested decisions')
    scopes = record['milestones']
    require(isinstance(scopes, dict) and set(scopes) == {'before', 'after'}, 'invalid retained delivery definitions')
    for values in scopes.values():
        require(isinstance(values, dict), 'invalid retained milestones')
        for name, row in values.items():
            require(isinstance(name, str) and re.fullmatch(SEQUENCE_ID, name) and isinstance(row, dict) and
                    set(row) == {'title', 'description', 'items', 'gate'} and isinstance(row['title'], str) and
                    isinstance(row['description'], str) and row['gate'] in known and row['gate'].startswith('G'),
                    'invalid retained milestone definition')
            _ids(row['items'], known, 'retained milestone members')
            require(row['items'] == sorted(row['items']) and not any(i.startswith('G') for i in row['items']),
                    'invalid retained implementation members')
    require(scopes['before'].keys() <= scopes['after'].keys(), 'delivery cannot erase milestone definitions')
    old_gates = {m['gate'] for m in scopes['before'].values()}
    new_gates = {m['gate'] for m in scopes['after'].values()}
    require(len(new_gates) == len(scopes['after']) and old_gates <= new_gates and
            sorted(new_gates - old_gates) == record['conversions'], 'retained conversion bindings differ')
    for name, fields in request['milestones'].items():
        require(name in scopes['after'] and all(scopes['after'][name][k] == v for k, v in fields.items()),
                'retained milestone differs from authored proposal')
    require(isinstance(record['acceptance_closure'], dict) and isinstance(record['gate_prerequisites'], dict) and
            record['acceptance_closure'].keys() == record['gate_prerequisites'].keys(), 'invalid retained gate subjects')
    for gate, pair in record['acceptance_closure'].items():
        require(gate in known and gate.startswith('G') and isinstance(pair, dict) and
                set(pair) == {'before', 'after', 'gates_before', 'gates_after'}, 'invalid retained acceptance closure')
        for values in pair.values(): _ids(values, known, 'acceptance closure')
        for side in ('before', 'after'):
            require(pair['gates_' + side] == sorted(i for i in pair[side] if i.startswith('G')) and
                    gate not in pair[side], 'retained acceptance closure differs from its gate closure')
        refs = record['gate_prerequisites'][gate]
        require(isinstance(refs, dict) and set(refs) == {'before', 'after'}, 'invalid retained gate prerequisites')
        for row in refs.values():
            require(isinstance(row, dict) and set(row) == {'requires', 'after'} and
                    all(isinstance(values, list) and all(isinstance(i, str) for i in values) for values in row.values()),
                    'invalid retained explicit prerequisites')
    for gate, fields in request['gates'].items():
        require(gate in record['gate_prerequisites'] and
                all(record['gate_prerequisites'][gate]['after'][k] == v for k, v in fields.items()),
                'retained prerequisite edit differs from authored intent')
    owners = {side: {i: [name for name, m in scopes[side].items() if i in m['items']] for i in known}
              for side in ('before', 'after')}
    require(record['ownership'] == {i: dict(before=owners['before'][i], after=owners['after'][i]) for i in known
                                   if owners['before'][i] != owners['after'][i]}, 'retained ownership changes differ')
    require(isinstance(record['sequence_order'], dict) and isinstance(record['holds'], dict) and
            isinstance(record['explicit_replacements'], list), 'invalid retained order, holds or replacements')
    for name, pair in record['sequence_order'].items():
        require(isinstance(name, str) and re.fullmatch(SEQUENCE_ID, name) and isinstance(pair, dict) and
                set(pair) == {'before', 'after'}, 'invalid retained sequence order')
        for values in pair.values(): _ids(values, known, 'retained sequence order')
    from .deferrals import validate_record as validate_hold
    for ident, pair in record['holds'].items():
        require(ident in known and isinstance(pair, dict) and set(pair) == {'before', 'after'}, 'invalid retained hold')
        validate_hold(ident, pair['before'], history=True, tagged=True)
        require(pair['after'] is None or pair['after'] == pair['before'], 'delivery cannot replace a retained hold')
    def retained_endpoint(reference, target):
        # Final-group replacements name concrete gate endpoints in the review.
        # Typed authoring retains its string, so resolve it from the captured
        # declarations/order, never today's possibly renamed containers.
        from .references import parse
        parts = parse(reference)
        if parts is None:
            return reference == target
        kind, name, boundary = parts
        if kind == 'task':
            return name == target
        if kind == 'milestone':
            return scopes['after'].get(name, {}).get('gate') == target
        if kind == 'sequence' and boundary == 'acceptance':
            items = record['sequence_order'].get(name, {}).get('after', [])
            return bool(items) and items[-1] == target
        # A declared release gate was already scoped before this operation;
        # it cannot be the legacy final-group edge being replaced here.
        return False
    for row in record['explicit_replacements']:
        require(isinstance(row, dict) and set(row) == {'gate', 'prerequisite'} and
                row['gate'] in record['gate_prerequisites'] and row['prerequisite'] in known and
                any(retained_endpoint(ref, row['prerequisite'])
                    for values in record['gate_prerequisites'][row['gate']]['after'].values() for ref in values),
                'invalid retained explicit replacement')
    if version == 2:
        unchanged = record['unchanged']
        require(isinstance(unchanged, dict) and set(unchanged) == {'gates', 'sequences', 'holds'} and
                all(type(v) is int and v >= 0 for v in unchanged.values()), 'invalid retained unchanged counts')
        require(set(record['acceptance_closure']) == _kept_gates(record, request) and
                set(record['sequence_order']) == {n for n, pair in record['sequence_order'].items() if pair['before'] != pair['after']} |
                (_sequence_references(record['gate_prerequisites']) & set(record['sequence_order'])) and
                all(pair['after'] is None for pair in record['holds'].values()),
                'version-2 delivery record retains unchanged entries')


def reorganize_milestones(root, request=None, *, request_file=None, expected_revision=None, dry_run=False):
    """Use the bounded native move adapter with its typed ``delivery`` extension."""
    from .moves import move_tasks
    return move_tasks(root, request, request_file=request_file, expected_revision=expected_revision,
                      dry_run=dry_run, _require_delivery=True)


FORECAST_LENGTH = 25


def _forecast_ids(tracker, length):
    """The next `length` recommended task IDs, or the reason none can be computed."""
    from .errors import TaskError
    try:
        units = tracker.plan(length)['forecast']
    except TaskError as error:
        return None, str(error)
    return [ident for unit in units for ident in unit['tasks']][:length], None


def impact_summary(before, after, proposal, *, length=FORECAST_LENGTH):
    """41.01: a compact digest of a reorganization preview; no new validation.

    Ownership and gate obligations restate the preview's own `delivery`
    fields, and the active-task entry restates `current_selection`, so the
    summary always agrees with the full preview. Blocking and forecasts compare
    the current tracker with the proposed, unpublished one.
    """
    review_row = proposal['delivery']
    # 01.19: a promotion or withdrawal and its placement publish together; show both.
    planning = [dict(task=ident, before=row['before'], after=row['after'])
                for ident, row in sorted(proposal['planning_changes'].items()) if row['changed']]
    placement = [dict(task=ident, before=row['before'] and row['before']['sequence'],
                      after=row['after'] and row['after']['sequence'])
                 for ident, row in sorted(proposal['memberships'].items()) if row['before'] != row['after']]
    ownership = [dict(task=ident, before=row['before'], after=row['after'])
                 for ident, row in sorted(review_row['ownership'].items())]
    obligations = []
    for gate, row in sorted(review_row['acceptance_closure'].items()):
        added = sorted(set(row['after']) - set(row['before']))
        removed = sorted(set(row['before']) - set(row['after']))
        if added or removed:
            obligations.append(dict(gate=gate, added=added, removed=removed))
    pending = [i for i, task in after.tasks.items() if not task.done and after.planned(i)
               and i in before.tasks and before.planned(i) and not before.tasks[i].done]
    blocked_before = {i for i in pending if before.blockers(before.tasks[i].key)}
    blocked_after = {i for i in pending if after.blockers(after.tasks[i].key)}
    selection = proposal['current_selection']
    current = selection['before']['task'] if selection['before'] else None
    forecast_before, before_reason = _forecast_ids(before, length)
    forecast_after, after_reason = _forecast_ids(after, length)
    forecast = dict(length=length, before=forecast_before, after=forecast_after,
                    unavailable=dict(before=before_reason, after=after_reason))
    if forecast_before is not None and forecast_after is not None:
        old, new = {t: n for n, t in enumerate(forecast_before)}, {t: n for n, t in enumerate(forecast_after)}
        forecast.update(added=[t for t in forecast_after if t not in old],
                        removed=[t for t in forecast_before if t not in new],
                        moved=[dict(task=t, before=old[t] + 1, after=new[t] + 1)
                               for t in forecast_after if t in old and old[t] != new[t]])
    return dict(
        planning_changes=planning, sequence_changes=placement,
        ownership_changes=ownership, gate_obligations=obligations,
        newly_blocked=[i for i in pending if i in blocked_after and i not in blocked_before],
        newly_unblocked=[i for i in pending if i in blocked_before and i not in blocked_after],
        reopened=list(proposal['required_actions']['reopen']),
        active_task=dict(task=current, kept=selection['after'] is not None, clear_required=selection['requires_clear'],
                         blocked_before=bool(selection['before_blockers']),
                         blocked_after=bool(selection['after_blockers']),
                         new_blockers=[row['task'] for row in selection['new_blockers']]),
        forecast=forecast, can_apply=proposal['can_apply'],
        notice='Summary of this preview; the full preview remains authoritative and nothing has been published.')


def summary_lines(summary):
    """Plain-text rendering of an impact summary for terminals."""
    lines = ['Reorganization impact summary (preview; nothing published):', '']
    if summary.get('planning_changes'):
        lines.append(f'Planning changes: {len(summary["planning_changes"])}')
        lines.extend(f'  {row["task"]}: {row["before"]} -> {row["after"]}' for row in summary['planning_changes'])
    if summary.get('sequence_changes'):
        lines.append(f'Sequence changes: {len(summary["sequence_changes"])}')
        lines.extend(f'  {row["task"]}: {row["before"] or "unsequenced"} -> {row["after"] or "unsequenced"}'
                     for row in summary['sequence_changes'])
    lines.append(f'Ownership changes: {len(summary["ownership_changes"])}')
    for row in summary['ownership_changes']:
        lines.append(f'  {row["task"]}: {", ".join(row["before"]) or "unowned"} -> {", ".join(row["after"]) or "unowned"}')
    lines.append(f'Gate obligation changes: {len(summary["gate_obligations"])}')
    for row in summary['gate_obligations']:
        parts = ([('+' + ', +'.join(row['added']))] if row['added'] else []) + \
                ([('-' + ', -'.join(row['removed']))] if row['removed'] else [])
        lines.append(f'  {row["gate"]}: {"; ".join(parts)}')
    lines.append('Newly blocked: ' + (', '.join(summary['newly_blocked']) or 'none'))
    lines.append('Newly unblocked: ' + (', '.join(summary['newly_unblocked']) or 'none'))
    if summary['reopened']:
        lines.append('Reopened by required corrections: ' + ', '.join(summary['reopened']))
    active = summary['active_task']
    if active['task'] is None:
        lines.append('Active task: none')
    else:
        state = 'cleared (required)' if active['clear_required'] else 'kept'
        blocked = 'blocked' if active['blocked_after'] else 'not blocked'
        lines.append(f'Active task: {active["task"]} — {state}; {blocked} after'
                     + (f'; new blockers: {", ".join(active["new_blockers"])}' if active['new_blockers'] else ''))
    forecast = summary['forecast']
    lines.append(f'Next {forecast["length"]} forecast:')
    for side in ('before', 'after'):
        if forecast[side] is None:
            lines.append(f'  {side}: unavailable ({forecast["unavailable"][side]})')
        else:
            lines.append(f'  {side}: ' + (' '.join(forecast[side]) or 'no planned work'))
    if 'added' in forecast:
        lines.append('  entering: ' + (', '.join(forecast['added']) or 'none'))
        lines.append('  leaving: ' + (', '.join(forecast['removed']) or 'none'))
        lines.append('  moved: ' + (', '.join(f'{m["task"]} {m["before"]}->{m["after"]}' for m in forecast['moved']) or 'none'))
    lines += ['', 'Can apply: ' + ('yes' if summary['can_apply'] else 'no; see the full preview for required decisions')]
    return lines
