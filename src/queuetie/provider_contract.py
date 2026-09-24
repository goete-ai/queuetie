"""Explicit, versioned interface checks for already-loaded trusted plugins.

Never use these checks during discovery/help/ordinary tracking. Attribute and
signature inspection can execute plugin code. The later worker boundary owns
loading, containment, calls and strict result validation; this module does none
of those and grants no trust or permission to execute a model.
"""
from __future__ import annotations

from dataclasses import dataclass, field
import inspect
from types import ModuleType
from typing import cast

from .model_overrides import PROVIDER
from .provider_api import ModelSpecParser, PROVIDER_API_VERSION

PLUGIN_VERSION_MAX_CHARS = 128
DESCRIPTION_SCHEMA_MAX_CHARS = 256


class PluginContractError(Exception):
    """An interface defect, not an invalid model specification.

    ``code`` and ``member`` are stable SDK fields; messages never interpolate
    untrusted values or exception strings. A cause may retain developer detail.
    These codes are not yet a CLI/resolution-outcome protocol.
    """

    def __init__(self, code: str, member: str, message: str) -> None:
        super().__init__(message)
        self.code = code
        self.member = member


@dataclass(frozen=True, slots=True)
class PluginIdentity:
    api_version: int
    provider_id: str
    plugin_version: str
    description_schema: str


@dataclass(frozen=True, slots=True)
class ValidatedPlugin:
    """Captured interface metadata and callable, not a validated model result.

    Capturing once avoids re-reading mutable descriptors after their check.
    Python callables can still have mutable code/state; this is not an artifact
    fingerprint or a trust/approval receipt. Calls still need the worker boundary.
    """

    identity: PluginIdentity
    parse_model_spec: ModelSpecParser = field(repr=False, compare=False)


def _member(plugin: object, name: str) -> object:
    try:
        return getattr(plugin, name)
    except AttributeError as error:
        raise PluginContractError('missing_member', name, f'plugin is missing {name}') from error
    except Exception as error:
        raise PluginContractError('member_access_failed', name, f'cannot read plugin {name}') from error


def _token(value: object, name: str, maximum: int) -> str:
    # Versions are independent opaque identifiers, not numbers to compare or
    # coerce, and never import paths/URLs to follow. Reject controls/whitespace.
    if (type(value) is not str or not 1 <= len(value) <= maximum
            or not all(0x21 <= ord(char) <= 0x7e for char in value)):
        raise PluginContractError('invalid_member', name,
                                  f'plugin {name} must be a nonempty bounded printable ASCII token')
    return value


def _parser(value: object) -> ModelSpecParser:
    name = 'parse_model_spec'
    if not callable(value) or inspect.isclass(value):
        raise PluginContractError('invalid_member', name, 'plugin parse_model_spec must be a callable instance')
    try:
        call = getattr(value, '__call__', None)
        unsupported = any(check(candidate) for candidate in (value, call) for check in (
            inspect.iscoroutinefunction, inspect.isgeneratorfunction, inspect.isasyncgenfunction))
        valid_signature = False
        if not unsupported:
            # Never evaluate annotation strings, trust a return annotation, or
            # unwrap a decorator to inspect a different function from the caller.
            signature = inspect.signature(value, follow_wrapped=False, eval_str=False)
            parameters = list(signature.parameters.values())
            valid_signature = (len(parameters) == 2 and parameters[0].name == 'raw_spec'
                and parameters[0].kind in (inspect.Parameter.POSITIONAL_ONLY,
                                          inspect.Parameter.POSITIONAL_OR_KEYWORD)
                and parameters[1].name == 'config'
                and parameters[1].kind == inspect.Parameter.KEYWORD_ONLY
                and all(p.default is inspect.Parameter.empty for p in parameters))
            if valid_signature:
                signature.bind('', config={})
    except Exception as error:
        # Even a descriptor raising our own public exception class is untrusted
        # input here. Do not let it forge a code/member or terminal-safe summary.
        raise PluginContractError('invalid_signature', name,
                                  'cannot inspect the plugin parse_model_spec call contract') from error
    if unsupported:
        raise PluginContractError('unsupported_callable', name,
                                  'plugin parse_model_spec must be synchronous and non-generating')
    if not valid_signature:
        raise PluginContractError('invalid_signature', name,
                                  'plugin call must be parse_model_spec(raw_spec, *, config)')
    return cast(ModelSpecParser, value)


def validate_plugin(plugin: object, *, provider_id: str) -> ValidatedPlugin:
    """Check an entry-point object or exported instance, without invoking it.

    ``provider_id`` is mandatory: bind the object's declaration to the requested
    registration rather than letting a plugin choose its own effective identity.
    Invalid caller identifiers raise ValueError; plugin defects raise
    PluginContractError. Interrupts/SystemExit are not suppressed or reclassified.
    """
    if type(provider_id) is not str or PROVIDER.fullmatch(provider_id) is None:
        raise ValueError('expected provider_id must be a valid native provider identifier')
    if plugin is None or inspect.isclass(plugin) or isinstance(plugin, ModuleType):
        raise PluginContractError('invalid_plugin', 'plugin', 'export a plugin instance, not a module or class')
    version = _member(plugin, 'api_version')
    if type(version) is not int:
        raise PluginContractError('invalid_member', 'api_version', 'plugin api_version must be an integer, not a boolean')
    if version != PROVIDER_API_VERSION:
        raise PluginContractError('unsupported_api_version', 'api_version', 'plugin API version is not supported')
    declared = _member(plugin, 'provider_id')
    if type(declared) is not str or PROVIDER.fullmatch(declared) is None:
        raise PluginContractError('invalid_member', 'provider_id', 'plugin provider_id must be a native provider identifier')
    if declared != provider_id:
        raise PluginContractError('provider_identity_mismatch', 'provider_id', 'plugin identity differs from its registration')
    implementation = _token(_member(plugin, 'plugin_version'), 'plugin_version', PLUGIN_VERSION_MAX_CHARS)
    schema = _token(_member(plugin, 'description_schema'), 'description_schema', DESCRIPTION_SCHEMA_MAX_CHARS)
    parser = _parser(_member(plugin, 'parse_model_spec'))
    return ValidatedPlugin(PluginIdentity(version, declared, implementation, schema), parser)


def validate_plugin_module(module: ModuleType, *, provider_id: str) -> ValidatedPlugin:
    """Check an explicitly loaded file's ``plugin`` export; never load a file.

    Dynamic module __getattr__ is not an export and is deliberately not invoked.
    Entry points already resolve to the object and use validate_plugin directly.
    """
    if not isinstance(module, ModuleType):
        raise PluginContractError('invalid_module', 'plugin', 'expected an already-loaded provider module')
    exports = vars(module)
    if 'plugin' not in exports:
        raise PluginContractError('missing_export', 'plugin', 'provider module must export plugin')
    return validate_plugin(exports['plugin'], provider_id=provider_id)


__all__ = ['PLUGIN_VERSION_MAX_CHARS', 'DESCRIPTION_SCHEMA_MAX_CHARS', 'PluginContractError',
           'PluginIdentity', 'ValidatedPlugin', 'validate_plugin', 'validate_plugin_module']
