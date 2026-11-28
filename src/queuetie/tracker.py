"""Validated task snapshots and advisory dependency/deferral planning."""
from __future__ import annotations
from copy import deepcopy
from datetime import date
from .progress import phased
from . import clock
from pathlib import Path
import re
from .catalogue import ID, read_tasks, structure_text
from .config import Config, read_policy
from .errors import TaskError, require
from .history import git, git_head, commit_id
from .state_storage import decode_state, expand_state
from .sequences import read_sequences, validate_sequences
from .deferrals import evaluated, mode, validate_record, validate_events

_UNSET = object()


def empty_state():
    return {'schema': 2, 'current': None, 'deferrals': {}, 'selections': []}


# Edge kinds derived from structure rather than written as a relationship:
# sequence order and legacy numeric group gates. Every other kind (requires,
# after, typed references, milestone gate membership, start barriers) is a
# declared relationship an author can change directly.
IMPLICIT_EDGE_KINDS = ('sequence ', 'group implementation', 'final group gate')


def explicit_edge(kinds):
    return any(not kind.startswith(IMPLICIT_EDGE_KINDS) for kind in kinds)


def _edge_text(edge):
    return f'{edge["task"]} --{", ".join(edge["kinds"])}--> {edge["prerequisite"]}'


def cycle_message(edges):
    """Describe a dependency cycle so the edge to change is easy to find (47.02).

    A loop of only explicit edges reads as before. Otherwise the explicit edges
    come first, then the whole loop from the first of them, with each run of
    consecutive implicit edges of the same kinds condensed into one clause.
    """
    explicit = [i for i, edge in enumerate(edges) if explicit_edge(edge['kinds'])]
    if len(explicit) == len(edges):
        return 'dependency cycle: ' + ' ; '.join(map(_edge_text, edges))
    start = explicit[0] if explicit else 0
    loop, clauses = edges[start:] + edges[:start], []
    i = 0
    while i < len(loop):
        j = i + 1
        if not explicit_edge(loop[i]['kinds']):
            while j < len(loop) and loop[j]['kinds'] == loop[i]['kinds']:
                j += 1
        if j - i == 1:
            clauses.append(_edge_text(loop[i]))
        else:
            kinds = loop[i]['kinds']
            label = kinds[0] + ' order' if len(kinds) == 1 and kinds[0].startswith('sequence ') else ', '.join(kinds)
            clauses.append(f'{loop[i]["task"]} to {loop[j - 1]["prerequisite"]} by {label} ({j - i} edges)')
        i = j
    full = f'full loop of {len(edges)} edges: ' + ' ; '.join(clauses)
    if not explicit:
        return f'dependency cycle: no explicit edge; {full}'
    named = ' ; '.join(_edge_text(edges[i]) for i in explicit)
    return f'dependency cycle: explicit edge{"s" if len(explicit) > 1 else ""} {named}; {full}'


