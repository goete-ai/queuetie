"""Opt-in decoration of captured task reports with local model interpretations.

The tracker/planner finishes first. Only explicit raw requests already present
in its output are interpreted: no ID expansion, inherited requests, scheduling,
publication, credential discovery or implicit fallback. Normal CLI operations
never import this module, and reports containing only absent requests never
import provider services. Interpretations are transient observations, not task
metadata, historical execution evidence or permission to execute a model.
"""
from __future__ import annotations

from collections.abc import Iterator
from copy import deepcopy
from typing import TYPE_CHECKING
import json

from .errors import require
from .model_presentation import model_text

if TYPE_CHECKING:
    from .tracker import Tracker

_UNIT_STATES = frozenset({'delegate', 'uniform', 'mixed', 'conflict'})


def _request_path(path) -> str:
    """Materialize a linked path only for a displayed request row."""
    parts = []
    while path is not None:
        path, component = path
        parts.append(component)
    return 'data' + ''.join(reversed(parts))


def _request_rows(report: dict | list, *, paths: bool = True) -> Iterator[tuple[dict, str, bool]]:
    """Walk original report containers in order, never provider result data.

    An iterator frontier retains O(depth) state, not every sibling/path in a
    large inventory. Linked path components avoid copying every ancestor prefix;
    decoration disables paths entirely, while human output pays for the paths it
    actually emits. Native metadata is not a second inspection target. A unit's
    absent aggregate request is not a delegating task: mixed/conflicting units
    have no selected aggregate, but their complete member rows still do.
    """
    stack = [(iter(((None, report),)), None)]
    while stack:
        children, parent = stack[-1]
        try:
            component, node = next(children)
        except StopIteration:
            stack.pop()
            continue
        path = (parent, component) if paths and component is not None else None
        if type(node) is dict:
            if 'model_override' in node:
                aggregate = (type(node.get('status')) is str and node['status'] in _UNIT_STATES
                             and type(node.get('members')) is list)
                yield node, _request_path(path) if paths else '', aggregate
            # Build the iterator after yielding: the consumer may add this
            # row's model_resolution, which must remain outside the traversal.
            children = ((('.' + key) if paths else None, value) for key, value in node.items()
                        if key not in {'model_override', 'model_resolution', 'metadata'}
                        and type(value) in (dict, list))
        elif type(node) is list:
            children = ((('[' + str(index) + ']') if paths else None, value)
                        for index, value in enumerate(node) if type(value) in (dict, list))
        else:
            continue
        stack.append((children, path))


def _absent() -> dict:
    # Same contract as ModelResolution, without optional provider imports/I/O.
    return dict(status='not_applicable', reason='no_override', validation_scope='local',
                plugin=None, description_schema=None, description=None,
                diagnostics=[], provenance=None)


def _setup_failure(request: dict, reason: str, code: str, stage: str, *, prior: dict | None = None) -> dict:
    from .provider_api import Diagnostic
    from .provider_results import ModelResolution
    from .provider_resolution import _finish
    from .provider_contract import PluginIdentity
    plugin = None
    if prior is not None and prior['plugin'] is not None:
        identity = prior['plugin']
        plugin = PluginIdentity(identity['api_version'], identity['provider'],
                                identity['version'], prior['description_schema'])
    value = ModelResolution(model_override=request, status='plugin_error', reason=reason, plugin=plugin,
        diagnostics=(Diagnostic(code, 'Model inspection could not use the captured ' + stage + '.'),))
    provenance = deepcopy(prior['provenance']) if prior is not None and prior['provenance'] is not None else dict(
        schema_version=1, execution_requested=False)
    provenance['failure'] = dict(stage=stage, code=code)
    # Preserve actual worker observations after a late failure; never claim that
    # execution did not happen simply because its interpretation was discarded.
    return _finish(value, provenance).to_dict()['model_resolution']


