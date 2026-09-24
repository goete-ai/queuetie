"""Public provider SDK, API version 1 (Python 3.11+, standard library only).

Plugins implement ProviderPlugin structurally; inheritance is not required.
These are authoring types, not a JSON validator, loader, executor or sandbox.
See docs/PROVIDER-API.md for the normative call and failure contracts.
"""
from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Literal, Protocol, TypeAlias, Union

PROVIDER_API_VERSION = 1

JSONValue: TypeAlias = Union[None, bool, int, float, str, list['JSONValue'], dict[str, 'JSONValue']]
JSONObject: TypeAlias = dict[str, JSONValue]
ProviderConfig: TypeAlias = Mapping[str, JSONValue]
Severity: TypeAlias = Literal['info', 'warning', 'error']


@dataclass(frozen=True, slots=True)
class Diagnostic:
    """One diagnostic; optional [start, end) offsets count raw Unicode characters.

    Success permits info/warning diagnostics. Invalid specifications may report
    error spans; configuration errors have no raw-spec spans. Codes are stable
    identifiers, messages are data (not terminal-safe output). The result boundary
    must validate field values and offsets before accepting or displaying them.
    """

    code: str
    message: str
    severity: Severity = 'error'
    start: int | None = None
    end: int | None = None


@dataclass(frozen=True, slots=True)
class ModelSpecResult:
    """Successful local interpretation, not a remote request or execution proof.

    Description must be a strict JSON object. Type hints/frozen fields do not
    validate or recursively freeze the payload: the host must check and detach
    all data at its result boundary. No generated description is persisted as a
    replacement for the authoritative raw specification.
    """

    description: JSONObject
    diagnostics: tuple[Diagnostic, ...] = ()


class _ValidationError(Exception):
    """Shared constructor only; callers distinguish the two public subclasses."""

    def __init__(self, message: str, *, diagnostics: Sequence[Diagnostic] = ()) -> None:
        super().__init__(message)
        self.diagnostics = tuple(diagnostics)


class InvalidModelSpecError(_ValidationError):
    """Expected rejection of raw syntax/parameters by a functioning plugin."""


class InvalidProviderConfigError(_ValidationError):
    """Expected rejection of explicit provider configuration, not the raw spec."""


class ModelSpecParser(Protocol):
    """Synchronous callable: positional raw text, explicit keyword configuration."""

    def __call__(self, raw_spec: str, /, *, config: ProviderConfig) -> ModelSpecResult: ...


class ProviderPlugin(Protocol):
    """Object exported as ``plugin`` by files, or resolved by an entry point.

    Properties describe read-only access; implementations may use ordinary
    instance/class attributes. Do not use isinstance as runtime conformance:
    queuetie.provider_contract.validate_plugin performs explicit checks.
    """

    @property
    def api_version(self) -> int: ...

    @property
    def provider_id(self) -> str: ...

    @property
    def plugin_version(self) -> str: ...

    @property
    def description_schema(self) -> str: ...

    def parse_model_spec(self, raw_spec: str, /, *, config: ProviderConfig) -> ModelSpecResult: ...


__all__ = [
    'PROVIDER_API_VERSION', 'JSONValue', 'JSONObject', 'ProviderConfig', 'Severity',
    'Diagnostic', 'ModelSpecResult', 'InvalidModelSpecError',
    'InvalidProviderConfigError', 'ModelSpecParser', 'ProviderPlugin',
]
