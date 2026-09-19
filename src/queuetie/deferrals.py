"""Deferral modes, retained scheduling history, and shared display semantics.

A commit lifetime is always explicit. Indefinite waits have no synthetic expiry
or commit count. Historical untagged records retain their original fields and values and
mean commit-based waits, including when embedded in removal archives.
"""
from __future__ import annotations
from copy import deepcopy
from datetime import datetime, timezone
import re

from .errors import TaskError, require
from .history import commit_id


def mode(entry: dict) -> str:
    return entry.get('mode', 'commits')


def validate_record(ident: str, entry: dict, *, history: bool, tagged: bool) -> None:
    require(isinstance(entry, dict), f'{ident}: invalid deferral fields')
    kind = mode(entry)
    require(kind in ('indefinite', 'commits'), f'{ident}: invalid deferral mode')
    fields = {'reason', 'at_commit'} | ({'history'} if history else set())
    if 'mode' in entry:
        require(tagged, f'{ident}: tagged deferrals require task state schema 6')
        fields.add('mode')
    if kind == 'commits':
        fields.add('for_commits')
    require(set(entry) == fields, f'{ident}: invalid deferral fields')
    require(isinstance(entry['reason'], str) and entry['reason'].strip() and '\0' not in entry['reason'],
            f'{ident}: deferral needs a nonempty reason without NUL')
    require(commit_id(entry['at_commit']) or kind == 'indefinite' and entry['at_commit'] is None,
            f'{ident}: invalid deferral commit')
    if kind == 'commits':
        require(type(entry['for_commits']) is int and entry['for_commits'] > 0,
                f'{ident}: deferral lifetime must be positive')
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
           cancel: bool = False) -> dict:
    """Produce one state publication containing the current record AND its history."""
    previous = state['deferrals'].get(ident)
    if cancel:
        require(previous is not None, f'{ident} has no deferral')
        record = deepcopy(previous)
    else:
        history = previous['history'] + [{k: v for k, v in previous.items() if k != 'history'}] if previous else []
        record = {'mode': 'indefinite' if interval is None else 'commits',
                  'reason': reason.strip(), 'at_commit': tracker.head, 'history': deepcopy(history)}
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
    upgraded['schema'] = 6
    upgraded.setdefault('deferral_events', [])
    if cancel:
        del upgraded['deferrals'][ident]
    else:
        upgraded['deferrals'][ident] = record
    upgraded['deferral_events'].append({
        'task': ident, 'operation': 'undefer' if cancel else 'defer',
        'recorded_at': datetime.now(timezone.utc).isoformat(timespec='seconds'),
        'head': tracker.head, 'record': deepcopy(record)})
    return upgraded


def evaluated(ident: str, entry: dict, elapsed: int | None = None) -> dict:
    kind = mode(entry)
    indefinite = kind == 'indefinite'
    remaining = None if indefinite else max(0, entry['for_commits'] - elapsed) if elapsed is not None else 0
    return {'task': ident, 'mode': kind, 'reason': entry['reason'], 'at_commit': entry['at_commit'],
            'for_commits': entry.get('for_commits'), 'elapsed_commits': None if indefinite else elapsed,
            'remaining_commits': remaining,
            'state': 'deferred' if indefinite or remaining else 'reconsider now',
            'history_note': None if indefinite or elapsed is not None else
                'Recorded commit is not on the current first-parent history; reconsider this deferral.',
            'renewals': len(entry['history'])}


def remaining_for_unit(entries: list[dict]) -> int | None:
    """Every outstanding member must be eligible; a manual wait has no expiry."""
    if any(entry['remaining_commits'] is None for entry in entries):
        return None
    return max(entry['remaining_commits'] for entry in entries)


def expiry_order(entry: dict) -> tuple[bool, int]:
    remaining = entry['remaining_commits']
    return remaining is None, remaining or 0


def wait_label(entry: dict) -> str:
    remaining = entry['remaining_commits']
    if remaining is None:
        return 'until explicitly undeferred'
    return f'{remaining} commits remaining' if remaining else 'reconsider now'


def retained_history(tracker, ident: str) -> list[dict]:
    """A separate ordered scheduling history, not a guessed lifecycle chronology."""
    return [dict(operation=event['operation'], recorded_at=event['recorded_at'],
                 head=event['head'], mode=mode(event['record']), record=deepcopy(event['record']))
            for event in tracker.state.get('deferral_events', []) if event['task'] == ident]
