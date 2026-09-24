"""Validated, detached local model outcomes, independent of discovery/execution.

This module accepts data, never plugins/callables, trackers, credentials or paths.
Workers and registry integration are separate owners. Successful interpretation
is not a request payload, execution authorization or proof of remote access.
"""
from __future__ import annotations

from dataclasses import dataclass, field
import json
import re
from types import MappingProxyType
from typing import Literal, TypeAlias, cast

from .errors import TaskError
from .model_overrides import PROVIDER, validate_model_override
from .provider_api import (Diagnostic, InvalidModelSpecError, InvalidProviderConfigError,
                           ModelSpecResult, PROVIDER_API_VERSION)
from .provider_contract import (PluginIdentity, PLUGIN_VERSION_MAX_CHARS,
                                DESCRIPTION_SCHEMA_MAX_CHARS)
from .provider_json import (ResultBoundaryError, MESSAGE_MAX_DEPTH, encode_json_object,
                            validate_text)

ResolutionStatus: TypeAlias = Literal['not_applicable', 'unchecked', 'valid',
                                     'unvalidated', 'invalid', 'plugin_error']
ResolutionReason: TypeAlias = Literal[
    'no_override', 'not_requested', 'validation_skipped', 'provider_missing',
    'provider_disabled', 'provider_untrusted', 'invalid_model_spec',
    'provider_ambiguous', 'invalid_provider_config', 'import_failed',
    'missing_dependency', 'invalid_plugin_interface', 'unsupported_api_version',
    'provider_identity_mismatch', 'plugin_exception', 'worker_timeout',
    'worker_terminated', 'worker_cancelled', 'worker_input_limit', 'worker_output_limit', 'worker_protocol_error',
    'invalid_plugin_result', 'provider_selection_failed', 'provider_discovery_failed',
    'provider_artifact_error', 'provider_trust_error', 'provider_execution_error',
    'configuration_changed', 'resolution_output_limit', 'invocation_changed', 'invocation_limit',
]
# Reasons for future registry/worker failures are vocabulary, not implementations.
OUTCOME_REASONS = MappingProxyType({
    'not_applicable': frozenset({'no_override'}),
    'unchecked': frozenset({'not_requested', 'validation_skipped'}),
    'valid': frozenset({None}),
    'unvalidated': frozenset({'provider_missing', 'provider_disabled', 'provider_untrusted'}),
    'invalid': frozenset({'invalid_model_spec'}),
    'plugin_error': frozenset({'provider_ambiguous', 'invalid_provider_config', 'import_failed',
        'missing_dependency', 'invalid_plugin_interface', 'unsupported_api_version',
        'provider_identity_mismatch', 'plugin_exception', 'worker_timeout',
        'worker_terminated', 'worker_cancelled', 'worker_input_limit', 'worker_output_limit', 'worker_protocol_error', 'invalid_plugin_result',
        'provider_selection_failed', 'provider_discovery_failed', 'provider_artifact_error',
        'provider_trust_error', 'provider_execution_error', 'configuration_changed', 'resolution_output_limit', 'invocation_changed', 'invocation_limit'}),
})
DIAGNOSTIC_MAX_COUNT = 256
DIAGNOSTIC_MAX_UTF8_BYTES = 16_384
DIAGNOSTIC_CODE = re.compile(r'[a-z][a-z0-9_.-]{0,127}', re.ASCII)


def _bad(code: str, message: str) -> None:
    raise ResultBoundaryError(code, message)


def _member(record: object, name: str) -> object:
    try:
        return object.__getattribute__(record, name)
    except AttributeError as error:
        raise ResultBoundaryError('invalid_record', 'SDK record has a missing required field') from error


def _request(value: object) -> tuple[str, str] | None:
    if value is None:
        return None
    if (type(value) is not dict or any(type(k) is not str for k in value)
            or set(value) != {'provider', 'spec'}
            or type(value['provider']) is not str or type(value['spec']) is not str):
        _bad('invalid_request', 'model override must be null or an exact native pair')
    try:
        validate_model_override(value)
    except TaskError as error:
        raise ResultBoundaryError('invalid_request', 'model override violates the native storage contract') from error
    return value['provider'], value['spec']


def _identity(value: object, provider: str) -> PluginIdentity:
    if type(value) is not PluginIdentity:
        _bad('invalid_identity', 'plugin identity must be an SDK identity record')
    for name in ('api_version', 'provider_id', 'plugin_version', 'description_schema'):
        _member(value, name)
    if (type(value.api_version) is not int or value.api_version != PROVIDER_API_VERSION
            or type(value.provider_id) is not str or PROVIDER.fullmatch(value.provider_id) is None
            or value.provider_id != provider):
        _bad('invalid_identity', 'plugin API and provider must match the supported requested identity')
    for token, maximum in ((value.plugin_version, PLUGIN_VERSION_MAX_CHARS),
                           (value.description_schema, DESCRIPTION_SCHEMA_MAX_CHARS)):
        if (type(token) is not str or not 1 <= len(token) <= maximum
                or not all(0x21 <= ord(c) <= 0x7e for c in token)):
            _bad('invalid_identity', 'plugin versions must be bounded printable ASCII tokens')
    return PluginIdentity(value.api_version, value.provider_id, value.plugin_version,
                          value.description_schema)


