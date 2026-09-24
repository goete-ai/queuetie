"""Explicit provider-author conformance checks; never part of basic discovery.

A suite is data, not Python hooks. An independently authorized capture is required
before any check executes. Each repetition starts a new bounded worker (no cache).
A pass is evidence for the finite corpus, not a purity proof or a trust grant.
"""
from __future__ import annotations

from dataclasses import dataclass, field
import hashlib
import json
import math
import os
from pathlib import Path
import re
import stat
import time

from .provider_api import Diagnostic
from .provider_artifacts import ArtifactError, recheck_artifact
from .provider_contract import PluginIdentity
from .provider_json import ResultBoundaryError, decode_json_object, encode_json_object
from .provider_limits import CancellationToken, WorkerLimits
from .provider_results import ModelResolution
from .provider_trust import AuthorizedArtifact, ProviderTrustError

CONFORMANCE_SCHEMA_VERSION = 1
SUITE_MAX_BYTES = 1024 * 1024
SUITE_MAX_CASES = 64
_ID = re.compile(r'[a-z][a-z0-9_.-]{0,63}')


class ConformanceInputError(ValueError):
    """Invalid author input, not a plugin rejection. Messages contain no input text."""

    def __init__(self, code: str):
        self.code = code
        super().__init__('invalid conformance input: ' + code)


def _shape(value: object, fields: set[str], code: str) -> dict:
    if type(value) is not dict or set(value) != fields:
        raise ConformanceInputError(code)
    return value


def _encode(data: dict) -> bytes:
    return encode_json_object(data, max_bytes=SUITE_MAX_BYTES, max_depth=36)


def _expected(provider: str, identity: PluginIdentity, case: dict) -> ModelResolution:
    expected = _shape(case['expect'], {'status', 'reason', 'description', 'diagnostics'}, 'expected_fields')
    if (expected['status'], expected['reason']) not in (
            ('valid', None), ('invalid', 'invalid_model_spec'),
            ('plugin_error', 'invalid_provider_config')):
        raise ConformanceInputError('expected_outcome')
    if type(expected['diagnostics']) is not list:
        raise ConformanceInputError('expected_diagnostics')
    diagnostics = []
    for row in expected['diagnostics']:
        if type(row) is not dict or set(row) not in (
                {'code', 'message', 'severity'}, {'code', 'message', 'severity', 'start', 'end'}):
            raise ConformanceInputError('diagnostic_fields')
        diagnostics.append(Diagnostic(**row))
    return ModelResolution(model_override={'provider': provider, 'spec': case['spec']},
        plugin=identity, status=expected['status'], reason=expected['reason'],
        description=expected['description'], diagnostics=tuple(diagnostics))


@dataclass(frozen=True, slots=True, init=False)
class ConformanceSuite:
    """Strict, detached v1 corpus, with positive and negative specification cases."""

    _data: bytes = field(repr=False)

    def __init__(self, data: dict):
        try:
            # Strict JSON copy first: no coercion, duplicate keys, NaN or Python hooks.
            raw = _encode(data)
            data = json.loads(raw)
            _shape(data, {'schema_version', 'provider', 'identity', 'cases'}, 'suite_fields')
            if type(data['schema_version']) is not int or data['schema_version'] != 1:
                raise ConformanceInputError('schema_version')
            identity = PluginIdentity(**_shape(data['identity'],
                {'api_version', 'provider_id', 'plugin_version', 'description_schema'}, 'identity_fields'))
            if type(data['cases']) is not list or not 2 <= len(data['cases']) <= SUITE_MAX_CASES:
                raise ConformanceInputError('case_count')
            seen, outcomes = set(), set()
            for case in data['cases']:
                _shape(case, {'id', 'spec', 'config', 'expect'}, 'case_fields')
                name = case['id']
                if type(name) is not str or _ID.fullmatch(name) is None or name in seen:
                    raise ConformanceInputError('case_id')
                seen.add(name)
                encode_json_object(case['config'])
                outcome = _expected(data['provider'], identity, case)
                outcomes.add(outcome.status)
            if not {'valid', 'invalid'} <= outcomes:
                raise ConformanceInputError('positive_and_negative_required')
        except (ResultBoundaryError, TypeError, KeyError) as error:
            raise ConformanceInputError('invalid_suite_data') from error
        object.__setattr__(self, '_data', raw)

    @classmethod
    def from_bytes(cls, raw: bytes) -> ConformanceSuite:
        try:
            return cls(decode_json_object(raw, max_bytes=SUITE_MAX_BYTES, max_depth=36))
        except ResultBoundaryError as error:
            raise ConformanceInputError('invalid_suite_json') from error

    @property
    def provider(self) -> str:
        return self.to_dict()['provider']

    @property
    def fingerprint(self) -> str:
        return hashlib.sha256(self._data).hexdigest()

    @property
    def identity(self) -> PluginIdentity:
        return PluginIdentity(**self.to_dict()['identity'])

    def to_dict(self) -> dict:
        return json.loads(self._data)


