"""Read-only, exact model-request summaries over complete live work units.

These are request descriptions, never scheduling constraints or provider results.
Only the structural parser validates pairs; this module deliberately has no
provider, configuration, inheritance, deferral or execution dependencies.
"""
from __future__ import annotations

from collections.abc import Iterable, Mapping
from typing import TYPE_CHECKING

from .errors import require

if TYPE_CHECKING:
    from .tracker import Tracker


def summarize_model_requests(overrides: Iterable[Mapping[str, str] | None]) -> dict:
    """Summarize already validated requests without normalizing or mutating them.

    Consume any iterable once, using constant auxiliary space. A nonempty input
    is required: an absent *member request* is delegation; an absent unit is not.
    A uniform pair is a new object, not an alias of one of the supplied pairs.
    """
    seen = False
    delegates = False
    first = None
    conflict = False
    for value in overrides:
        seen = True
        if value is None:
            delegates = True
        else:
            pair = (value['provider'], value['spec'])
            if first is None:
                first = pair
            elif pair != first:
                conflict = True
    require(seen, 'a model work unit must have at least one member', code='invalid_arguments')
    status = ('delegate' if first is None else 'conflict' if conflict else
              'mixed' if delegates else 'uniform')
    request = None if status != 'uniform' else {'provider': first[0], 'spec': first[1]}
    return {'status': status, 'model_override': request}


def unit_model(tracker: Tracker, key: str) -> dict:
    """Return a detached report in catalogue order, including completed members.

    Never use pending_units(), inventory filters or the forecast's hypothetical
    completions here. Each result describes the complete captured live unit.
    """
    require(key in tracker.units, f'unknown work unit {key}', code='unknown_identity')
    members = [{'task': ident, 'complete': tracker.tasks[ident].done,
                'model_override': tracker.tasks[ident].model_override}
               for ident in tracker.units[key]]
    return {**summarize_model_requests(row['model_override'] for row in members),
            'members': members}