def validate_diagnostics(value: object, *, raw_spec: str,
                         allow_spans: bool = True) -> tuple[Diagnostic, ...]:
    """Validate exact SDK records, including code-point spans, and copy them."""
    if type(raw_spec) is not str or type(allow_spans) is not bool:
        raise ValueError('diagnostic validation requires raw text and a boolean span policy')
    if type(value) is not tuple or len(value) > DIAGNOSTIC_MAX_COUNT:
        _bad('invalid_diagnostics', 'diagnostics must be a bounded tuple of SDK records')
    result = []
    for item in value:
        if type(item) is not Diagnostic:
            _bad('invalid_diagnostic', 'diagnostic must be an exact SDK record')
        for name in ('code', 'message', 'severity', 'start', 'end'):
            _member(item, name)
        if type(item.code) is not str or DIAGNOSTIC_CODE.fullmatch(item.code) is None:
            _bad('invalid_diagnostic_code', 'diagnostic code must be a bounded stable ASCII identifier')
        if type(item.severity) is not str or item.severity not in ('info', 'warning', 'error'):
            _bad('invalid_diagnostic_severity', 'diagnostic severity must be info, warning or error')
        message = validate_text(item.message, maximum=DIAGNOSTIC_MAX_UTF8_BYTES, nonempty=True)
        start, end = item.start, item.end
        if start is not None or end is not None:
            if (not allow_spans or type(start) is not int or type(end) is not int
                    or not 0 <= start <= end <= len(raw_spec)):
                _bad('invalid_diagnostic_span', 'diagnostic span must be permitted paired code-point offsets')
        result.append(Diagnostic(item.code, message, item.severity, start, end))
    return tuple(result)


def _diagnostic_data(item: Diagnostic) -> dict:
    result = {'code': item.code, 'message': item.message, 'severity': item.severity}
    if item.start is not None:
        result.update(start=item.start, end=item.end)
    return result


@dataclass(frozen=True, slots=True, init=False)
class ModelResolution:
    """An enforced outcome: immutable raw text/identity and detached descriptions.

    Construction validates both per-field and complete-message budgets. Properties
    and to_dict return fresh mutable JSON containers; changes cannot poison another
    consumer. __repr__ excludes raw and plugin-controlled descriptive content.
    """

    status: ResolutionStatus
    reason: ResolutionReason | None
    plugin: PluginIdentity | None
    diagnostics: tuple[Diagnostic, ...] = field(repr=False)
    _request: tuple[str, str] | None = field(repr=False)
    _description: bytes | None = field(repr=False)

    def __init__(self, *, model_override: object, status: ResolutionStatus,
                 reason: ResolutionReason | None = None, plugin: PluginIdentity | None = None,
                 description: object = None, diagnostics: tuple[Diagnostic, ...] = ()) -> None:
        request = _request(model_override)
        if (type(status) is not str or status not in OUTCOME_REASONS
                or reason is not None and type(reason) is not str
                or reason not in OUTCOME_REASONS[status]):
            _bad('invalid_outcome', 'resolution status and reason must form a supported pair')
        if (request is None) != (status == 'not_applicable'):
            _bad('invalid_outcome', 'only not_applicable may omit the model request')
        if status in ('not_applicable', 'unchecked', 'unvalidated') and plugin is not None:
            _bad('invalid_outcome', 'unattempted resolution cannot claim a loaded plugin identity')
        if status in ('valid', 'invalid') and plugin is None:
            _bad('invalid_outcome', 'accepted or rejected interpretation requires plugin identity')
        identity = _identity(plugin, request[0]) if plugin is not None else None
        checked = validate_diagnostics(diagnostics, raw_spec=request[1] if request else '',
                                       allow_spans=reason != 'invalid_provider_config')
        if status == 'not_applicable' and checked:
            _bad('invalid_outcome', 'absent model request cannot have model diagnostics')
        if status not in ('invalid', 'plugin_error') and any(d.severity == 'error' for d in checked):
            _bad('invalid_outcome', 'nonfailure outcomes cannot contain error diagnostics')
        if status in ('invalid', 'plugin_error') and not any(d.severity == 'error' for d in checked):
            _bad('invalid_outcome', 'failed resolution requires an error diagnostic')
        if status == 'valid':
            encoded = encode_json_object(description)
        else:
            if description is not None:
                _bad('invalid_outcome', 'unsuccessful resolution must have a null description')
            encoded = None
        for name, value in (('status', status), ('reason', reason), ('plugin', identity),
                            ('diagnostics', checked), ('_request', request), ('_description', encoded)):
            object.__setattr__(self, name, value)
        # Reserve the largest permitted request token, so every accepted outcome
        # also fits the complete reply byte budget regardless of correlation ID.
        encode_json_object({'protocol_version': 1, 'kind': 'model_resolution',
                            'request_id': 'x' * 128, 'data': self.to_dict()},
                           max_depth=MESSAGE_MAX_DEPTH)

    @property
    def model_override(self) -> dict[str, str] | None:
        return {'provider': self._request[0], 'spec': self._request[1]} if self._request else None

    @property
    def description(self) -> dict | None:
        return json.loads(self._description) if self._description is not None else None

    @property
    def description_schema(self) -> str | None:
        return self.plugin.description_schema if self.plugin else None

    @property
    def validation_scope(self) -> Literal['local']:
        return 'local'

    def to_dict(self) -> dict:
        """Return raw and derived data separately; no invented artifact provenance."""
        plugin = None if self.plugin is None else {
            'provider': self.plugin.provider_id, 'api_version': self.plugin.api_version,
            'version': self.plugin.plugin_version,
        }
        return {'model_override': self.model_override, 'model_resolution': {
            'status': self.status, 'reason': self.reason, 'validation_scope': 'local',
            'plugin': plugin, 'description_schema': self.description_schema,
            'description': self.description,
            'diagnostics': [_diagnostic_data(d) for d in self.diagnostics],
        }}


