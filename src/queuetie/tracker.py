"""Validated task snapshots and advisory dependency/deferral planning."""
from __future__ import annotations
from copy import deepcopy
from pathlib import Path
import re
from .catalogue import ID, read_tasks
from .config import Config, read_policy
from .errors import TaskError, require
from .history import git, git_head, commit_id
from .storage import read_json, decode_json, optional_bytes
from .sequences import read_sequences, validate_sequences

DEFAULT_DEFERRAL_COMMITS = 5
_UNSET = object()


def empty_state():
    return {'schema': 2, 'current': None, 'deferrals': {}, 'selections': []}


class Tracker:
    def __init__(self, root, *, include_optional=False, state=None, catalogue_text=None, config=None, policy=None, _allow_pending_removal=False, _allow_pending_completion=False, _allow_pending_lifecycle=False, _head=_UNSET):
        self.root = Path(root).resolve()
        self._files = None
        if all(value is None for value in (state, catalogue_text, config, policy)):
            from .snapshots import capture_project
            captured = capture_project(self.root)
            config, policy, _head = captured.config, captured.policy, captured.head
            self._files = dict(captured.files)
            require(self._files[config.tasks] is not None, f'{config.tasks}: missing catalogue; run queuetie init')
            require(self._files[config.state] is not None, f'{config.state}: missing task state; run queuetie init')
            catalogue_text = self._files[config.tasks].decode('utf-8')
            state = decode_json(self._files[config.state], str(config.state))
        self.config = config or Config.load(self.root)
        self.optional_policy, self.policy_bytes = read_policy(self.config) if policy is None else policy
        self.optional_groups = frozenset(self.optional_policy['optional_groups'])
        try:
            self.catalogue_text = ((self.config.tasks).read_bytes().decode('utf-8')
                                   if catalogue_text is None else catalogue_text)
        except (OSError, UnicodeError) as error:
            raise TaskError(f'TASKS.md: {error}') from error
        self.tasks = read_tasks(self.config.tasks, text=self.catalogue_text)
        self.include_optional = include_optional
        path = self.config.state
        require(state is not None or path.exists(), f'{path.name} is missing; initialize it with queuetie init')
        self.state = read_json(path) if state is None else state
        self.validate_state()
        require(not self.state.get('pending_completion') or _allow_pending_completion,
                'interrupted completion is pending; run queuetie sync or retry the same done command')
        correction = self.state.get('pending_lifecycle')
        require(not correction or _allow_pending_lifecycle,
                'interrupted lifecycle operation is pending; run queuetie sync or retry the same command')
        pending = self.state.get('pending_removal')
        require(not pending or _allow_pending_removal,
                'interrupted removal is pending; run queuetie sync or retry the same remove command')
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
        self.edges = {ident: {} for ident in self.tasks}
        self.build_edges()
        for sequence in self.sequences.values():
            for earlier, later in zip(sequence.items, sequence.items[1:]):
                self.add_edge(later, earlier, 'sequence ' + sequence.id)
        self.validate_graph()
        # A newly added child cannot silently inherit an earlier gate pass.
        for task in self.tasks.values():
            if task.gate and task.done:
                missing = [x for x, kinds in self.edges[task.id].items()
                           if x not in self.done]
                require(not missing, f'{task.id}: completed gate has unfinished members {missing}; reopen the affected gate')

    def reopen_impact(self, ident):
        from .impact import reopen_impact
        return reopen_impact(self, ident)

    def file_bytes(self, key):
        """Return captured input bytes; staged internal snapshots have no disk view."""
        require(self._files is not None, 'staged tracker has no published file snapshot')
        return self._files[self.config.path(key)]

    def validate_state(self):
        value = self.state
        require(isinstance(value, dict), 'invalid task state fields (expected schema 2, 3, 4 or 5)')
        schema = value.get('schema')
        require(type(schema) is int and schema in (2, 3, 4, 5), 'unsupported task state schema')
        fields = {'schema', 'current', 'deferrals', 'selections'}
        if schema >= 3:
            fields |= {'removed', 'pending_removal'}
        if schema >= 4:
            fields |= {'completions', 'pending_completion'}
        if schema == 5:
            fields |= {'lifecycle', 'pending_lifecycle'}
        require(set(value) == fields, 'invalid task state fields (expected schema 2, 3, 4 or 5)')
        removed = value.get('removed', {})
        require(isinstance(removed, dict), 'removed must be an object')
        for ident, entry in removed.items():
            self.validate_archive(ident, entry)
        pending = value.get('pending_removal')
        require(pending is None or isinstance(pending, dict) and set(pending) ==
                {'tasks', 'before_sha256', 'after_sha256'}, 'invalid pending removal receipt')
        if pending is not None:
            ids = pending['tasks']
            require(isinstance(ids, list) and bool(ids) and
                    all(isinstance(i, str) and i in removed for i in ids) and len(set(ids)) == len(ids),
                    'invalid pending removal tasks')
            for field in ('before_sha256', 'after_sha256'):
                require(isinstance(pending[field], str) and re.fullmatch(r'[0-9a-f]{64}', pending[field]),
                        'invalid pending removal catalogue hash')
        require(isinstance(value['deferrals'], dict), 'deferrals must be an object')
        for ident, entry in value['deferrals'].items():
            require(ident in self.tasks, f'deferral references unknown task {ident}')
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

        if schema == 5:
            from .lifecycle_state import validate_state
            validate_state(value, set(self.tasks) | set(removed), self.validate_archive)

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

    def validate_deferral(self, ident, entry, *, history):
        fields = {'reason', 'at_commit', 'for_commits'} | ({'history'} if history else set())
        require(isinstance(entry, dict) and set(entry) == fields, f'{ident}: invalid deferral fields')
        require(isinstance(entry['reason'], str) and entry['reason'].strip(), f'{ident}: deferral needs a reason')
        require(commit_id(entry['at_commit']), f'{ident}: invalid deferral commit')
        require(type(entry['for_commits']) is int and entry['for_commits'] > 0,
                f'{ident}: deferral lifetime must be positive')
        if history:
            require(isinstance(entry['history'], list), f'{ident}: invalid renewal history')
            for old in entry['history']:
                self.validate_deferral(ident, old, history=False)

    def expand(self, reference):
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
        for task in self.tasks.values():
            for kind in ('requires', 'after'):
                for reference in task.metadata[kind]:
                    for target in self.expand(reference):
                        self.add_edge(task.id, target, kind)
            if task.gate:
                for member in self.tasks.values():
                    if member.group == task.group and not member.gate:
                        self.add_edge(task.id, member.id, 'group implementation')
                gates = [x for x in self.tasks.values() if x.group == task.group and x.gate]
                if task.id == gates[-1].id:
                    for earlier in gates[:-1]:
                        self.add_edge(task.id, earlier.id, 'final group gate')

    def validate_graph(self):
        graph = {key: {} for key in self.units}
        for key, members in self.units.items():
            require(len({self.tasks[x].group for x in members}) == 1,
                    f'{key}: work unit must stay within one group')
            require(not (len(members) > 1 and any(self.tasks[x].gate for x in members)),
                    f'{key}: gate cannot be a joint implementation unit')
            for ident in members:
                for target, kinds in self.edges[ident].items():
                    other = self.tasks[target].key
                    if other == key:
                        require('after' not in kinds and not any(k.startswith('sequence ') for k in kinds),
                                f'{ident}: durable ordering inside joint unit conflicts with {target}')
                    else:
                        graph[key][other] = (ident, target, kinds)
        visiting, visited, chain = set(), set(), []
        def visit(key):
            if key in visiting:
                start = chain.index(key)
                cycle = chain[start:] + [key]
                details = []
                for source, target in zip(cycle, cycle[1:]):
                    left, right, kinds = graph[source][target]
                    details.append(f'{left} --{", ".join(kinds)}--> {right}')
                raise TaskError('dependency cycle: ' + ' ; '.join(details))
            if key in visited:
                return
            visiting.add(key); chain.append(key)
            for other in graph[key]:
                visit(other)
            chain.pop(); visiting.remove(key); visited.add(key)
        for key in graph:
            visit(key)

    def enabled(self, ident):
        return self.include_optional or self.tasks[ident].group not in self.optional_groups

    def pending_units(self, done=None):
        done = self.done if done is None else done
        return {key: [x for x in members if x not in done] for key, members in self.units.items()
                if self.enabled(members[0]) and any(x not in done for x in members)}

    def blockers(self, key, done=None):
        done = self.done if done is None else done
        members = self.units[key]
        result = {}
        for ident in members:
            if ident in done:
                continue
            for target, kinds in self.edges[ident].items():
                if target not in done and target not in members:
                    result.setdefault(target, set()).update(kinds)
        return [{'task': key, 'kinds': sorted(kinds)} for key, kinds in
                sorted(result.items(), key=lambda pair: self.tasks[pair[0]].position)]

    def deferral(self, ident):
        entry = self.state['deferrals'].get(ident)
        if entry is None:
            return None
        if self.commit_distances is None:
            self.commit_distances = {oid: distance for distance, oid in enumerate(
                git(self.root, 'rev-list', '--first-parent', self.head).splitlines())} if self.head else {}
        elapsed = self.commit_distances.get(entry['at_commit'])
        # Rewritten or unavailable history must resurface work, not restart its timer.
        remaining = max(0, entry['for_commits'] - elapsed) if elapsed is not None else 0
        return {'task': ident, 'reason': entry['reason'], 'at_commit': entry['at_commit'],
                'for_commits': entry['for_commits'], 'elapsed_commits': elapsed,
                'remaining_commits': remaining, 'state': 'deferred' if remaining else 'reconsider now',
                'history_note': None if elapsed is not None else
                'Recorded commit is not on the current first-parent history; reconsider this deferral.',
                'renewals': len(entry['history'])}

    def unit_deferrals(self, key, done=None):
        done = self.done if done is None else done
        return [entry for ident in self.units[key] if ident not in done
                and (entry := self.deferral(ident)) is not None]

    def active(self):
        selected = self.state['current']
        if selected and selected['task'] not in self.done:
            return {**selected, 'source': 'selection', 'complete': False}
        return None

    def ready_units(self):
        rows = []
        for key, members in self.pending_units().items():
            if not self.blockers(key):
                rows.append({'unit': key, 'tasks': members, 'deferrals': self.unit_deferrals(key)})
        return rows

    def plan(self, count=10):
        require(type(count) is int and count > 0, 'next count must be positive')
        done = set(self.done); entries = []; remaining = ''
        current = self.active(); active_key = self.tasks[current['task']].key if current else None
        original_ready = {row['unit'] for row in self.ready_units()
                          if not any(x['state'] == 'deferred' for x in row['deferrals'])}
        for _ in range(count):
            pending = self.pending_units(done)
            if not pending:
                remaining = 'complete'; break
            ready = [key for key in pending if not self.blockers(key, done)]
            eligible = [key for key in ready if not any(d['state'] == 'deferred'
                        for d in self.unit_deferrals(key, done))]
            # An already-running task continues; a new temporary deferral cannot abandon it.
            if active_key in ready and active_key not in eligible:
                eligible.append(active_key)
            if not eligible:
                remaining = 'all ready work deferred' if ready else 'unmet prerequisites'
                break
            def rank(key):
                members = pending[key]
                expired = any(d['state'] == 'reconsider now' for d in self.unit_deferrals(key, done))
                return (key != active_key, not expired,
                        min(self.tasks[x].metadata['priority'] for x in members),
                        min(self.tasks[x].position for x in members))
            key = min(eligible, key=rank); members = pending[key]
            entries.append({'unit': key, 'tasks': members,
                            'titles': [self.tasks[x].title for x in members],
                            'ready_now': key in original_ready,
                            'fallback': False, 'blockers': self.blockers(key),
                            'deferrals': self.unit_deferrals(key, done),
                            'priority': min(self.tasks[x].metadata['priority'] for x in members)})
            done.update(members)
        if not remaining:
            remaining = 'more work' if self.pending_units(done) else 'complete'
        # Forecasting a task's completion cannot predict a Git commit. If the
        # non-deferred forecast is short, show deferred alternatives for review,
        # without virtually completing them or unlocking their dependants.
        if len(entries) < count:
            candidates = []
            for key, members in self.pending_units(done).items():
                deferrals = self.unit_deferrals(key, done)
                if not any(d['state'] == 'deferred' for d in deferrals):
                    continue
                candidates.append({'unit': key, 'tasks': members,
                                   'titles': [self.tasks[x].title for x in members],
                                   'ready_now': False, 'fallback': True,
                                   'blockers': self.blockers(key), 'deferrals': deferrals,
                                   'remaining_commits': max(d['remaining_commits'] for d in deferrals),
                                   'priority': min(self.tasks[x].metadata['priority'] for x in members)})
            candidates.sort(key=lambda row: (row['remaining_commits'], row['priority'],
                                             min(self.tasks[x].position for x in row['tasks'])))
            entries.extend(candidates[:count - len(entries)])
        deferred = []
        for task in self.tasks.values():
            entry = self.deferral(task.id)
            if entry and not task.done and self.enabled(task.id):
                deferred.append({**entry, 'blockers': self.blockers(task.key)})
        deferred.sort(key=lambda row: (row['remaining_commits'], self.tasks[row['task']].position))
        pending_tasks = sum(len(x) for x in self.pending_units().values())
        total_pending_tasks = len(self.tasks) - len(self.done)
        queue_status = ('active' if current else 'ready' if original_ready else
                        'ineligible' if pending_tasks else 'drained')
        return {'current': current, 'head': self.head,
                'pending_tasks': pending_tasks, 'total_pending_tasks': total_pending_tasks,
                'optional_excluded_pending': total_pending_tasks - pending_tasks,
                'optional_policy': deepcopy(self.optional_policy), 'queue_status': queue_status,
                'forecast': entries, 'deferred': deferred, 'ready': self.ready_units(),
                'after_forecast': remaining, 'advisory': True,
                'optional_included': self.include_optional}

    def _task_detail(self, ident):
        require(ident in self.tasks, f'unknown task {ident}')
        task = self.tasks[ident]
        return {'task': ident, 'title': task.title, 'complete': task.done,
                'enabled': self.enabled(ident), 'priority': task.metadata['priority'],
                'unit': task.key, 'members': self.units[task.key],
                'dependencies': [{'task': target, 'kinds': kinds, 'complete': target in self.done}
                                 for target, kinds in self.edges[ident].items()],
                'blockers': self.blockers(task.key),
                'deferrals': self.unit_deferrals(task.key)}

    def _task_context(self, ident):
        require(ident in self.tasks, f'unknown task {ident}')
        task = self.tasks[ident]
        members = [{**self._task_detail(member), 'definition': self.tasks[member].body}
                   for member in self.units[task.key]]
        # Include the owning group's introduction, but do not recursively dump
        # prerequisite task bodies or every document those bodies reference.
        group = re.search(r'^## ' + task.group + r' — .*?(?=^<a id=|^## |\Z)',
                          self.catalogue_text, re.M | re.S)
        context = group[0].rstrip() if group else ''
        documents = []
        for label, target in re.findall(r'(?<!!)\[([^\]\n]+)\]\((<[^>\n]+>|[^)\n]+)\)',
                                       context + '\n' + '\n'.join(m['definition'] for m in members)):
            link = {'label': label, 'target': target.strip().strip('<>')}
            if link not in documents:
                documents.append(link)
        return {'task': ident, 'head': self.head, 'catalogue': str(self.config.tasks),
                'unit': task.key, 'members': members, 'group_context': context,
                'documents': documents, 'blockers': self.blockers(task.key),
                'deferrals': self.unit_deferrals(task.key), 'current': self.active()}

    def sequence_status(self, ident=None):
        """Inspect named ordering, without modifying state or selecting any work."""
        if ident is None:
            return {'sequences': [self.sequence_status(key) for key in self.sequences]}
        require(ident in self.sequences, f'unknown sequence {ident}')
        sequence = self.sequences[ident]
        members = [self.status(item) for item in sequence.items]
        pending = [member for member in members if not member['complete']]
        return {'sequence': ident, 'title': sequence.title, 'description': sequence.description,
                'items': list(sequence.items), 'members': members,
                'total': len(members), 'done': len(members) - len(pending),
                'pending': len(pending), 'next': pending[0]['task'] if pending else None,
                'status': 'empty' if not members else pending[0]['status'] if pending else 'done'}

    def markdown(self, count=10):
        from .rendering import render_todo
        return render_todo(self, count)

    def status(self, ident, *, context=False, history=False):
        """Inspect a live or archived item, optionally including context or history."""
        require(not (context and history), 'choose context or history, not both')
        if history:
            from .task_history import task_history
            return task_history(self, ident)
        if ident in self.state.get('removed', {}):
            entry = self.state['removed'][ident]
            return {'task': ident, 'title': entry['title'], 'status': 'removed',
                    'complete': entry['complete'], 'removed_at': entry['removed_at'],
                    'at_commit': entry['at_commit'], 'definition': entry['block'],
                    'deferral': deepcopy(entry['deferral']),
                    'selections': [deepcopy(s) for s in self.state['selections'] if s['task'] == ident],
                    'catalogue': str(self.config.tasks), 'head': self.head}
        if context:
            return self._task_context(ident)
        detail = self._task_detail(ident)
        task = self.tasks[ident]
        current = self.active()
        active = bool(current and self.tasks[current['task']].key == task.key)
        deferred = any(d['state'] == 'deferred' for d in detail['deferrals'])
        label = ('done' if task.done else 'excluded' if not detail['enabled'] else
                 'blocked' if detail['blockers'] else 'active' if active else
                 'deferred' if deferred else 'ready')
        return {**detail, 'status': label, 'active': active, 'deferred': deferred,
                'selectable': not task.done and detail['enabled'] and not detail['blockers'] and not deferred,
                'description': task.description, 'metadata': deepcopy(task.metadata),
                'sequence': self.sequence_membership.get(ident),
                'catalogue': str(self.config.tasks), 'head': self.head}