def read_suite(path: Path | str) -> ConformanceSuite:
    """Bounded, no-follow regular-file read, without arbitrary-file error output."""
    try:
        fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
        with os.fdopen(fd, 'rb') as stream:
            before = os.fstat(stream.fileno())
            if not stat.S_ISREG(before.st_mode) or before.st_size > SUITE_MAX_BYTES:
                raise ConformanceInputError('unsafe_or_oversized_suite')
            raw = stream.read(SUITE_MAX_BYTES + 1)
            after = os.fstat(stream.fileno())
            named = os.stat(path, follow_symlinks=False)
            def generation(s):
                return s.st_dev, s.st_ino, s.st_size, s.st_mtime_ns, s.st_ctime_ns
            if generation(before) != generation(after) or generation(before) != generation(named):
                raise ConformanceInputError('suite_changed')
    except OSError as error:
        raise ConformanceInputError('unreadable_suite') from error
    return ConformanceSuite.from_bytes(raw)


@dataclass(frozen=True, slots=True, init=False)
class ConformanceReport:
    _data: bytes = field(repr=False)

    def __init__(self, data: dict):
        object.__setattr__(self, '_data', _encode(data))

    @property
    def passed(self) -> bool:
        return self.to_dict()['passed']

    def to_dict(self) -> dict:
        return json.loads(self._data)


def check_provider(authorization: AuthorizedArtifact, suite: ConformanceSuite, *,
        repeats: int = 2, user_limits: WorkerLimits | None = None,
        project_limits: dict | None = None, timeout_seconds: float = 60.0,
        cancellation: CancellationToken | None = None) -> ConformanceReport:
    """Run all finite corpus cases through uncached, independently authorized workers.

    The entire corpus is validated before launch. Each attempt checks the captured
    artifact/approval before and after execution. Failures to execute are never
    accepted as corpus rejections. Expected configuration rejection is the sole
    permitted plugin_error expectation. Timeout includes checks between workers;
    per-worker cleanup retains its separately bounded budget.
    """
    if type(authorization) is not AuthorizedArtifact or type(suite) is not ConformanceSuite:
        raise TypeError('expected an independent authorization and conformance suite')
    if type(repeats) is not int or not 2 <= repeats <= 5:
        raise ConformanceInputError('repeats')
    if (type(timeout_seconds) not in (int, float) or not math.isfinite(timeout_seconds)
            or not 0 < timeout_seconds <= 300):
        raise ConformanceInputError('timeout')
    if cancellation is not None and type(cancellation) is not CancellationToken:
        raise TypeError('expected a cancellation token')
    if authorization.artifact.identity['provider'] != suite.provider:
        raise ConformanceInputError('provider_identity')
    from .provider_limits import resolve_worker_limits
    limits = resolve_worker_limits(user=user_limits, project=project_limits)
    deadline = time.monotonic() + timeout_seconds
    corpus = suite.to_dict()
    rows, stop = [], None
    for case in corpus['cases']:
        expected = _expected(suite.provider, suite.identity, case).to_dict()
        expected_bytes = _encode(expected)
        runs, issues, previous = [], [], None
        for repeat in range(repeats):
            remaining = deadline - time.monotonic()
            if cancellation is not None and cancellation.cancelled:
                stop = 'cancelled'
                break
            if remaining < 0.001:
                stop = 'suite_timeout'
                break
            try:
                recheck_artifact(authorization.artifact)
                authorization.recheck()
                remaining = deadline - time.monotonic()
                if remaining < 0.001:
                    stop = 'suite_timeout'
                    break
                budget = dict(project_limits or {}, timeout_seconds=min(limits.timeout_seconds, remaining))
                worker = authorization.execute(model_override={'provider': suite.provider, 'spec': case['spec']},
                    config=json.loads(encode_json_object(case['config'])), user_limits=user_limits,
                    project_limits=budget, expected_plugin=suite.identity, cancellation=cancellation)
                recheck_artifact(authorization.artifact)
                authorization.recheck()
            except (ArtifactError, ProviderTrustError) as error:
                stop = error.code
                break
            observed = worker.resolution.to_dict()
            observed_bytes = _encode(observed)
            mismatch = [key for key in expected['model_resolution']
                        if _encode({'value': observed['model_resolution'][key]}) !=
                           _encode({'value': expected['model_resolution'][key]})]
            if observed['model_override'] != expected['model_override']:
                mismatch.append('model_override')
            if mismatch and 'outcome_mismatch' not in issues:
                issues.append('outcome_mismatch')
            if previous is not None and observed_bytes != previous and 'nondeterministic' not in issues:
                issues.append('nondeterministic')
            previous = observed_bytes
            runs.append(dict(repetition=repeat + 1, matched=observed_bytes == expected_bytes,
                mismatch_fields=mismatch, status=worker.resolution.status, reason=worker.resolution.reason,
                identity=None if worker.resolution.plugin is None else dict(
                    api_version=worker.resolution.plugin.api_version,
                    provider_id=worker.resolution.plugin.provider_id,
                    plugin_version=worker.resolution.plugin.plugin_version,
                    description_schema=worker.resolution.plugin.description_schema),
                result_sha256=hashlib.sha256(observed_bytes).hexdigest(),
                worker_pid=worker.pid, worker_returncode=worker.returncode,
                stdout_bytes=len(worker.stdout), stderr_bytes=len(worker.stderr)))
            if worker.resolution.reason == 'worker_cancelled':
                stop = 'cancelled'
                break
            if time.monotonic() >= deadline:
                stop = 'suite_timeout'
                break
        complete = len(runs) == repeats and stop is None
        rows.append(dict(id=case['id'], complete=complete, passed=complete and not issues,
                         issues=issues, runs=runs))
        if stop is not None:
            break
    complete = stop is None and len(rows) == len(corpus['cases']) and all(r['complete'] for r in rows)
    return ConformanceReport(dict(schema_version=1, provider=suite.provider, passed=complete and all(r['passed'] for r in rows),
        complete=complete, stopped_reason=stop, expected_cases=len(corpus['cases']), repeats=repeats,
        executed_attempts=sum(len(row['runs']) for row in rows), cases=rows,
        suite_sha256=suite.fingerprint, artifact_fingerprint=authorization.artifact.fingerprint,
        expected_identity=corpus['identity'], limits=limits.to_dict(), timeout_seconds=timeout_seconds,
        scope='finite_offline_corpus_not_a_purity_proof', persistent_changes=False))


