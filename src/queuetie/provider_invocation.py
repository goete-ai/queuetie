"""Bounded, invocation-local memoization of deterministic provider interpretation.

An interpretation never becomes authority: every hit traverses fresh metadata,
artifact and authorization checks. Observed input changes invalidate the whole
invocation rather than mixing generations or silently executing a fallback.
No ordinary tracker path imports this module. There is no global/disk cache.
"""
from __future__ import annotations

from collections import OrderedDict
from dataclasses import asdict, dataclass, field
import hashlib
import json
import threading
import uuid

from .catalogue import Task
from .provider_api import Diagnostic
from .provider_contract import PluginIdentity
from .provider_json import ResultBoundaryError, encode_json_object
from .provider_resolution import (ProviderResolver, ProviderResolution, InvocationError,
                                  ResolutionMode, _finish, _encode)
from .provider_results import ModelResolution
from .provider_limits import CancellationToken


@dataclass(frozen=True, slots=True)
class InvocationLimits:
    """Payload bytes and object counts, not an RSS or transient-worker budget.

    Zero entries/bytes disables result retention. Provider pins remain bounded
    separately, so eviction never forgets the invocation's observed identities.
    """
    max_entries: int = 128
    max_bytes: int = 8 * 1024 * 1024
    max_providers: int = 128

    def __post_init__(self):
        for name, minimum, maximum in (('max_entries', 0, 4096),
                                       ('max_bytes', 0, 64 * 1024 * 1024),
                                       ('max_providers', 1, 4096)):
            value = getattr(self, name)
            if type(value) is not int or not minimum <= value <= maximum:
                raise ValueError('invalid invocation limit: ' + name)


def _digest(value: dict) -> str:
    # Fingerprint bounded metadata/trust observations without retaining their
    # source text. Canonical dictionary ordering ignores enumeration order.
    try:
        return hashlib.sha256(encode_json_object(value, max_bytes=1024 * 1024,
                                                max_depth=36)).hexdigest()
    except ResultBoundaryError as error:
        raise InvocationError('invocation_limit', 'invocation_snapshot_limit') from error


def _observation_fingerprint(resolver, discovery) -> str:
    """Shared metadata/trust observation, including unavailable-provider results.

    This is a read-only host check, not resolution, approval or worker execution.
    Authoring retains this digest only for its final publication precondition.
    """
    data = discovery.as_dict()
    data['candidates'] = sorted(data['candidates'], key=lambda c: (c['candidate_id'], _digest(c)))
    return _digest(dict(discovery=data, trust=resolver.trust_store.snapshot(),
                       configuration=resolver.configuration.capture_fingerprint))


@dataclass(frozen=True, slots=True)
class _Entry:
    seed: str
    key: str
    payload: bytes = field(repr=False)
    stdout: bytes = field(repr=False)
    stderr: bytes = field(repr=False)

    @property
    def size(self) -> int:
        return 128 + len(self.payload) + len(self.stdout) + len(self.stderr)

    def restore(self) -> ProviderResolution:
        # Only bytes from our own validated report enter this in-memory store.
        # Reconstruct through public data boundaries and return fresh objects.
        data = json.loads(self.payload)
        model = data['model_resolution']
        identity = model['plugin']
        plugin = PluginIdentity(identity['api_version'], identity['provider'],
                                identity['version'], model['description_schema'])
        outcome = ModelResolution(model_override=data['model_override'], status=model['status'],
            reason=model['reason'], plugin=plugin, description=model['description'],
            diagnostics=tuple(Diagnostic(**d) for d in model['diagnostics']))
        return ProviderResolution(outcome, provenance=model['provenance'],
                                  stdout=self.stdout, stderr=self.stderr)


