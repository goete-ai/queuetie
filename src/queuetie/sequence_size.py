"""Project sequence-size settings and side-effect-free diagnostic decisions.

Native authoring checks one final proposal; recovery retains its original input
bindings. These helpers never publish a proposal or replace integrity checks.
"""
from __future__ import annotations
import json
from .errors import require

DEFAULTS = {'max_members': None, 'basis': 'unfinished', 'mode': 'warn'}
KINDS = frozenset({'authoring', 'read', 'completion', 'correction', 'recovery'})


def validate_settings(value):
    require(isinstance(value, dict) and set(value) <= set(DEFAULTS),
            'sequence_size: expected a table with max_members, basis and mode')
    settings = {**DEFAULTS, **value}
    maximum = settings['max_members']
    require(maximum is None or type(maximum) is int and maximum > 0,
            'sequence_size.max_members must be a positive integer')
    require(isinstance(settings['basis'], str) and settings['basis'] in {'unfinished', 'total'},
            'sequence_size.basis must be unfinished or total')
    require(isinstance(settings['mode'], str) and settings['mode'] in {'warn', 'enforce'},
            'sequence_size.mode must be warn or enforce')
    return settings


def settings_toml(settings):
    if settings == DEFAULTS:
        return ''
    return '\n[sequence_size]\n' + ''.join(
        f'{key} = {json.dumps(value)}\n' for key, value in settings.items() if value is not None)


def counts(tracker, ident, basis):
    items = tracker.sequences[ident].items if ident in tracker.sequences else ()
    total = len(items)
    unfinished = sum(not tracker.tasks[item].done for item in items)
    return {'total': total, 'unfinished': unfinished,
            'count': unfinished if basis == 'unfinished' else total}


def diagnostic(tracker, ident):
    """Report current live membership, including every gate and completed ID."""
    settings = tracker.config.sequence_size
    values = counts(tracker, ident, settings['basis'])
    maximum = settings['max_members']
    excess = 0 if maximum is None else max(0, values['count'] - maximum)
    return {'sequence': ident, **settings, **values,
            'over_limit': bool(excess), 'excess': excess}


def warnings(tracker):
    if tracker.config.sequence_size['max_members'] is None:
        return []
    rows = [diagnostic(tracker, ident) for ident in tracker.sequences]
    return [dict(code='sequence-size', **row,
                 message=f"Sequence {row['sequence']} has {row['count']} {row['basis']} members "
                         f"(maximum {row['max_members']}; mode {row['mode']}).")
            for row in rows if row['over_limit']]


def assess_change(before, after, *, kind='authoring', reopened=()):
    """Evaluate final snapshots; callers retain all integrity/freshness checks.

    Only authoring growth above the cap can be refused. Read/completion/truthful
    correction/retained recovery remain available, even if unfinished count grows.
    A sequence absent before has count zero. Removed sequences need no admission.
    """
    require(isinstance(kind, str) and kind in KINDS,
            'invalid sequence-size assessment kind', code='invalid_arguments')
    settings = dict(after.config.sequence_size)
    reopened = set(reopened)
    require(reopened <= before.done, 'sequence-size corrections must name previously completed tasks',
            code='invalid_arguments')
    rows = []
    if settings['max_members'] is not None:
        for ident in after.sequences:
            row = diagnostic(after, ident)
            previous = counts(before, ident, settings['basis'])['count']
            corrections = (sum(item in reopened for item in before.sequences[ident].items)
                           if settings['basis'] == 'unfinished' and ident in before.sequences else 0)
            growth = row['count'] > previous
            refused = (kind == 'authoring' and settings['mode'] == 'enforce'
                       and row['over_limit'] and row['count'] > previous + corrections)
            row.update(before_count=previous, growth=growth, refused=refused)
            if corrections:
                row.update(correction_count=corrections, admission_before_count=previous + corrections)
            rows.append(row)
    return {'policy': settings, 'kind': kind, 'sequences': rows,
            'can_apply': not any(row['refused'] for row in rows)}


def annotate(tracker, report):
    """Attach detached current/projected diagnostics without changing defaults."""
    if tracker.config.sequence_size['max_members'] is not None:
        from copy import deepcopy
        assessment = getattr(tracker, '_sequence_size', None)
        report.setdefault('sequence_size', deepcopy(assessment if assessment is not None else
                                                   assess_change(tracker, tracker, kind='read')))
        if 'warnings' not in report:
            report['warnings'] = warnings(tracker)
    return report


def review(before, after, *, kind='authoring', reopened=()):
    assessment = assess_change(before, after, kind=kind, reopened=reopened)
    after._sequence_size = assessment
    return assessment


def require_admission(assessment):
    violations = [row for row in assessment['sequences'] if row['refused']]
    message = '; '.join(f"{row['sequence']}: {row['count']} {row['basis']} members exceeds maximum "
                        f"{row['max_members']} (before {row.get('admission_before_count', row['before_count'])})"
                        for row in violations)
    require(assessment['can_apply'], 'sequence size policy refuses authoring growth: ' + message,
            code='conflict', details={'reason': 'sequence_size_exceeded', 'publication': 'not-started',
                                      'sequence_size': assessment})


def admit(before, after):
    require_admission(review(before, after))
