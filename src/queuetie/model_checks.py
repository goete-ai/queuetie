"""Explicit, complete model checks over a captured catalogue (16.04).

This is a consumer policy, never a graph constraint. Ordinary project checks do
not import this module. Unit-only checks have no provider dependencies; optional
interpretation reuses the read-only, command-scoped inspection boundary.
"""
from __future__ import annotations

from collections.abc import Iterator
import json
from typing import TYPE_CHECKING

from .errors import require
from .inventory import task_id_key

if TYPE_CHECKING:
    from .tracker import Tracker

MODEL_SCOPES = ('live', 'archived', 'all')
_RESOLUTIONS = ('not_applicable', 'valid', 'invalid', 'unvalidated', 'plugin_error')
_UNIT_STATES = ('delegate', 'uniform', 'mixed', 'conflict')


def validate_check_options(*, models: bool, strict_models: bool,
                           model_scope: str | None, single_model_units: bool) -> None:
    require(all(type(value) is bool for value in (models, strict_models, single_model_units)),
            'model check policies must be booleans', code='invalid_arguments')
    require(model_scope is None or type(model_scope) is str and model_scope in MODEL_SCOPES,
            'model scope must be live, archived, or all', code='invalid_arguments')
    require(model_scope is None or models or strict_models,
            '--model-scope requires --models or --strict-models', code='invalid_arguments')


def _task_rows(tracker: Tracker, scope: str) -> list[dict]:
    """Use validated definitions directly, not readiness, inventory pages or history.

    Live rows follow catalogue order. Removed rows follow removal time, with
    natural task-ID ties, matching the existing inventory's archive ordering.
    Archived completion is the state at removal, not a current live checkbox.
    """
    rows = []
    if scope != 'archived':
        for task in tracker.tasks.values():
            rows.append(dict(task=task.id, scope='live', complete=task.done,
                             archive=None, model_override=task.model_override))
    if scope != 'live':
        archives = tracker.state.get('removed', {})
        for ident in sorted(archives, key=lambda i: (archives[i]['removed_at'], task_id_key(i))):
            entry = archives[ident]
            rows.append(dict(task=ident, scope='archived', complete=entry['complete'],
                archive={key: entry[key] for key in ('removed_at', 'at_commit', 'complete')},
                model_override=tracker._archived_tasks[ident].model_override))
    return rows


def check_model_requests(tracker: Tracker, *, models: bool = False,
                         strict_models: bool = False, model_scope: str | None = None,
                         single_model_units: bool = False) -> dict:
    """Return all results and policy issues before the caller decides its exit code.

    --strict-models implies --models. An absent override is not_applicable and
    never fails strict checking. All optional/completed live items participate.
    Single-model policy always describes complete *live* units, independently of
    the selected request scope; archived definitions cannot reconstruct a coherent
    historical unit and are never merged with a live namesake or with each other.

    Issue counts represent request outcomes and unit violations, not individual
    provider diagnostics. All diagnostics (including warnings on valid outcomes)
    are retained verbatim and counted separately by severity. No write or retry is
    performed, and no interpretation becomes stored authority.
    """
    validate_check_options(models=models, strict_models=strict_models,
                           model_scope=model_scope, single_model_units=single_model_units)
    models = models or strict_models
    scope = model_scope or 'live'
    rows = _task_rows(tracker, scope) if models else []
    if models:
        from .model_inspection import resolve_model_report
        rows = resolve_model_report(tracker, rows)
    units = ([dict(unit=key, scope='live', unit_model=tracker.unit_model(key))
              for key in tracker.units] if single_model_units else [])
    counts = dict(tasks=len(rows), live_tasks=0, archived_tasks=0,
                  live_completed=0, archived_completed=0, overrides=0, distinct_requests=0,
                  resolutions={status: 0 for status in _RESOLUTIONS},
                  diagnostics={severity: 0 for severity in ('info', 'warning', 'error')},
                  units=len(units), unit_states={status: 0 for status in _UNIT_STATES},
                  errors=0, warnings=0)
    pairs = set()
    issues = []
    for row in rows:
        counts[row['scope'] + '_tasks'] += 1
        counts[row['scope'] + '_completed'] += int(row['complete'])
        raw = row['model_override']
        if raw is not None:
            counts['overrides'] += 1
            pairs.add((raw['provider'], raw['spec']))
        resolved = row['model_resolution']
        status = resolved['status']
        counts['resolutions'][status] += 1
        for diagnostic in resolved['diagnostics']:
            counts['diagnostics'][diagnostic['severity']] += 1
        if status in ('invalid', 'plugin_error', 'unvalidated'):
            severity = 'warning' if status == 'unvalidated' and not strict_models else 'error'
            issues.append(dict(code='model_' + status, severity=severity, scope=row['scope'],
                               task=row['task'], status=status, reason=resolved['reason']))
    counts['distinct_requests'] = len(pairs)
    for row in units:
        status = row['unit_model']['status']
        counts['unit_states'][status] += 1
        if status in ('mixed', 'conflict'):
            issues.append(dict(code='single_model_unit_' + status, severity='error',
                               scope='live', unit=row['unit'], status=status))
    for issue in issues:
        counts['errors' if issue['severity'] == 'error' else 'warnings'] += 1
    return dict(result='failed' if counts['errors'] else 'ok',
        scope=dict(tasks=scope if models else None, units='live' if single_model_units else None,
                   includes_completed=True, includes_optional=True,
                   interpretation='current_local' if models else None),
        policies=dict(models=models, strict_models=strict_models, single_model_units=single_model_units),
        counts=counts, tasks=rows, units=units, issues=issues)


def human_model_check(report: dict) -> Iterator[str]:
    """Complete terminal-safe output; JSON carries full host provenance too."""
    from .model_inspection import human_model_resolutions
    from .model_presentation import unit_model_text, model_text
    counts = report['counts']
    yield ('Model check: ' + report['result'] + '; task scope=' + str(report['scope']['tasks'])
           + '; unit scope=' + str(report['scope']['units']) + '.')
    yield '  Counts: ' + json.dumps(counts, ensure_ascii=True, sort_keys=True)
    for issue in report['issues']:
        yield '  Issue: ' + json.dumps(issue, ensure_ascii=True, sort_keys=True)
    for row in report['tasks']:
        yield ('Task ' + row['task'] + ' [' + row['scope'] + ', '
               + ('complete' if row['complete'] else 'pending') + ']:')
        yield from human_model_resolutions(row)
    for row in report['units']:
        yield 'Unit ' + row['unit'] + ' [live]: ' + unit_model_text(row['unit_model'])
        for member in row['unit_model']['members']:
            yield ('  Member ' + member['task'] + ' [' + ('complete' if member['complete'] else 'pending')
                   + ']: ' + model_text(member['model_override']))
