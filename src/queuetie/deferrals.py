"""Deferral modes, retained scheduling history, and shared display semantics.

A commit lifetime is always explicit. Date waits use an explicit UTC day boundary;
indefinite waits have no expiry. Neither is converted to a synthetic commit count.
Historical untagged records retain their original fields and values and mean
commit-based waits, including when embedded in removal archives.
"""
from __future__ import annotations
from copy import deepcopy
from datetime import date, datetime, timezone
import re

from .errors import TaskError, require
from .history import commit_id


def mode(entry: dict) -> str:
    return entry.get('mode', 'commits')


def parse_until(value: str, *, code: str = 'invalid_data') -> date:
    """Only the canonical ASCII date form, not Python's week/basic-date variants."""
    require(isinstance(value, str) and re.fullmatch(r'[0-9]{4}-[0-9]{2}-[0-9]{2}', value),
            'until must be an ISO calendar date in YYYY-MM-DD form (UTC)', code=code)
    try:
        return date.fromisoformat(value)
    except ValueError as error:
        raise TaskError('until must be a real calendar date in YYYY-MM-DD form (UTC)', code=code) from error


def validate_record(ident: str, entry: dict, *, history: bool, tagged: bool) -> None:
    require(isinstance(entry, dict), f'{ident}: invalid deferral fields')
    kind = mode(entry)
    require(kind in ('indefinite', 'commits', 'date'), f'{ident}: invalid deferral mode')
    fields = {'reason', 'at_commit'} | ({'history'} if history else set())
    if 'mode' in entry:
        require(tagged, f'{ident}: tagged deferrals require task state schema 6')
        fields.add('mode')
    if kind == 'commits':
        fields.add('for_commits')
    elif kind == 'date':
        fields |= {'until', 'timezone'}
    require(set(entry) == fields, f'{ident}: invalid deferral fields')
    require(isinstance(entry['reason'], str) and entry['reason'].strip() and '\0' not in entry['reason'],
            f'{ident}: deferral needs a nonempty reason without NUL')
    require(commit_id(entry['at_commit']) or kind in ('indefinite', 'date') and entry['at_commit'] is None,
            f'{ident}: invalid deferral commit')
    if kind == 'commits':
        require(type(entry['for_commits']) is int and entry['for_commits'] > 0,
                f'{ident}: deferral lifetime must be positive')
    if kind == 'date':
        parse_until(entry['until'])
        require(entry['timezone'] == 'UTC', f'{ident}: date deferral timezone must be UTC')
    if history:
        require(isinstance(entry['history'], list), f'{ident}: invalid renewal history')
        for previous in entry['history']:
            validate_record(ident, previous, history=False, tagged=tagged)


def validate_events(state: dict, known: set[str]) -> None:
    events = state['deferral_events']
    require(isinstance(events, list), 'deferral_events must be a list')
    for event in events:
        require(isinstance(event, dict) and set(event) ==
                {'task', 'operation', 'recorded_at', 'head', 'record'}, 'invalid deferral event fields')
        ident = event['task']
        require(isinstance(ident, str) and ident in known, 'deferral event references unknown task', code='unknown_identity')
        require(event['operation'] in ('defer', 'undefer'), 'invalid deferral event operation')
        require(event['head'] is None or commit_id(event['head']), 'invalid deferral event commit')
        stamp = event['recorded_at']
        require(isinstance(stamp, str) and re.fullmatch(
            r'[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}\+00:00', stamp),
            'invalid deferral event timestamp')
        try:
            datetime.fromisoformat(stamp)
        except ValueError as error:
            raise TaskError('invalid deferral event timestamp') from error
        validate_record(ident, event['record'], history=True, tagged=True)
        if event['operation'] == 'defer':
            require(event['record']['at_commit'] == event['head'], 'inconsistent deferral event provenance')


def change(tracker, state: dict, journal, ident: str, *, reason: str, interval: int | None,
           until: str | None = None, cancel: bool = False) -> dict:
    """Produce one state publication containing the current record AND its history."""
    previous = state['deferrals'].get(ident)
    if cancel:
        require(previous is not None, f'{ident} has no deferral')
        record = deepcopy(previous)
    else:
        history = previous['history'] + [{k: v for k, v in previous.items() if k != 'history'}] if previous else []
        record = {'mode': 'date' if until is not None else 'indefinite' if interval is None else 'commits',
                  'reason': reason.strip(), 'at_commit': tracker.head, 'history': deepcopy(history)}
        if until is not None:
            record.update(until=until, timezone='UTC')
        if interval is not None:
            record['for_commits'] = interval
        # Exact retries at the same captured HEAD keep state/mtime/history intact.
        # A different HEAD for a commit lifetime really does renew its anchor.
        if previous is not None and {k: v for k, v in previous.items() if k != 'history'} == {
                k: v for k, v in record.items() if k != 'history'}:
            return state
    from .lifecycle_state import upgrade
    upgraded = upgrade(tracker, journal)
    # Keep any ordinary selection reconciliation performed by the caller.
    upgraded['current'] = deepcopy(state['current'])
    upgraded['schema'] = max(6, upgraded['schema'])
    upgraded.setdefault('deferral_events', [])
    if cancel:
        return cancel_current(upgraded, ident,
                              recorded_at=datetime.now(timezone.utc).isoformat(timespec='seconds'),
                              head=tracker.head)
    else:
        upgraded['deferrals'][ident] = record
    upgraded['deferral_events'].append({
        'task': ident, 'operation': 'undefer' if cancel else 'defer',
        'recorded_at': datetime.now(timezone.utc).isoformat(timespec='seconds'),
        'head': tracker.head, 'record': deepcopy(record)})
    return upgraded


