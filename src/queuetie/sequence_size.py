"""Project sequence-size settings and side-effect-free diagnostic decisions.

30.01 defines the contract and read diagnostics. Mutation entrypoint admission
is integrated by 30.02; this evaluator itself never publishes a proposal.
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


def assess_change(before, after, *, kind='authoring'):
    """Evaluate final snapshots; callers retain all integrity/freshness checks.

    Only authoring growth above the cap can be refused. Read/completion/truthful
    correction/retained recovery remain available, even if unfinished count grows.
    A sequence absent before has count zero. Removed sequences need no admission.
    """
    require(isinstance(kind, str) and kind in KINDS,
            'invalid sequence-size assessment kind', code='invalid_arguments')
    settings = dict(after.config.sequence_size)
    rows = []
    if settings['max_members'] is not None:
        for ident in after.sequences:
            row = diagnostic(after, ident)
            previous = counts(before, ident, settings['basis'])['count']
            growth = row['count'] > previous
            refused = (kind == 'authoring' and settings['mode'] == 'enforce'
                       and row['over_limit'] and growth)
            rows.append(dict(row, before_count=previous, growth=growth, refused=refused))
    return {'policy': settings, 'kind': kind, 'sequences': rows,
            'can_apply': not any(row['refused'] for row in rows)}