def result_from_plugin(model_override: dict, identity: PluginIdentity,
                       result: object) -> ModelResolution:
    """Convert a returned SDK result, not a plugin call, to a typed outcome.

    Bad plugin results become plugin_error/invalid_plugin_result with a fixed
    diagnostic. Bad caller requests/identities are boundary errors, not model
    rejections. The raw pair always comes from the caller, never from the plugin.
    """
    request = _request(model_override)
    if request is None:
        _bad('invalid_request', 'plugin result requires an explicit request')
    model_override = {'provider': request[0], 'spec': request[1]}
    identity = _identity(identity, request[0])
    try:
        if type(result) is not ModelSpecResult:
            _bad('invalid_result_type', 'plugin must return an exact ModelSpecResult record')
        return ModelResolution(model_override=model_override, status='valid', plugin=identity,
                               description=_member(result, 'description'), diagnostics=_member(result, 'diagnostics'))
    except ResultBoundaryError as error:
        return ModelResolution(model_override=model_override, status='plugin_error',
                               reason='invalid_plugin_result', plugin=identity,
                               diagnostics=(Diagnostic(error.code, str(error)),))


def result_from_exception(model_override: dict, identity: PluginIdentity,
                          error: Exception) -> ModelResolution:
    """Classify expected SDK rejections; never stringify an unexpected exception.

    This handles data from an already completed call. BaseException events such
    as interrupts/SystemExit are not caught or reclassified as model rejection.
    Worker lifecycle handling belongs to the later runtime tasks.
    """
    request = _request(model_override)
    if request is None:
        _bad('invalid_request', 'plugin exception requires an explicit request')
    model_override = {'provider': request[0], 'spec': request[1]}
    identity = _identity(identity, request[0])
    if not isinstance(error, Exception):
        raise TypeError('expected an ordinary Exception, not a worker lifecycle event')
    if type(error) not in (InvalidModelSpecError, InvalidProviderConfigError):
        return ModelResolution(model_override=model_override, status='plugin_error',
                               reason='plugin_exception', plugin=identity,
                               diagnostics=(Diagnostic('plugin_exception', 'plugin raised an unexpected exception'),))
    reason = 'invalid_model_spec' if type(error) is InvalidModelSpecError else 'invalid_provider_config'
    try:
        if type(error.args) is not tuple or len(error.args) != 1:
            _bad('invalid_exception', 'validation exception must carry one text message')
        message = validate_text(error.args[0], maximum=DIAGNOSTIC_MAX_UTF8_BYTES, nonempty=True)
        diagnostics = validate_diagnostics(_member(error, 'diagnostics'), raw_spec=request[1],
                                            allow_spans=reason != 'invalid_provider_config')
        return ModelResolution(model_override=model_override,
            status='invalid' if reason == 'invalid_model_spec' else 'plugin_error',
            reason=cast(ResolutionReason, reason), plugin=identity,
            diagnostics=(Diagnostic(reason, message), *diagnostics))
    except ResultBoundaryError as defect:
        return ModelResolution(model_override=model_override, status='plugin_error',
                               reason='invalid_plugin_result', plugin=identity,
                               diagnostics=(Diagnostic(defect.code, str(defect)),))


def render_resolution(result: ModelResolution) -> str:
    """Lossless one-line ASCII display, never a terminal-control execution path.

    This is a data-boundary display primitive; model CLI integration is deferred.
    JSON escaping is reversible, including significant raw text and diagnostics.
    """
    if type(result) is not ModelResolution:
        raise TypeError('expected a validated ModelResolution')
    return encode_json_object(result.to_dict(), max_depth=MESSAGE_MAX_DEPTH).decode('ascii')


__all__ = ['ResolutionStatus', 'ResolutionReason', 'OUTCOME_REASONS',
           'DIAGNOSTIC_MAX_COUNT', 'DIAGNOSTIC_MAX_UTF8_BYTES', 'ModelResolution',
           'validate_diagnostics', 'result_from_plugin', 'result_from_exception', 'render_resolution']