def cancel_current(state: dict, ident: str, *, recorded_at: str, head: str | None) -> dict:
    """Cancel a named hold in an already upgraded coordinated proposal.

    The complete original record (including renewals) remains audit evidence.
    A caller supplies its captured operation time so recovery is deterministic.
    """
    require(state['schema'] >= 6, 'deferral cancellation requires upgraded state')
    require(ident in state['deferrals'], f'{ident} has no deferral')
    result = deepcopy(state)
    record = result['deferrals'].pop(ident)
    result['deferral_events'].append(dict(task=ident, operation='undefer',
                                        recorded_at=recorded_at, head=head, record=record))
    return result


def evaluated(ident: str, entry: dict, elapsed: int | None = None, *, today: date | None = None) -> dict:
    kind = mode(entry)
    commits = kind == 'commits'
    remaining = (max(0, entry['for_commits'] - elapsed) if elapsed is not None else 0) if commits else None
    result = {'task': ident, 'mode': kind, 'reason': entry['reason'], 'at_commit': entry['at_commit'],
              'for_commits': entry.get('for_commits'), 'elapsed_commits': elapsed if commits else None,
              'remaining_commits': remaining,
              'state': 'deferred' if kind == 'indefinite' or remaining else 'reconsider now',
              'history_note': None if not commits or elapsed is not None else
                  'Recorded commit is not on the current first-parent history; reconsider this deferral.',
              'renewals': len(entry['history'])}
    if kind == 'date':
        # The owner supplies its captured day. Never read a fresh clock per task,
        # forecast iteration, status formatter or hypothetical completion.
        require(type(today) is date, 'date deferral evaluation requires a captured UTC day')
        days = max(0, (parse_until(entry['until']) - today).days)
        result.update(until=entry['until'], timezone='UTC', evaluated_on=today.isoformat(),
                      remaining_days=days, state='deferred' if days else 'reconsider now')
    return result


def _outstanding(entries: list[dict]) -> list[dict]:
    return [entry for entry in entries if entry['state'] == 'deferred']


def remaining_for_unit(entries: list[dict]) -> int | None:
    """A commit count exists only when every outstanding wait is commit-based."""
    outstanding = _outstanding(entries) or entries
    if any(entry['remaining_commits'] is None for entry in outstanding):
        return None
    return max((entry['remaining_commits'] for entry in outstanding), default=0)


def expiry_order(entry: dict) -> tuple[int, int, int]:
    """Group incomparable clocks, never estimate how many commits fit in a day.

    Reconsider-now records sort first; then commit-only, date-only, mixed finite,
    and any indefinite wait. Within a group compare its actual known lifetime.
    """
    entries = _outstanding(entry['deferrals'] if 'deferrals' in entry else [entry])
    kinds = {item['mode'] for item in entries}
    if not entries:
        return 0, 0, 0
    if 'indefinite' in kinds:
        return 4, 0, 0
    commits = max((item['remaining_commits'] for item in entries if item['mode'] == 'commits'), default=0)
    days = max((item['remaining_days'] for item in entries if item['mode'] == 'date'), default=0)
    if kinds == {'commits'}:
        return 1, commits, 0
    if kinds == {'date'}:
        return 2, days, 0
    return 3, days, commits


def record_label(entry: dict) -> str:
    """Historical lifetime, without presenting a past record as a current wait."""
    kind = mode(entry)
    if kind == 'date':
        return f"until {entry['until']} at 00:00 UTC"
    if kind == 'indefinite':
        return 'until explicitly undeferred'
    return f"{entry['for_commits']} commits"


def wait_label(entry: dict) -> str:
    if 'deferrals' in entry:
        entries = _outstanding(entry['deferrals'])
        if not entries:
            return 'reconsider now'
        # A unit with mixed clocks is a conjunction, not one guessed expiry.
        labels = []
        for kind in ('commits', 'date', 'indefinite'):
            members = [item for item in entries if item['mode'] == kind]
            if members:
                latest = max(members, key=lambda item: item.get('remaining_days') or item['remaining_commits'] or 0)
                labels.append(wait_label(latest))
        return ' and '.join(labels)
    if entry.get('mode') == 'date':
        label = record_label(entry)
        return label if entry['state'] == 'deferred' else f"reconsider now ({entry['until']} at 00:00 UTC reached)"
    remaining = entry['remaining_commits']
    if remaining is None:
        return 'until explicitly undeferred'
    return f'{remaining} commits remaining' if remaining else 'reconsider now'


def retained_history(tracker, ident: str) -> list[dict]:
    """A separate ordered scheduling history, not a guessed lifecycle chronology."""
    return [dict(operation=event['operation'], recorded_at=event['recorded_at'],
                 head=event['head'], mode=mode(event['record']), record=deepcopy(event['record']))
            for event in tracker.state.get('deferral_events', []) if event['task'] == ident]