def main(argv=None) -> int:
    """Standalone author tool; not the future queuetie providers admin CLI."""
    import argparse
    import sys
    from .provider_artifacts import capture_artifact
    from .provider_configuration import resolve_provider_configuration
    from .provider_trust import UserTrustStore
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    sub = parser.add_subparsers(dest='command', required=True)
    for verb in ('list', 'check'):
        p = sub.add_parser(verb, allow_abbrev=False)
        p.add_argument('--directory', type=Path, action='append', default=[])
        p.add_argument('--project-root', type=Path)
        p.add_argument('--no-entry-points', action='store_true')
        if verb == 'check':
            p.add_argument('--candidate', required=True)
            p.add_argument('--suite', type=Path, required=True)
            p.add_argument('--trust-store', type=Path, required=True)
            p.add_argument('--repeats', type=int, default=2)
    args = parser.parse_args(argv)
    try:
        configuration = resolve_provider_configuration(project_root=args.project_root,
            invocation={'discovery': {'include_user': False, 'include_entry_points': not args.no_entry_points,
                                      'directories': [str(p) for p in args.directory]}})
        discovery = configuration.discover()
        registry = configuration.registry(discovery)
        if args.command == 'list':
            data = registry.as_dict()
            code = 0
        else:
            suite = read_suite(args.suite)
            candidates = [c for c in registry.candidates if c.candidate_id == args.candidate]
            if len(candidates) != 1 or candidates[0].identity_conflict or candidates[0].disabled:
                raise ConformanceInputError('candidate_unavailable')
            artifact = capture_artifact(candidates[0], project_root=args.project_root)
            store = UserTrustStore(args.trust_store, args.project_root)
            report = check_provider(store.authorize(artifact), suite, repeats=args.repeats)
            data, code = report.to_dict(), (0 if report.passed else 1)
        print(_encode({'schema_version': 1, 'command': args.command, 'ok': True,
                       'exit_code': code, 'data': data}).decode('ascii'))
        return code
    except KeyboardInterrupt:
        return 130
    except (ValueError, ArtifactError, ProviderTrustError) as error:
        code = getattr(error, 'code', None) or getattr(error, 'reason', None) or 'invalid_input'
        # Do not interpolate paths, raw text or exception messages into a terminal.
        if type(code) is not str or _ID.fullmatch(code) is None:
            code = 'invalid_input'
        print(_encode({'schema_version': 1, 'command': args.command, 'ok': False, 'exit_code': 2,
                       'error': {'code': code, 'message': 'Provider check could not be started.'}}).decode('ascii'), file=sys.stderr)
        return 2


if __name__ == '__main__':
    raise SystemExit(main())