def resolve_model_report(tracker: Tracker, report: dict | list) -> dict | list:
    """Return a detached, enriched dict/list, without changing the captured tracker.

    The CLI calls this only for --resolve-model, after filtering/pagination and
    the original recommendation/selection. All raw fields keep their exact values.
    Displayed request records get model_resolution; native metadata copies do not; non-uniform unit aggregates get
    null instead of a fabricated common interpretation. Unit members (including
    completed members) are handled independently. Historical raw requests are
    interpreted now, never substituted with a live definition's request.

    One bounded invocation serves the entire report. It still checks freshness
    on cache hits. Configuration/authority setup failures become typed data for
    explicit requests, just like worker failures. Structural tracker failures
    happen before this function. Interrupts propagate; selecting a task earlier
    in the command is not rolled back by an interrupted inspection.
    """
    require(type(report) in (dict, list), 'model inspection requires a task report', code='invalid_arguments')
    result = deepcopy(report)
    requests = []
    for row, _, aggregate in _request_rows(result, paths=False):
        raw = row['model_override']
        if aggregate and row['status'] != 'uniform':
            row['model_resolution'] = None
        elif raw is None:
            row['model_resolution'] = _absent()
        else:
            requests.append(row)
    if not requests:
        return result

    # Capture optional services only when the requested output contains an
    # actual model choice. The winning authoring policy is irrelevant to reads.
    from .provider_configuration import capture_provider_configuration
    from .provider_trust import UserTrustStore
    _resolve_rows(requests,
        capture_configuration=lambda: capture_provider_configuration(project=tracker.config),
        capture_trust=lambda: UserTrustStore.from_user_environment(project_root=tracker.root))
    return result


def _resolve_rows(requests: list[dict], *, capture_configuration, capture_trust) -> None:
    """Enrich detached raw rows under one capture, shared by task/standalone reads.

    Only callers decide the project/discovery scope. Neither this helper nor the
    resolver creates trackers, approval records or persistent caches. Setup and
    late-generation failures use the same typed observations on both paths.
    """
    from .configuration_schema import ProviderConfigurationError
    from .provider_resolution import ProviderResolver
    from .provider_trust import ProviderTrustError
    try:
        configuration = capture_configuration()
    except ProviderConfigurationError as error:
        for row in requests:
            row['model_resolution'] = _setup_failure(row['model_override'],
                'invalid_provider_config', error.reason, 'configuration')
        return
    try:
        store = capture_trust()
    except ProviderTrustError as error:
        for row in requests:
            row['model_resolution'] = _setup_failure(row['model_override'],
                'provider_trust_error', error.code, 'authorization')
        return
    with ProviderResolver(configuration, store).invocation() as invocation:
        for row in requests:
            resolved = invocation.resolve(row['model_override']).to_dict()
            # The resolver already enforces exact reply correlation. Keep the
            # captured raw request, rather than accepting any returned replacement.
            row['model_resolution'] = resolved['model_resolution']
    try:
        configuration.assert_current()
    except ProviderConfigurationError as error:
        # Never present successful interpretations under a subsequently changed
        # command configuration. Do not recapture policy or retry/fall back.
        for row in requests:
            row['model_resolution'] = _setup_failure(row['model_override'],
                'configuration_changed', error.reason, 'configuration', prior=row['model_resolution'])


def human_model_resolutions(report: dict | list) -> Iterator[str]:
    """Safely display explicit interpretations, not incidental provider output.

    JSON remains the full provenance interface. Human output provides the exact
    request/description, schema, identity, diagnostics and provenance source;
    every dynamic provider-owned string is ASCII-escaped, not terminal markup.
    """
    def quote(value):
        return json.dumps(value, ensure_ascii=True, allow_nan=False, sort_keys=True)
    for row, path, aggregate in _request_rows(report):
        if 'model_resolution' not in row:
            continue
        value = row['model_resolution']
        label = path + ((' (' + quote(row['task']) + ')') if 'task' in row else '')
        if value is None:
            yield 'Model resolution ' + label + ': no aggregate choice (' + row['status'] + '); see members.'
            continue
        reason = '' if value['reason'] is None else ' (' + quote(value['reason']) + ')'
        yield 'Model resolution ' + label + ': ' + value['status'] + reason + '.'
        yield '  Request: ' + model_text(row['model_override'])
        if value['plugin'] is not None:
            yield '  Plugin: ' + quote(value['plugin'])
        if value['description'] is not None:
            yield '  Description schema: ' + quote(value['description_schema'])
            yield '  Description: ' + quote(value['description'])
        for diagnostic in value['diagnostics']:
            yield '  ' + diagnostic['severity'] + ' ' + quote(diagnostic['code']) + ': ' + quote(diagnostic['message'])
        if value['provenance'] is not None:
            yield '  Provenance source: ' + quote(value['provenance'].get('source')) + ' (full provenance in --json).'
