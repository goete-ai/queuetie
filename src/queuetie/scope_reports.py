"""Progress and scope-change reports over recorded scope history (38.04).

Everything here is a replay of recorded events from the observation start:
membership from scope events, completion from placed completion cycles and
lifecycle reopenings (restore returns the archived completion state),
disposition from placed planning decisions. Nothing before the observation is
reconstructed, and changes not yet recorded are counted, never folded in.
Tasks and gates are counted separately; overlapping scopes are reported
independently, and a combined total deduplicates identities.
"""
from __future__ import annotations

from datetime import date, datetime, timedelta, timezone

from .errors import require
from .scope_history import KINDS, _key, _restore, lineage, renamed

OVERLAP = ('Scopes overlap: a task can count in several scope rows. Do not sum rows; '
           'the combined total counts each identity once.')
MEASURES = ('added', 'removed', 'withdrawn', 'recommitted', 'completed', 'reopened')


class Replay:
    """Membership, disposition and completion at any history position."""

    def __init__(self, state):
        self.history = history = state['scope_history']
        self.events = history['events']
        start = history['start']
        self.membership = _restore(start['membership'])
        self.dispositions = dict(start['tasks']['dispositions'])
        self.done = set(start['tasks']['done'])
        self.done_at_start = set(start['tasks']['done'])
        self.position = 0
        self.planning = {e['operation_id']: e for e in state.get('planning_events', [])}
        self.lifecycle = {e['operation_id']: (i, e) for i, e in enumerate(state.get('lifecycle', []))
                          if e['operation_id'] is not None}
        self.lifecycle_list = state.get('lifecycle', [])

    def advance(self, position, interval=None):
        """Apply events up to `position`, collecting interval facts when asked."""
        while self.position < position:
            event = self.events[self.position]
            self.position += 1
            if event['change'] == 'renamed':
                # A native rename moves the scope; it adds and removes no member (47.04).
                self.membership = renamed(self.membership, event['renames'])
                continue
            if event['change'] != 'record':
                scope = (event['scope']['kind'], event['scope']['name'])
                member = event['commitment'] if scope[0] == 'release' else event['task']
                members = self.membership.setdefault(scope, {})
                if event['change'] == 'added':
                    members[_key(member)] = member
                else:
                    members.pop(_key(member), None)
                    if not members:
                        del self.membership[scope]
                if interval is not None:
                    interval['membership'].append(event)
                continue
            record = event['record']
            if record['ledger'] == 'completions':
                self.done.add(record['task'])
                if interval is not None:
                    interval['cycles'].append(record['task'])
            elif record['ledger'] == 'planning_events':
                row = self.planning[record['operation_id']]
                for ident, change in row['changes'].items():
                    if change['changed']:
                        before = self.dispositions.get(ident, 'planned')
                        self.dispositions[ident] = change['after']
                        if change['after'] == 'planned':
                            self.dispositions.pop(ident)
                        if interval is not None and (before == 'planned') != (change['after'] == 'planned'):
                            interval['withdrawn' if before == 'planned' else 'recommitted'].add(ident)
            elif record['ledger'] == 'lifecycle':
                index, row = self.lifecycle[record['operation_id']]
                if row['operation'] == 'reopen':
                    self.done.difference_update(row['tasks'])
                    if interval is not None:
                        interval['reopened'].update(row['tasks'])
                elif row['operation'] == 'restore':
                    for ident in row['tasks']:
                        archive = self._archive(ident, index)
                        if archive is not None:
                            (self.done.add if archive['complete'] else self.done.discard)(ident)

    def _archive(self, ident, before):
        # The latest removal of this identity before the restore holds its definition.
        rows = [e for e in self.lifecycle_list[:before] if e['operation'] == 'remove' and ident in e['tasks']]
        return rows[-1]['archives'].get(ident) if rows else None

    def members(self, scope):
        """Task identities of a scope; a release's are derived from its commitments."""
        if scope[0] != 'release':
            return set(self.membership.get(scope, {}).values())
        result = set()
        for row in self.membership.get(scope, {}).values():
            if 'task' in row:
                result.add(row['task'])
            else:
                result.update(self.membership.get(('milestone', row['milestone']), {}).values())
        return result

    def ends(self, members):
        committed = {i for i in members if self.dispositions.get(i, 'planned') == 'planned'}
        return dict(members=_split(members), committed=_split(committed), done=_split(committed & self.done))


