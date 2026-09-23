"""Independent helpers for model-annotated scheduling differential tests."""
from copy import deepcopy
import json
import re

from hardening_support import definition
from queuetie.catalogue import serialize_metadata


def model_definition(ident, pair=None, *, parent=None, aliases=(), **fields):
    text = definition(ident, **fields)
    match = re.search(r'<!-- task: (.*?) -->', text)
    metadata = json.loads(match[1])
    if pair is not None:
        metadata['model_override'] = deepcopy(pair)
    if parent is not None:
        metadata['parent'] = parent
    if aliases:
        metadata['aliases'] = list(aliases)
    return text[:match.start(1)] + serialize_metadata(metadata) + text[match.end(1):]


def scheduling_projection(value):
    """Remove ONLY new request-report fields; preserve all scheduler decisions.

    The frozen scan-based planner remains unchanged. Its original response and
    the optimized planner's response must agree after this additive projection.
    """
    if isinstance(value, dict):
        return {key: scheduling_projection(child) for key, child in value.items()
                if key not in {'unit_model', 'model_override'}}
    if isinstance(value, list):
        return [scheduling_projection(child) for child in value]
    return deepcopy(value)