class ProviderInvocation:
    """One explicit command scope, serialized across callers and disposable.

    Direct resolver calls remain uncached. Use ``with resolver.invocation()`` or
    call ``close``. Metadata and trust generations pin on the first attempted
    resolution; artifact/authorization identities pin per selected provider.
    Changing any observed generation requires a new invocation. ``clear_cache``
    releases result bytes without relaxing those pins. No plugins are retained.
    """
    __slots__ = ('_resolver', '_limits', '_id', '_lock', '_closed', '_invalidated',
                 '_observed', '_snapshot', '_pins', '_entries', '_seeds', '_bytes', '_hits',
                 '_misses', '_evictions', '_bypasses')

    def __init__(self, resolver: ProviderResolver, *, limits: InvocationLimits | None = None):
        if type(resolver) is not ProviderResolver:
            raise TypeError('invocation requires a ProviderResolver')
        if limits is not None and type(limits) is not InvocationLimits:
            raise TypeError('limits must be InvocationLimits')
        self._resolver = resolver
        self._limits = InvocationLimits() if limits is None else limits
        self._id = uuid.uuid4().hex
        self._lock = threading.Lock()
        self._closed = self._invalidated = self._observed = False
        self._snapshot = None
        self._pins: dict[str, str] = {}
        self._entries: OrderedDict[str, _Entry] = OrderedDict()
        # Index the pre-load identity without changing the final loaded-identity
        # keys or duplicating payloads. It has exactly one reference per entry.
        self._seeds: dict[str, str] = {}
        self._bytes = self._hits = self._misses = self._evictions = self._bypasses = 0

    @property
    def limits(self) -> InvocationLimits:
        return self._limits

    def __enter__(self):
        with self._lock:
            self._require_open()
        return self

    def __exit__(self, *_):
        self.close()

    def _require_open(self):
        if self._closed:
            raise ValueError('provider invocation is closed')

    def close(self) -> None:
        """Release cached results and pins; closing is idempotent, not a refresh."""
        with self._lock:
            self._drop_entries()
            self._pins.clear()
            self._snapshot = None
            self._closed = True

    def clear_cache(self) -> None:
        with self._lock:
            self._require_open()
            self._drop_entries()

    def cache_info(self) -> dict:
        """Fresh counters and limits; no raw specs, source text or trust tokens."""
        with self._lock:
            return dict(entries=len(self._entries), retained_bytes=self._bytes,
                        providers=len(self._pins), hits=self._hits, misses=self._misses,
                        evictions=self._evictions, bypasses=self._bypasses,
                        limits=asdict(self._limits), invalidated=self._invalidated,
                        closed=self._closed)

    def resolve_task(self, task: Task, *, mode: ResolutionMode = 'resolve',
                     cancellation: CancellationToken | None = None) -> ProviderResolution:
        if type(task) is not Task:
            raise TypeError('expected a captured catalogue Task')
        return self.resolve(task.metadata.get('model_override'), mode=mode, cancellation=cancellation)

    def resolve(self, model_override: dict | None, *, mode: ResolutionMode = 'resolve',
                cancellation: CancellationToken | None = None) -> ProviderResolution:
        # One lock covers lookup, execution, freshness and insertion. Concurrent
        # identical requests cannot launch duplicate workers; no tracker lock is
        # held. Waiting callers check cancellation before doing provider work.
        with self._lock:
            self._require_open()
            try:
                return self._resolver._resolve(model_override, mode=mode,
                    cancellation=cancellation, _invocation=self)
            except BaseException:
                # An interrupted observation cannot leave reusable successes.
                self._invalidate()
                raise

    def _drop_entries(self):
        self._entries.clear()
        self._seeds.clear()
        self._bytes = 0

    def _invalidate(self):
        self._drop_entries()
        self._invalidated = True

    def _assert_active(self):
        if self._invalidated:
            raise InvocationError('invocation_changed', 'invocation_invalidated')

    def _observe(self, discovery):
        self._assert_active()
        try:
            snapshot = _observation_fingerprint(self._resolver, discovery)
            if self._observed and snapshot != self._snapshot:
                raise InvocationError('invocation_changed', 'invocation_inputs_changed')
            self._snapshot = snapshot
            self._observed = True
        except InvocationError:
            self._invalidate()
            raise

    def _prepare(self, authorized, request, provenance) -> str:
        self._assert_active()
        provider = request['provider']
        # This pin is independent of the LRU. Evicted results cannot silently
        # adopt changed artifacts, settings or grants for a seen provider.
        identity = _digest(dict(artifact=authorized.artifact.fingerprint,
            authorization=provenance['authorization'], selection=provenance['selection'],
            configuration=provenance['configuration'], runtime=provenance['runtime']))
        old = self._pins.get(provider)
        if old is not None and old != identity:
            self._invalidate()
            raise InvocationError('invocation_changed', 'invocation_provider_changed')
        if old is None:
            if len(self._pins) >= self._limits.max_providers:
                self._invalidate()
                raise InvocationError('invocation_limit', 'invocation_provider_limit')
            self._pins[provider] = identity
        return _digest(dict(schema_version=1, request=request, identity=identity,
                            snapshot=self._snapshot))

    def _lookup(self, seed):
        # A digest-indexed lookup is independent of cache occupancy. The final
        # key still includes the loaded plugin identity learned by the worker;
        # this index never bypasses the resolver's freshness/authority checks.
        key = self._seeds.get(seed)
        if key is not None:
            entry = self._entries[key]
            self._entries.move_to_end(key)
            self._hits += 1
            return key, entry.restore()
        self._misses += 1
        return None

    def _finish(self, result: ProviderResolution, seed, key, cache_hit) -> ProviderResolution:
        outcome = result.resolution
        if outcome.reason in ('configuration_changed', 'provider_artifact_error',
                              'provider_trust_error', 'provider_discovery_failed',
                              'provider_execution_error', 'invocation_changed', 'invocation_limit'):
            self._invalidate()
        eligible = (not self._invalidated and seed is not None
                    and outcome.status in ('valid', 'invalid'))
        if eligible and key is None:
            key = _digest(dict(seed=seed, plugin=asdict(outcome.plugin)))
        provenance = result.provenance
        if provenance is None:
            return result
        provenance['invocation'] = dict(schema_version=1, id=self._id,
            cache_hit=cache_hit, cache_key=key if eligible else None,
            snapshot_fingerprint=self._snapshot,
            worker_observation='original_execution' if cache_hit else 'current_attempt')
        report = _finish(outcome, provenance, captures=(result.stdout, result.stderr))
        if eligible and not cache_hit and report.resolution.status == outcome.status:
            entry = _Entry(seed, key, _encode(result.to_dict()), result.stdout, result.stderr)
            if not self._limits.max_entries or entry.size > self._limits.max_bytes:
                self._bypasses += 1
            else:
                while (len(self._entries) >= self._limits.max_entries
                       or self._bytes + entry.size > self._limits.max_bytes):
                    _, evicted = self._entries.popitem(last=False)
                    del self._seeds[evicted.seed]
                    self._bytes -= evicted.size
                    self._evictions += 1
                self._entries[key] = entry
                self._seeds[seed] = key
                self._bytes += entry.size
        return report


__all__ = ['ProviderInvocation', 'InvocationLimits']
