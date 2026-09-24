"""Private worker entrypoint. Never import candidate code in the host process.

This is fault isolation for approved Python, not a security sandbox. The host
starts a fresh isolated interpreter, passes two protocol descriptors, and keeps
ordinary stdout/stderr separate from those descriptors from process creation.
"""
from __future__ import annotations

import hashlib
import importlib
from importlib.machinery import PathFinder
import os
from pathlib import Path
import stat
import sys
from types import ModuleType

from .provider_api import Diagnostic, PROVIDER_API_VERSION
from .provider_artifacts import ArtifactError
from .provider_artifact_loader import load_artifact, UnapprovedDependencyError
from .provider_contract import (PluginContractError, validate_plugin, validate_plugin_module)
from .provider_json import ResultBoundaryError, decode_json_object
from .provider_inspection import ProviderInspection, encode_inspection_reply
from .provider_results import ModelResolution, result_from_exception, result_from_plugin
from .provider_transport import encode_worker_reply
from .provider_worker_protocol import (WorkerTarget, control, identity_data, read_control,
                                       read_request, receive, send, read_inspection_request)

SOURCE_MAX_BYTES = 1_048_576


class _LoadError(Exception):
    def __init__(self, code: str) -> None:
        self.code = code


def _load_file(target: WorkerTarget) -> ModuleType:
    # Do not use SourceFileLoader's timestamp-based pyc: execute the very bytes
    # reviewed by the caller, with no path re-open between checking and compile.
    fd = os.open(target.target, os.O_RDONLY | os.O_NONBLOCK | os.O_NOFOLLOW)
    with os.fdopen(fd, 'rb') as stream:
        info = os.fstat(stream.fileno())
        if not stat.S_ISREG(info.st_mode) or info.st_size > SOURCE_MAX_BYTES:
            raise _LoadError('invalid_source_file')
        source = stream.read(SOURCE_MAX_BYTES + 1)
    if len(source) > SOURCE_MAX_BYTES:
        raise _LoadError('source_too_large')
    if hashlib.sha256(source).hexdigest() != target.sha256:
        raise _LoadError('candidate_changed')
    name = '_queuetie_selected_' + target.sha256
    module = ModuleType(name)
    module.__file__ = target.target
    module.__package__ = ''
    sys.modules[name] = module  # Dataclasses and explicit self-reference work.
    exec(compile(source, target.target, 'exec', dont_inherit=True), module.__dict__)
    return module


def _load_entry_point(target: WorkerTarget) -> object:
    """Load one explicit registration value; never enumerate entry points.

    Locate the entire module chain below the explicit installation root before
    importing parents. This avoids falling back to CWD or a same-named package in
    some other installation. Normal dependencies use the isolated import path.
    """
    root = Path(target.import_root).resolve(strict=True)
    if not root.is_dir():
        raise _LoadError('invalid_import_root')
    module_name, attribute = target.target.split(':')
    search = [str(root)]
    parts = module_name.split('.')
    for index in range(len(parts)):
        name = '.'.join(parts[:index + 1])
        spec = PathFinder.find_spec(name, search)
        if spec is None:
            raise _LoadError('candidate_not_found')
        locations = list(spec.submodule_search_locations or [])
        if spec.origin is not None:
            if not Path(spec.origin).resolve().is_relative_to(root):
                raise _LoadError('candidate_outside_root')
        elif not locations or any(not Path(p).resolve().is_relative_to(root) for p in locations):
            raise _LoadError('candidate_outside_root')
        # A core/stdlib module is not replaced merely by giving it a registration.
        existing = sys.modules.get(name)
        if existing is not None:
            existing_path = getattr(existing, '__file__', None)
            if existing_path is None or not Path(existing_path).resolve().is_relative_to(root):
                raise _LoadError('candidate_shadowed')
        search = locations
    sys.path.insert(0, str(root))
    value = importlib.import_module(module_name)
    # Normal imports may run parent code; verify the final module still belongs
    # to the explicit installation rather than accepting a redirected import.
    origin = getattr(value, '__file__', None)
    if origin is None or not Path(origin).resolve().is_relative_to(root):
        raise _LoadError('candidate_outside_root')
    return value


def _entry_export(module: object, target: WorkerTarget) -> object:
    value = module
    for part in target.target.split(':')[1].split('.'):
        try:
            value = getattr(value, part)
        except AttributeError as error:
            raise PluginContractError('missing_export', 'plugin', 'entry point object is missing') from error
    return value