def _split(ids, identities=None):
    ids = set(ids)
    gates = {i for i in ids if i.startswith('G')}
    result = dict(tasks=len(ids - gates), gates=len(gates))
    if identities is not None:
        limit = identities
        ordered = sorted(ids)
        result['identities'] = ordered[:limit]
        result['more'] = max(0, len(ordered) - limit)
    return result


def _parse_time(value):
    require(isinstance(value, str), 'time must be an ISO date or UTC time', code='invalid_arguments')
    try:
        if len(value) == 10:
            return datetime.combine(date.fromisoformat(value), datetime.min.time(), timezone.utc)
        parsed = datetime.fromisoformat(value.replace('Z', '+00:00'))
    except ValueError:
        parsed = None
    require(parsed is not None, f'invalid time {value!r}; use YYYY-MM-DD or an ISO time with offset',
            code='invalid_arguments')
    require(parsed.tzinfo is not None, 'time must include a UTC offset', code='invalid_arguments')
    return parsed.astimezone(timezone.utc)


def _at_time(history, value, label):
    moment = _parse_time(value)
    start = datetime.fromisoformat(history['start']['recorded_at'])
    require(moment >= start, f'{label} {value} precedes the observation start {history["start"]["recorded_at"]}; '
            'history before it is unknown', code='conflict',
            details={'reason': 'before_observation', 'observation_start': history['start']['recorded_at']})
    position = 0
    for event in history['events']:
        if datetime.fromisoformat(event['recorded_at']) <= moment:
            position = event['position']
    return position


def _endpoint(history, state, *, baseline=None, position=None, time=None, label):
    given = [x is not None for x in (baseline, position, time)]
    require(sum(given) <= 1, f'choose one {label} endpoint: a baseline, a position or a time', code='invalid_arguments')
    current = len(history['events'])
    if baseline is not None:
        row = next((r for r in state.get('baselines', []) if r['name'] == baseline), None)
        require(row is not None, f'unknown baseline {baseline}', code='unknown_identity', details={'name': baseline})
        return dict(position=row['position'], baseline=baseline)
    if position is not None:
        require(type(position) is int and 0 <= position <= current,
                f'{label} position must be 0 to {current}', code='invalid_arguments')
        return dict(position=position)
    if time is not None:
        return dict(position=_at_time(history, time, label), time=time)
    return None


def _scopes(replay_from, replay_to, labels, sequences, milestones, releases, project, origins=None):
    """Scopes by their names at the end of the interval.

    `origins` maps (kind, end name) to the name at the start for scopes renamed in
    between (47.04). A requested name means the scope that holds it at the end; a
    name that was renamed away and is not held at the end means its successor.
    """
    origins = origins or {}
    forward = {(kind, origin): (kind, end) for (kind, end), origin in origins.items()}
    chosen = ([('project', None)] if project else []) + [('label', n) for n in labels] + \
             [('sequence', n) for n in sequences] + [('milestone', n) for n in milestones] + \
             [('release', n) for n in releases]
    if chosen:
        return list(dict.fromkeys(s if s in origins or s in replay_to or s not in forward else forward[s]
                                  for s in chosen))
    every = set(replay_to) | {forward.get(s, s) for s in replay_from}
    return sorted(every, key=lambda s: (KINDS.index(s[0]), s[1] or ''))


def _origin(scope, origins):
    """The scope's identity at the start of the interval."""
    return (scope[0], origins[scope]) if scope in origins else scope


def _name(scope):
    return scope[0] if scope[1] is None else f'{scope[0]}:{scope[1]}'


def _strings(values, name):
    values = [] if values is None else values
    require(isinstance(values, (list, tuple)) and all(isinstance(v, str) and v for v in values),
            f'{name} must be a list of names', code='invalid_arguments')
    return list(values)


