"""Strict import/interface inspection outcomes, with no model request or parsing.

Inspection proves only that a particular approved object loaded and satisfied the
SDK interface at this observation. It is not model validation or conformance.
"""
from __future__ import annotations

from dataclasses import dataclass

from .model_overrides import PROVIDER
from .provider_api import Diagnostic
from .provider_contract import PluginIdentity
from .provider_json import ResultBoundaryError, encode_json_object
from .provider_results import OUTCOME_REASONS, _identity, _diagnostic_data, validate_diagnostics
from .provider_worker_protocol import control, identity_data, read_control, read_identity


@dataclass(frozen=True, slots=True)
class ProviderInspection:
    provider: str
    status: str
    reason: str | None = None
    plugin: PluginIdentity | None = None
    diagnostics: tuple[Diagnostic, ...] = ()

    def __post_init__(self):
        if type(self.provider) is not str or PROVIDER.fullmatch(self.provider) is None:
            raise ResultBoundaryError('invalid_inspection', 'invalid inspection provider')
        if type(self.status) is not str or (self.reason is not None and type(self.reason) is not str):
            raise ResultBoundaryError('invalid_inspection', 'invalid inspection status or reason')
        if not ((self.status == 'loaded' and self.reason is None and self.plugin is not None)
                or (self.status == 'unvalidated' and self.reason == 'provider_untrusted' and self.plugin is None)
                or (self.status == 'plugin_error' and self.reason in OUTCOME_REASONS['plugin_error'])):
            raise ResultBoundaryError('invalid_inspection', 'invalid inspection outcome')
        if self.plugin is not None:
            object.__setattr__(self, 'plugin', _identity(self.plugin, self.provider))
        diagnostics = validate_diagnostics(self.diagnostics, raw_spec='', allow_spans=False)
        if self.status in {'loaded', 'unvalidated'} and diagnostics:
            raise ResultBoundaryError('invalid_inspection', 'interface inspection cannot claim parser diagnostics')
        object.__setattr__(self, 'diagnostics', diagnostics)
        encode_json_object(self.to_dict())

    @property
    def description(self):
        # Shared result-budget enforcement in the worker; there is no model data.
        return None

    def to_dict(self) -> dict:
        return {'provider': self.provider, 'status': self.status, 'reason': self.reason,
                'plugin': identity_data(self.plugin),
                'diagnostics': [_diagnostic_data(d) for d in self.diagnostics],
                'scope': 'import_and_interface', 'parser_called': False}


def encode_inspection_reply(result: ProviderInspection, *, request_id: str) -> bytes:
    return control('provider_inspection', request_id, inspection=result.to_dict())


def decode_inspection_reply(payload: bytes, *, request_id: str, provider: str,
                            expected_plugin: PluginIdentity | None) -> ProviderInspection:
    record = read_control(payload, 'provider_inspection', request_id, {'inspection'})['inspection']
    if (type(record) is not dict or set(record) != {'provider', 'status', 'reason', 'plugin',
            'diagnostics', 'scope', 'parser_called'} or record['provider'] != provider
            or record['scope'] != 'import_and_interface' or record['parser_called'] is not False
            or type(record['diagnostics']) is not list):
        raise ResultBoundaryError('invalid_inspection', 'worker inspection violates the protocol')
    identity = read_identity(record['plugin'], provider) if record['plugin'] is not None else None
    if expected_plugin is not None and identity != expected_plugin:
        raise ResultBoundaryError('invalid_inspection', 'worker inspection identity changed')
    try:
        diagnostics = []
        for row in record['diagnostics']:
            if type(row) is not dict or set(row) != {'code', 'message', 'severity'}:
                raise ValueError()
            diagnostics.append(Diagnostic(**row))
        return ProviderInspection(provider, record['status'], record['reason'], identity, tuple(diagnostics))
    except (ValueError, TypeError) as error:
        raise ResultBoundaryError('invalid_inspection', 'worker inspection violates the protocol') from error