class Tracker:
    @phased('validation')
    def __init__(self, root, *, include_optional=False, state=None, catalogue_text=None, config=None, policy=None, _allow_pending_removal=False, _allow_pending_completion=False, _allow_pending_lifecycle=False, _allow_pending_planning=False, _allow_pending_transfer=False, _allow_pending_claim=False, _skip_planning_history=False, _head=_UNSET, _today=_UNSET, _now=_UNSET, _settled=None, _captured=None, _previous=None, _decoded=None):
        self.root = Path(root).resolve()
        self._files = None
        # A validated tracker this one derives from: transfer events identical to
        # its validated history are not validated again (see validate_state).
        self._settled = _settled
        self._validated_transfers = None
        if all(value is None for value in (state, catalogue_text, config, policy)):
            from .snapshots import capture_project
            captured = _captured if _captured is not None else capture_project(self.root)
            require(captured.config.root == self.root, 'captured project belongs to another root')
            config, policy, _head = captured.config, captured.policy, captured.head
            if _today is _UNSET:
                _today = captured.today
            if _now is _UNSET:
                _now = captured.now
            self._files = dict(captured.files)
            require(self._files[config.tasks] is not None, f'{config.tasks}: missing catalogue; run queuetie init')
            require(self._files[config.state] is not None, f'{config.state}: missing task state; run queuetie init')
            catalogue_text = self._files[config.tasks].decode('utf-8')
            if _decoded is not None:
                require(_captured is not None and _decoded[0] == self._files[config.state],
                        'decoded state belongs to another captured generation')
                # A transient probe owns the newly decoded value; adopting it
                # avoids decoding the same captured bytes twice. All normal
                # state/catalogue validation below still applies.
                state = _decoded[1]
            elif (_previous is not None and _previous._files is not None
                    and _previous.root == self.root
                    and _previous._files.get(config.state) == self._files[config.state]):
                # The prior captured tracker already owns this exact state's
                # semantic value. Detach it before normal validation/settling;
                # never mutate the held generation or skip current validation.
                state = deepcopy(_previous.state)
            else:
                state = decode_state(self._files[config.state], str(config.state))
        self.today = clock.today_utc() if _today is _UNSET else _today
        self.now = clock.now_utc() if _now is _UNSET else _now
        from .claim_state import stamp
        stamp(self.now)
        require(type(self.today) is date, 'snapshot requires a UTC calendar date')
        self.config = config or Config.load(self.root)
        self.optional_policy, self.policy_bytes = read_policy(self.config) if policy is None else policy
        self.optional_groups = frozenset(self.optional_policy['optional_groups'])
        try:
            self.catalogue_text = ((self.config.tasks).read_bytes().decode('utf-8')
                                   if catalogue_text is None else catalogue_text)
        except (OSError, UnicodeError) as error:
            raise TaskError(f'TASKS.md: {error}') from error
        self.tasks = read_tasks(self.config.tasks, text=self.catalogue_text)
        from .hierarchy import index_parents
        self.parents, self.children, self.depths = index_parents(self.tasks)
        self.include_optional = include_optional
        path = self.config.state
        require(state is not None or path.exists(), f'{path.name} is missing; initialize it with queuetie init')
        self.state = decode_state(path.read_bytes(), str(path)) if state is None else expand_state(state)
        # Settled bulk attachments keep only their version-2 form; any write persists it.
        from .bulk_state import settle
        settle(self.state)
        self.validate_state()
        from .identities import alias_index
        self.aliases = alias_index([*self.tasks.values(), *self._archived_tasks.values()])
        require(not self.state.get('pending_claim') or _allow_pending_claim,
                'interrupted claim is pending; sync or retry the exact claim command', code='recovery_pending')
        require(not self.state.get('pending_completion') or _allow_pending_completion,
                'interrupted completion is pending; run queuetie sync or retry the same done command', code='recovery_pending')
        correction = self.state.get('pending_lifecycle')
        require(not correction or _allow_pending_lifecycle,
                'interrupted lifecycle operation is pending; run queuetie sync or retry the same command', code='recovery_pending')
        planning = self.state.get('pending_planning')
        require(not planning or _allow_pending_planning,
                'interrupted planning operation is pending; run queuetie sync or retry the exact request', code='recovery_pending')
        require(not self.state.get('pending_transfer') or _allow_pending_transfer,
                'interrupted sequence transfer is pending; run queuetie sync or retry the exact request',
                code='recovery_pending', details={'reason': 'recovery_pending'})
        pending = self.state.get('pending_removal')
        require(not pending or _allow_pending_removal,
                'interrupted removal is pending; run queuetie sync or retry the same remove command', code='recovery_pending')
        overlap = self.tasks.keys() & self.state.get('removed', {}).keys()
        require(not overlap or pending and overlap <= set(pending['tasks']) or
                correction and correction['event']['operation'] == 'restore' and overlap == {correction['event']['task']},
                f'retired task IDs reintroduced into the catalogue: {sorted(overlap)}')
        self.head = git_head(self.root) if _head is _UNSET else _head
        self.commit_distances = None
        self.done = {t.id for t in self.tasks.values() if t.done}
        self.units = {}
        for task in self.tasks.values():
            self.units.setdefault(task.key, []).append(task.id)
        self.sequences = read_sequences(self.catalogue_text)
        self.sequence_membership = validate_sequences(self.sequences, self.tasks)
        from .milestones import read_milestones, index_milestones
        self.milestones = read_milestones(self.catalogue_text)
        index_milestones(self)
        from .releases import read_releases, index_releases
        self.releases = read_releases(self.catalogue_text)
        index_releases(self)
        # TASKS owns commitment in every readable state schema.  Older files do
        # not acquire invented planning history, but their stored off-plan
        # definitions must never become delivery obligations or recommendations.
        from .disposition_transitions import planning_edges
        self.edges = planning_edges(self)
        self.validate_graph()
        # A newly added child cannot silently inherit an earlier gate pass.
        for task in self.tasks.values():
            if task.gate and task.done:
                missing = [x for x, kinds in self.edges[task.id].items()
                           if x not in self.done]
                require(not missing, f'{task.id}: completed gate has unfinished members {missing}; reopen the affected gate', code='unmet_prerequisites')
        if self.state['schema'] >= 8 and not _skip_planning_history and not planning and not self.state.get('pending_transfer'):
            from .disposition_state import validate_current
            validate_current(self)
        if not _skip_planning_history and not any(self.state.get('pending_'+n) for n in ('completion','planning','transfer','removal','lifecycle','claim')):
            from .claim_state import validate_current as validate_claims
            validate_claims(self)

    def resolve_id(self, ident):
        require(isinstance(ident, str), 'task identity must be a string', code='invalid_arguments')
        if re.fullmatch(ID, ident):
            return ident
        require(ident in self.aliases, f'unknown task or alias {ident}', code='unknown_identity')
        return self.aliases[ident]

    def resolve_reference(self, ident):
        # Preserve existing gate-group shorthand and unknown-reference diagnostics.
        from .references import normalize
        return normalize(ident, lambda value: self.aliases.get(value, value))

    @property
    def acceptance_gates(self):
        from .references import acceptance_gates
        return acceptance_gates(self)

    def reopen_impact(self, ident):
        from .impact import reopen_impact
        return reopen_impact(self, self.resolve_id(ident))

    def file_bytes(self, key):
        """Return captured input bytes; staged internal snapshots have no disk view."""
        require(self._files is not None, 'staged tracker has no published file snapshot')
        return self._files[self.config.path(key)]

    def validate_state(self):
        value = self.state
        require(isinstance(value, dict), 'invalid task state fields (expected schema 2 through 13)')
        schema = value.get('schema')
        require(type(schema) is int and schema in (2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13), 'unsupported task state schema')
        fields = {'schema', 'current', 'deferrals', 'selections'}
        if schema >= 3:
            fields |= {'removed', 'pending_removal'}
        if schema >= 4:
            fields |= {'completions', 'pending_completion'}
        if schema >= 5:
            fields |= {'lifecycle', 'pending_lifecycle'}
        if schema >= 6:
            fields |= {'deferral_events'}
        if schema >= 7:
            fields |= {'notes'}
        if schema >= 8:
            fields |= {'planning_events', 'pending_planning'}
        if schema >= 9:
            fields |= {'sequence_transfers', 'pending_transfer', 'sequence_epochs'}
        if schema >= 10:
            fields |= {'claims', 'claim_events', 'pending_claim'}
        if schema >= 11:
            fields |= {'scope_history'}
        if schema >= 12:
            fields |= {'baselines'}
        # The optional advisory scheduling window (44.02) is written only by a
        # project with a scheduling policy; its content never blocks a load.
        optional = {'scheduling'} if schema >= 4 else set()
        require(set(value) - optional == fields, 'invalid task state fields (expected schema 2 through 13)')
        removed = value.get('removed', {})
        require(isinstance(removed, dict), 'removed must be an object')
        self._archived_tasks = {}
        for ident, entry in removed.items():
            self._archived_tasks[ident] = self.validate_archive(ident, entry)
        pending = value.get('pending_removal')
        if pending is not None:
            from .removal_state import validate_receipt
            validate_receipt(pending, removed)
        require(isinstance(value['deferrals'], dict), 'deferrals must be an object')
        for ident, entry in value['deferrals'].items():
            require(ident in self.tasks, f'deferral references unknown task {ident}', code='unknown_identity')
            self.validate_deferral(ident, entry, history=True)
        require(value['current'] is None or isinstance(value['current'], dict) and bool(value['current']),
                'current must be null or a selection record')
        require(isinstance(value['selections'], list), 'selections must be a list')
        for selected in value['selections'] + ([value['current']] if value['current'] else []):
            require(isinstance(selected, dict) and set(selected) == {'task', 'reason', 'at_commit'},
                    'invalid selection record')
            require(isinstance(selected['task'], str) and
                    (selected['task'] in self.tasks or selected['task'] in removed),
                    'selection references missing task')
            require(isinstance(selected['reason'], str), 'invalid selection reason')
            require(selected['at_commit'] is None or commit_id(selected['at_commit']), 'invalid selection commit')

        require(value['current'] is None or value['current']['task'] in self.tasks,
                'current selection references missing task')

        if schema >= 4:
            from .completion_state import validate_completion_state
            validate_completion_state(value, set(self.tasks) | set(removed))

        if schema >= 5:
            from .lifecycle_state import validate_state
            validate_state(value, set(self.tasks) | set(removed), self.validate_archive)

        if schema >= 6:
            validate_events(value, set(self.tasks) | set(removed))

        if schema >= 7:
            from .notes import validate_note_state
            validate_note_state(value, set(self.tasks) | set(removed))

        if schema >= 8:
            from .disposition_state import validate_state
            validate_state(value, set(self.tasks) | set(removed))

        if schema >= 9:
            from .sequence_transfer_state import validate_state
            known = set(self.tasks) | set(removed)
            source = self._settled
            settled = source._validated_transfers if source is not None else None
            self._validated_transfers = validate_state(value, known, settled=settled)
        self._settled = None  # only this validation uses it; derived trackers name their own source
        if schema >= 10:
            from .claim_state import validate_state as validate_claims
            validate_claims(value, set(self.tasks) | set(removed))
        if schema >= 11:
            from .scope_history import validate_state as validate_scope_history
            validate_scope_history(value)
        if schema >= 12:
            from .baselines import validate_state as validate_baselines
            validate_baselines(value)

    def validate_archive(self, ident, entry):
        require(isinstance(ident, str) and re.fullmatch(ID, ident), 'invalid retired task ID')
        require(isinstance(entry, dict) and set(entry) ==
                {'title', 'complete', 'block', 'at_commit', 'removed_at', 'deferral'},
                f'{ident}: invalid removal archive fields')
        require(isinstance(entry['title'], str) and type(entry['complete']) is bool and
                isinstance(entry['block'], str), f'{ident}: invalid archived definition')
        archived = read_tasks(self.config.tasks, text=entry['block'])
        require(set(archived) == {ident} and archived[ident].title == entry['title'] and
                archived[ident].done == entry['complete'], f'{ident}: inconsistent archived definition')
        require(entry['at_commit'] is None or commit_id(entry['at_commit']), f'{ident}: invalid removal commit')
        require(isinstance(entry['removed_at'], str) and
                re.fullmatch(r'[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}\+00:00', entry['removed_at']),
                f'{ident}: invalid removal timestamp')
        if entry['deferral'] is not None:
            self.validate_deferral(ident, entry['deferral'], history=True)
        return archived[ident]

    def validate_deferral(self, ident, entry, *, history):
        validate_record(ident, entry, history=history, tagged=self.state['schema'] >= 6)

    def expand(self, reference):
        from .references import parse, binding
        if parse(reference):
            return binding(self, reference)['targets']
        if reference in self.tasks:
            return [reference]
        if re.fullmatch(r'G\d{2}', reference):
            ids = [x for x in self.tasks if x.startswith(reference + '.')]
            require(bool(ids), f'unknown gate group {reference}')
            return ids
        raise TaskError(f'unknown dependency {reference}')

    def add_edge(self, owner, target, kind):
        require(owner != target, f'{owner}: self dependency ({kind})')
        if self.tasks[owner].group not in self.optional_groups and self.tasks[target].group in self.optional_groups:
            raise TaskError(f'{owner}: required work cannot depend on optional {target}')
        self.edges[owner].setdefault(target, []).append(kind)

    def build_edges(self):
        """Build explicit/group edges through the same disposition-aware rules."""
        from .disposition_transitions import planning_edges
        self.edges = planning_edges(self, sequence_edges=False)

    def validate_graph(self):
        graph = {key: {} for key in self.units}
        for key, members in self.units.items():
            require(len({self.tasks[x].group for x in members}) == 1,
                    f'{key}: work unit must stay within one group')
            require(len({self.tasks[x].disposition for x in members}) == 1,
                    f'{key}: joint work-unit members have mixed planning dispositions')
            require(not (len(members) > 1 and any(self.tasks[x].gate for x in members)),
                    f'{key}: gate cannot be a joint implementation unit')
            for ident in members:
                for target, kinds in self.edges[ident].items():
                    other = self.tasks[target].key
                    if other == key:
                        require('after' not in kinds and not any(k.startswith('sequence ') for k in kinds),
                                f'{ident}: durable ordering inside joint unit conflicts with {target}', code='conflict')
                    else:
                        graph[key][other] = (ident, target, kinds)
        # An explicit DFS stack supports any finite catalogue that fits memory.
        # Keep discovery order and the original task/kind witnesses so a genuine
        # cycle remains an ordinary, actionable validation error.
        visited = set()
        active = {}
        for root in graph:
            if root in visited:
                continue
            chain = [root]
            active[root] = 0
            stack = [iter(graph[root])]
            while stack:
                other = next(stack[-1], None)
                if other is None:
                    visited.add(chain[-1])
                    del active[chain.pop()]
                    stack.pop()
                elif other in active:
                    cycle = chain[active[other]:] + [other]
                    edges = [dict(task=graph[source][target][0], prerequisite=graph[source][target][1],
                                  kinds=list(graph[source][target][2]))
                             for source, target in zip(cycle, cycle[1:])]
                    raise TaskError(cycle_message(edges), details={
                        'reason': 'dependency_cycle', 'cycle': edges,
                        'explicit_edges': [dict(edge, kinds=list(edge['kinds']))
                                           for edge in edges if explicit_edge(edge['kinds'])]})
                elif other not in visited:
                    active[other] = len(chain)
                    chain.append(other)
                    stack.append(iter(graph[other]))

    def enabled(self, ident):
        return self.include_optional or self.tasks[ident].group not in self.optional_groups

    def planned(self, ident):
        """Whether this live identity is committed, independent of optional policy."""
        return self.tasks[ident].disposition == 'planned'

    def pending_units(self, done=None):
        done = self.done if done is None else done
        return {key: [x for x in members if x not in done] for key, members in self.units.items()
                if self.planned(members[0]) and self.enabled(members[0]) and any(x not in done for x in members)}

    def blockers(self, key, done=None):
        done = self.done if done is None else done
        members = self.units[key]
        member_ids = set(members)
        result = {}
        for ident in members:
            if ident in done:
                continue
            for target, kinds in self.edges[ident].items():
                if target not in done and target not in member_ids:
                    result.setdefault(target, set()).update(kinds)
        return [{'task': key, 'kinds': sorted(kinds)} for key, kinds in
                sorted(result.items(), key=lambda pair: self.tasks[pair[0]].position)]

    def deferral(self, ident):
        ident = self.resolve_id(ident)
        entry = self.state['deferrals'].get(ident)
        if entry is None:
            return None
        if mode(entry) in ('indefinite', 'date'):
            return evaluated(ident, entry, today=self.today)
        if self.commit_distances is None:
            self.commit_distances = {oid: distance for distance, oid in enumerate(
                git(self.root, 'rev-list', '--first-parent', self.head).splitlines())} if self.head else {}
        # Rewritten or unavailable history resurfaces work, never restarts it.
        return evaluated(ident, entry, self.commit_distances.get(entry['at_commit']))

    def unit_deferrals(self, key, done=None):
        done = self.done if done is None else done
        return [entry for ident in self.units[key] if self.planned(ident) and ident not in done
                and (entry := self.deferral(ident)) is not None]

    def active(self):
        selected = self.state['current']
        if selected and self.planned(selected['task']) and selected['task'] not in self.done:
            return {**selected, 'source': 'selection', 'complete': False}
        return None

    def unit_model(self, key):
        """Inspect exact requests of all live members, without affecting scheduling."""
        from .model_units import unit_model
        return unit_model(self, key)

    def ready_units(self, exclude_models=()):
        from .milestones import require_ownership
        from .planning import _model_requests, excluded_model_units
        require_ownership(self)
        rows = []
        pending = self.pending_units()
        excluded = excluded_model_units(self, pending, _model_requests(exclude_models))
        for key, members in pending.items():
            if key not in excluded and not self.blockers(key):
                rows.append({'unit': key, 'tasks': members, 'deferrals': self.unit_deferrals(key),
                             'unit_model': self.unit_model(key)})
                from .claim_state import projection
                rows[-1].update(projection(self, members[0]))
        return rows

    def next_task(self, *, claimant=None):
        from .selection import next_task
        return next_task(self, claimant=claimant)

    def plan(self, count=None, policy=None, exclude_models=()):
        """Advisory forecast; `policy` previews another `[planning]` table read-only."""
        from .milestones import require_ownership
        require_ownership(self)
        from .planning import forecast
        return forecast(self, count, policy=policy, exclude_models=exclude_models)

    def _task_detail(self, ident):
        require(ident in self.tasks, f'unknown task {ident}', code='unknown_identity')
        from .disposition_inspection import inspection_planning
        from .inventory import eligibility_fields
        task = self.tasks[ident]
        result = {'task': ident, 'title': task.title, 'complete': task.done,
                'disposition': task.disposition,
                **inspection_planning(self, ident),
                'delivery_membership': self.delivery_membership(ident),
                'metadata': deepcopy(task.metadata),
                'enabled': self.enabled(ident), 'priority': task.metadata['priority'],
                'model_override': task.model_override, 'test_guidance': task.test_guidance,
                'parent': task.parent, 'children': list(self.children[ident]), 'depth': self.depths[ident],
                'unit': task.key, 'members': list(self.units[task.key]),
                'dependencies': [{'task': target, 'kinds': list(kinds), 'complete': target in self.done}
                                 for target, kinds in self.edges[ident].items()],
                'blockers': self.blockers(task.key),
                'deferrals': self.unit_deferrals(task.key)}
        result.update(eligibility_fields(self, ident, detail=result))
        from .claim_state import projection
        result.update(projection(self, ident))
        return result

    def delivery_membership(self, ident):
        """Detached effective delivery scope, independent of numeric organization.

        The small index belongs only to this captured snapshot. Cache bindings
        also tolerate internal staged clones replacing their task/sequence maps.
        No authority or derived data is written to task-state.json.
        """
        if ident not in self.tasks or not self.planned(ident):
            return {'group_gates': [], 'sequence': None}
        cached = getattr(self, '_inspection_delivery', None)
        if cached is None or cached[0] is not self.tasks or cached[1] is not self.sequences:
            groups, sequences = {}, {}
            for task in self.tasks.values():
                if task.gate:
                    groups.setdefault(task.group, []).append(task.id)
            for name, sequence in self.sequences.items():
                for position, task_id in enumerate(sequence.items):
                    sequences[task_id] = {'sequence': name, 'position': position}
            cached = self._inspection_delivery = (self.tasks, self.sequences, groups, sequences)
        task = self.tasks[ident]
        result = {'group_gates': [gate for gate in cached[2].get(task.group, ())
                                 if gate not in self.scoped_gates] if not task.gate else [],
                  'sequence': deepcopy(cached[3].get(ident))}
        if self.milestones or self.config.delivery['ownership'] != 'off':
            result.update(milestones=list(self.milestone_membership.get(ident, ())),
                          primary_owner=(self.milestone_membership.get(ident) or [None])[0]
                          if not task.done and not task.gate else None,
                          acceptance_milestone=self.milestone_gates.get(ident))
        if self.releases:
            result['acceptance_release'] = self.release_gates.get(ident)
        return result

    def milestone_status(self, ident=None, **filters):
        from .milestones import milestone_status
        return milestone_status(self, ident, **filters)

    def release_status(self, ident=None, **filters):
        from .delivery_reports import release_status
        return release_status(self, ident, **filters)

    def delivery_status(self, **filters):
        from .delivery_reports import delivery_status
        return delivery_status(self, **filters)

    def roadmap_status(self, **filters):
        """Release, milestone, member and gate roadmap over the existing reports (40.02)."""
        from .roadmap import roadmap_status
        return roadmap_status(self, **filters)

    def baseline_status(self, name=None, **options):
        """List review baselines, or compare one with current membership (38.03)."""
        from .baselines import baseline_status
        return baseline_status(self, name, **options)

    def scope_report(self, **options):
        """Scope changes, progress and daily series over recorded history (38.04)."""
        from .scope_reports import scope_report
        return scope_report(self, **options)

    def _task_context(self, ident):
        require(ident in self.tasks, f'unknown task {ident}', code='unknown_identity')
        from .disposition_inspection import inspection_planning
        from .inventory import item_record
        task = self.tasks[ident]
        detail = item_record(self, ident)
        members = [{**item_record(self, member), 'definition': self.tasks[member].body}
                   for member in self.units[task.key]]
        # Include the owning group's introduction, but do not recursively dump
        # prerequisite task bodies or every document those bodies reference.
        group = re.search(r'^## ' + task.group + r' — .*?(?=^<a id=|^## |\Z)',
                          structure_text(self.catalogue_text), re.M | re.S)
        context = self.catalogue_text[group.start():group.end()].rstrip() if group else ''
        documents = []
        for label, target in re.findall(r'(?<!!)\[([^\]\n]+)\]\((<[^>\n]+>|[^)\n]+)\)',
                                       context + '\n' + '\n'.join(m['definition'] for m in members)):
            link = {'label': label, 'target': target.strip().strip('<>')}
            if link not in documents:
                documents.append(link)
        sequence = self.sequences.get(self.sequence_membership.get(ident))
        epoch = None
        if sequence is not None:
            gate = self.tasks[sequence.items[-1]] if sequence.items and self.tasks[sequence.items[-1]].gate else None
            epoch = {'sequence': sequence.id, 'title': sequence.title, 'description': sequence.description,
                     'items': list(sequence.items), 'gate': None if gate is None else
                     {'task': gate.id, 'description': gate.description, 'closed': gate.done,
                      'disposition': gate.disposition, **inspection_planning(self, gate.id),
                      'model_override': gate.model_override}}
        return {**detail, 'task': ident, 'head': self.head, 'catalogue': str(self.config.tasks),
                'model_override': task.model_override, 'test_guidance': task.test_guidance,
                'parent': task.parent, 'children': list(self.children[ident]), 'depth': self.depths[ident],
                'sequence_context': epoch, 'unit_model': self.unit_model(task.key),
                'unit': task.key, 'members': members, 'group_context': context,
                'documents': documents, 'blockers': self.blockers(task.key),
                'deferrals': self.unit_deferrals(task.key), 'current': self.active()}

    def closing_gate(self, ident):
        """The final gate is the sole evidence-bearing closure identity."""
        require(ident in self.sequences, f'unknown sequence {ident}', code='unknown_identity')
        items = self.sequences[ident].items
        require(bool(items) and self.tasks[items[-1]].gate,
                f'{ident}: explicit closure requires a final gate task; add its acceptance contract and append it to the sequence',
                code='conflict')
        return items[-1]

    def sequence_status(self, ident=None):
        """Inspect named ordering, without modifying state or selecting any work."""
        if ident is None:
            return {'sequences': [self.sequence_status(key) for key in self.sequences]}
        from .disposition_inspection import inspection_planning
        from .inventory import count_dispositions
        require(ident in self.sequences, f'unknown sequence {ident}', code='unknown_identity')
        sequence = self.sequences[ident]
        members = [self.status(item) for item in sequence.items]
        pending = [member for member in members if not member['complete']]
        gate = sequence.items[-1] if sequence.items and self.tasks[sequence.items[-1]].gate else None
        closure = None if gate is None else {'gate': gate, 'closed': gate in self.done,
            'disposition': self.tasks[gate].disposition, **inspection_planning(self, gate),
            'ready': gate not in self.done and not self.blockers(self.tasks[gate].key),
            'history_task': gate}
        result = {'closure': closure, 'sequence': ident, 'title': sequence.title, 'description': sequence.description,
                'items': list(sequence.items), 'members': members,
                'total': len(members), 'done': len(members) - len(pending),
                'disposition_counts': count_dispositions(self.tasks[i] for i in sequence.items),
                'pending': len(pending), 'next': pending[0]['task'] if pending else None,
                'status': 'empty' if not members else pending[0]['status'] if pending else 'done'}
        if self.config.sequence_size['max_members'] is not None:
            from .sequence_size import diagnostic
            result['size_policy'] = diagnostic(self, ident)
        return result

    @phased('rendering')
    def markdown(self, count=None):
        from .rendering import render_todo
        return render_todo(self, count)

    def status(self, ident, *, context=False, history=False, dependencies=False):
        """Inspect a live or archived item, optionally including context or history."""
        require(sum(bool(v) for v in (context, history, dependencies)) <= 1,
                'choose one item view: context, history, or dependencies')
        ident = self.resolve_id(ident)
        if dependencies:
            from .dependencies import dependency_status
            return dependency_status(self, ident)
        if history:
            from .task_history import task_history
            return task_history(self, ident)
        from .container_context import annotate
        if context and ident not in self.state.get('removed', {}):
            return annotate(self, ident, self._task_context(ident))
        from .inventory import item_record
        result = item_record(self, ident)
        # Full membership belongs to an addressed unit report, not every row of
        # a paginated inventory or every nested context member. Archived items
        # have no complete live-unit snapshot to aggregate. Inherited container
        # descriptions (49.01) follow the same rule.
        result['unit_model'] = self.unit_model(self.tasks[ident].key) if ident in self.tasks else None
        return annotate(self, ident, result)

    def tree(self, root=None):
        from .hierarchy import tree_status
        return tree_status(self, root)

    def review(self, *, search=None, states=(), parents=(), groups=(), labels=(), label_mode='any',
               providers=(), has_model=None, min_priority=None, max_priority=None,
               sort='catalogue', limit=50, offset=0):
        """Page through live unplanned work without creating delivery obligations."""
        from .review import review_inventory
        return review_inventory(self, search=search, states=states, parents=parents,
                                groups=groups, labels=labels, label_mode=label_mode, providers=providers,
                                has_model=has_model, min_priority=min_priority,
                                max_priority=max_priority, sort=sort, limit=limit,
                                offset=offset)

    def rejected(self, *, search=None, states=(), parents=(), groups=(), labels=(), label_mode='any',
                 providers=(), has_model=None, min_priority=None, max_priority=None,
                 sort='catalogue', limit=50, offset=0, resolution=None):
        """Page through live rejected decisions; never review, delivery or archives."""
        from .rejections import rejected_register
        return rejected_register(self, search=search, states=states, parents=parents,
                                 groups=groups, labels=labels, label_mode=label_mode, providers=providers,
                                 has_model=has_model, min_priority=min_priority,
                                 max_priority=max_priority, sort=sort, limit=limit, offset=offset, resolution=resolution)

    def inventory(self, *, search=None, states=(), dispositions=(), parents=(), groups=(), labels=(), label_mode='any', providers=(), has_model=None, min_priority=None,
                  max_priority=None, sort='catalogue', limit=None, offset=0):
        """Inspect every live and archived identity without changing the forecast."""
        from .inventory import inventory
        return inventory(self, search=search, states=states, dispositions=dispositions, parents=parents,
                         groups=groups, labels=labels, label_mode=label_mode,
                         providers=providers, has_model=has_model,
                         min_priority=min_priority, max_priority=max_priority,
                         sort=sort, limit=limit, offset=offset)

    def label_status(self, *, scope='all', limit=None, offset=0, **filters):
        """Discover normalized used labels and overlapping current-state counts."""
        from .label_reports import label_status
        return label_status(self, scope=scope, limit=limit, offset=offset, **filters)