def scope_report(tracker, *, since=None, from_position=None, since_time=None, until=None,
                 until_position=None, until_time=None, history_id=None, labels=None, sequences=None,
                 milestones=None, releases=None, project=False, identities=False, member_limit=50,
                 series=False):
    """Report what changed in scopes between two history positions, and optional daily series.

    The interval starts at a baseline (`since`), a position or a time (default:
    the observation start) and ends at a baseline (`until`), position or time
    (default: the latest position). `history_id`, when given, must match.
    """
    for name, value in (('project', project), ('identities', identities), ('series', series)):
        require(type(value) is bool, f'{name} must be a boolean', code='invalid_arguments')
    require(type(member_limit) is int and 1 <= member_limit <= 1000, 'member_limit must be 1 to 1000',
            code='invalid_arguments')
    labels, sequences = _strings(labels, 'labels'), _strings(sequences, 'sequences')
    milestones, releases = _strings(milestones, 'milestones'), _strings(releases, 'releases')
    state = tracker.state
    history = state.get('scope_history')
    if history is None:
        return dict(history_id=None, observation=None,
                    notice='No scope history is recorded yet; it starts at the first membership change '
                           'or baseline. Nothing earlier is reported.')
    require(history_id is None or history_id == history['history_id'],
            'history_id belongs to a different scope history; positions are not comparable', code='conflict',
            details={'reason': 'history_mismatch', 'history_id': history['history_id']})
    start = _endpoint(history, state, baseline=since, position=from_position, time=since_time, label='since') or \
        dict(position=0, observation_start=True)
    end = _endpoint(history, state, baseline=until, position=until_position, time=until_time, label='until') or \
        dict(position=len(history['events']))
    require(start['position'] <= end['position'], 'the interval ends before it starts', code='invalid_arguments')
    first, last = Replay(state), Replay(state)
    first.advance(start['position'])
    last.advance(start['position'])
    interval = dict(membership=[], cycles=[], withdrawn=set(), recommitted=set(), reopened=set())
    last.advance(end['position'], interval)
    for side, replay in ((start, first), (end, last)):
        side['recorded_at'] = (history['events'][side['position'] - 1]['recorded_at'] if side['position']
                               else history['start']['recorded_at'])
    origins = lineage(history, start['position'], end['position'])
    scopes = _scopes(first.membership, last.membership, labels, sequences, milestones, releases, project, origins)
    limit = member_limit if identities else None
    rows = []
    for s in scopes:
        row = _measure(_name(s), first.members(_origin(s, origins)), last.members(s), first, last, interval, limit,
                       start['position'] == 0, causes=_causes(s, interval, origins))
        if s in origins:
            row['renamed_from'] = _name(_origin(s, origins))
        rows.append(row)
    from .scope_history import differences, tracker_membership, replay as replay_membership
    result = dict(history_id=history['history_id'],
                  observation=dict(position=0, recorded_at=history['start']['recorded_at'],
                                   head=history['start']['head']),
                  interval=dict(since=start, until=end, events=end['position'] - start['position']),
                  unrecorded_changes=len(differences(replay_membership(history), tracker_membership(tracker))),
                  scopes=rows)
    if len(rows) > 1:
        union_from = set().union(*(first.members(_origin(s, origins)) for s in scopes))
        union_to = set().union(*(last.members(s) for s in scopes))
        result['combined'] = _measure('combined', union_from, union_to, first, last, interval, limit,
                                      start['position'] == 0, causes={})
        result['notice'] = OVERLAP
    if series:
        chosen = scopes if (labels or sequences or milestones or releases or project) else [('project', None)]
        result['series'] = _series(state, history, chosen, until=end['position'])
    return result


def _causes(scope, interval, origins=None):
    names = {scope, _origin(scope, origins or {})}
    causes = {}
    for event in interval['membership']:
        kind = event['scope']['kind']
        if (kind, event['scope']['name']) in names or scope[0] == 'release' and kind in ('release', 'milestone'):
            member = event.get('task')
            if member is not None:
                causes[member] = event['cause']
            elif scope[0] == 'release':
                causes[_key(event['commitment'])] = event['cause']
    return causes