def _failure(request: dict, reason: str, code: str, message: str, identity=None) -> ModelResolution:
    if type(request) is str:
        return ProviderInspection(request, 'plugin_error', reason, identity, (Diagnostic(code, message),))
    return ModelResolution(model_override=request, status='plugin_error', reason=reason,
                           plugin=identity, diagnostics=(Diagnostic(code, message),))


def _execute(target: WorkerTarget, request: dict, config: dict, expected,
             incoming: int, outgoing: int, token: str) -> ModelResolution:
    try:
        if target.kind == 'artifact':
            loaded, export = load_artifact(target)
        else:
            loaded = _load_file(target) if target.kind == 'file' else _load_entry_point(target)
    except UnapprovedDependencyError:
        return _failure(request, 'missing_dependency', 'unapproved_dependency', 'provider attempted an undeclared dependency')
    except ArtifactError as error:
        return _failure(request, 'import_failed', error.code, 'approved provider artifact could not be loaded')
    except ModuleNotFoundError:
        return _failure(request, 'missing_dependency', 'missing_dependency', 'selected provider dependency is unavailable')
    except _LoadError as error:
        return _failure(request, 'import_failed', error.code, 'selected provider source could not be loaded')
    except Exception:
        return _failure(request, 'import_failed', 'import_failed', 'selected provider import failed')
    except BaseException:
        return _failure(request, 'worker_terminated', 'plugin_import_terminated', 'provider terminated during import')
    try:
        if target.kind == 'artifact':
            value = loaded
            for part in export.split('.'):
                value = getattr(value, part)
            checked = validate_plugin(value, provider_id=target.provider_id)
        else:
            checked = (validate_plugin_module(loaded, provider_id=target.provider_id) if target.kind == 'file'
                       else validate_plugin(_entry_export(loaded, target), provider_id=target.provider_id))
    except PluginContractError as error:
        reason = error.code if error.code in ('unsupported_api_version', 'provider_identity_mismatch') else 'invalid_plugin_interface'
        return _failure(request, reason, error.code, 'selected provider violates the plugin interface')
    except Exception:
        return _failure(request, 'invalid_plugin_interface', 'interface_failed', 'provider interface inspection failed')
    except BaseException:
        return _failure(request, 'worker_terminated', 'plugin_interface_terminated', 'provider terminated during interface inspection')
    identity = checked.identity
    if expected is not None and identity != expected:
        return _failure(request, 'provider_identity_mismatch', 'selected_identity_mismatch',
                        'provider identity differs from the selected implementation')
    send(outgoing, control('loaded', token, plugin=identity_data(identity)))
    # Do not parse until the host has independently accepted this identity.
    inspecting = type(request) is str
    read_control(receive(incoming), 'inspect' if inspecting else 'parse', token, set())
    if inspecting:
        return ProviderInspection(request, 'loaded', plugin=identity)
    try:
        value = checked.parse_model_spec(request['spec'], config=config)
        return result_from_plugin(request, identity, value)
    except UnapprovedDependencyError:
        return _failure(request, 'missing_dependency', 'unapproved_dependency', 'provider attempted an undeclared dependency', identity)
    except Exception as error:
        return result_from_exception(request, identity, error)
    except BaseException:
        return _failure(request, 'worker_terminated', 'plugin_parse_terminated',
                        'provider terminated during interpretation', identity)


def main(incoming: int, outgoing: int, token: str) -> int:
    # Children explicitly launched by a plugin do not inherit control channels.
    os.set_inheritable(incoming, False)
    os.set_inheritable(outgoing, False)
    try:
        send(outgoing, control('hello', token, api_version=PROVIDER_API_VERSION))
        payload = receive(incoming)
        inspecting = decode_json_object(payload).get('kind') == 'inspect_request'
        if inspecting:
            target, expected = read_inspection_request(payload, token)
            request, config = target.provider_id, {}
        else:
            target, request, config, expected = read_request(payload, token)
        result = _execute(target, request, config, expected, incoming, outgoing, token)
        send(outgoing, encode_inspection_reply(result, request_id=token) if inspecting else
             encode_worker_reply(result, request_id=token))
        return 0
    except (ResultBoundaryError, ValueError, EOFError):
        send(outgoing, control('protocol_error', token, code='invalid_worker_request'))
        return 0
    finally:
        os.close(incoming)
        os.close(outgoing)