def _measure(name, before, after, first, last, interval, limit, from_observation, causes):
    union = before | after
    cycles = [t for t in interval['cycles'] if t in union]
    row = dict(scope=name, since=first.ends(before), until=last.ends(after))
    for measure, ids in (('added', after - before), ('removed', before - after),
                         ('withdrawn', interval['withdrawn'] & union),
                         ('recommitted', interval['recommitted'] & union),
                         ('completed', set(cycles)), ('reopened', interval['reopened'] & union)):
        row[measure] = _split(ids, limit)
        if limit is not None and measure in ('added', 'removed'):
            row[measure]['causes'] = {i: causes.get(i) for i in row[measure]['identities']}
    row['completed']['cycles'] = len(cycles)
    if from_observation:
        row['completed_before_observation'] = _split(before & first.done_at_start, limit)
    return row


def _series(state, history, scopes, *, until):
    """End-of-day committed and completed scope per UTC day from the observation start."""
    events = history['events'][:until]
    begin = datetime.fromisoformat(history['start']['recorded_at']).date()
    final = datetime.fromisoformat(events[-1]['recorded_at']).date() if events else begin
    final = max(final, begin)
    replay = Replay(state)
    points = {_name(s): [] for s in scopes}
    day, index = begin, 0
    while day <= final:
        while index < len(events) and datetime.fromisoformat(events[index]['recorded_at']).date() <= day:
            index += 1
        replay.advance(max(replay.position, index))
        then = lineage(history, replay.position, until)  # names at this point for scopes renamed later
        for scope in scopes:
            ends = replay.ends(replay.members(_origin(scope, then)))
            points[_name(scope)].append(dict(date=day.isoformat(), position=replay.position,
                                             committed=ends['committed'], done=ends['done']))
        day += timedelta(days=1)
    return dict(history_begins=begin.isoformat(), unit='UTC day',
                note='Days before the observation start are absent, not zero.',
                scopes=[dict(scope=name, points=rows) for name, rows in points.items()])


def human_lines(result):
    if result['history_id'] is None:
        return [result['notice']]
    interval = result['interval']
    def where(side):
        label = side.get('baseline') or ('observation start' if side['position'] == 0 else None)
        return f'position {side["position"]}' + (f' ({label})' if label else '') + f' at {side["recorded_at"]}'
    def count(value):
        return f'{value["tasks"]} tasks, {value["gates"]} gates'
    lines = [f'Since {where(interval["since"])} until {where(interval["until"])}; {interval["events"]} events.',
             f'History begins {result["observation"]["recorded_at"]}; nothing earlier is known.']
    if result['unrecorded_changes']:
        lines.append(f'{result["unrecorded_changes"]} current change(s) are not yet recorded; sync records them.')
    rows = result['scopes'] + ([result['combined']] if 'combined' in result else [])
    for row in rows:
        lines.append(f'{row["scope"]}: committed {count(row["since"]["committed"])} -> {count(row["until"]["committed"])}; '
                     f'done {count(row["since"]["done"])} -> {count(row["until"]["done"])}')
        for measure in ('added', 'removed', 'withdrawn', 'recommitted', 'completed', 'reopened'):
            value = row[measure]
            if value['tasks'] or value['gates']:
                extra = f' ({value["cycles"]} cycles)' if measure == 'completed' else ''
                names = (': ' + ', '.join(value['identities']) + (f' and {value["more"]} more' if value['more'] else '')
                         if 'identities' in value else '')
                lines.append(f'  {measure}: {count(value)}{extra}{names}')
        if 'completed_before_observation' in row and (row['completed_before_observation']['tasks'] or
                                                     row['completed_before_observation']['gates']):
            lines.append(f'  completed before observation: {count(row["completed_before_observation"])}')
    if 'notice' in result:
        lines.append(result['notice'])
    if 'series' in result:
        series = result['series']
        lines.append(f'Daily series from {series["history_begins"]} (UTC; earlier days are absent):')
        for row in series['scopes']:
            for point in row['points']:
                lines.append(f'  {row["scope"]} {point["date"]}: committed {count(point["committed"])}, '
                             f'done {count(point["done"])}')
    return lines
