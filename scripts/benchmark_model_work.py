#!/usr/bin/env python3
"""Bounded model-work measurements, not elapsed-time release thresholds.

Run this SAME script against two --source-root trees to compare implementations.
Only temporary trackers are used. Pure lookup/report/preview probes are separated
from real approved offline-worker resolution; no model or service is invoked.
"""
from __future__ import annotations

import argparse
from collections import Counter, OrderedDict
import gc
import hashlib
import json
from pathlib import Path
import platform
import sys
import tempfile
import time
import tracemalloc
from unittest.mock import patch


def measure(operation, repeats):
    """Retain every sample; tracemalloc covers host Python allocations, not RSS."""
    samples = []
    for _ in range(repeats):
        gc.collect()
        tracemalloc.start()
        started = time.perf_counter()
        try:
            observations = operation()
            current, peak = tracemalloc.get_traced_memory()
        finally:
            seconds = time.perf_counter() - started
            tracemalloc.stop()
        samples.append(dict(seconds=seconds, traced_current_bytes=current,
                            traced_peak_bytes=peak, **observations))
    return samples


def encoded_size(value):
    return len(json.dumps(value, ensure_ascii=True, separators=(',', ':')).encode('ascii'))


def catalogue(size, *, group_size=1, pair=None):
    """Independent units, including completed members, in deterministic order."""
    from queuetie.catalogue import serialize_metadata
    blocks = ['# Bounded model-work fixture\n\n']
    for number in range(size):
        ident = f'01.{number:05d}'
        fields = dict(requires=[], after=[], priority=100, unit=f'group-{number // group_size}')
        if pair is not None:
            fields['model_override'] = pair
        blocks.append(f'<a id="todo-{ident.replace(".", "-")}"></a>\n\n'
                      f'- [{"x" if number % 7 == 0 else " "}] **{ident} — Bounded fixture**\n\n'
                      '<!-- task: ' + serialize_metadata(fields) + ' -->\n\n'
                      'Local structural measurement only.\n\n')
    return ''.join(blocks)


def tracker_fixture(root, size, *, group_size=1, pair=None):
    from queuetie.config import Config, DEFAULT_FILES
    from queuetie.tracker import Tracker, empty_state
    return Tracker(root, config=Config(root, dict(DEFAULT_FILES)),
                   catalogue_text=catalogue(size, group_size=group_size, pair=pair),
                   state=empty_state(), policy=({'schema': 1, 'optional_groups': []}, None), _head=None)


def invocation_fixture(root, *, max_entries=128, max_bytes=8 * 1024 * 1024):
    from queuetie.provider_configuration import resolve_provider_configuration
    from queuetie.provider_invocation import InvocationLimits
    from queuetie.provider_resolution import ProviderResolver
    from queuetie.provider_trust import UserTrustStore
    project = root / 'project'
    project.mkdir(mode=0o700, exist_ok=True)
    cfg = resolve_provider_configuration(project_root=project,
        environment={'HOME': str(root / 'home'), 'XDG_CONFIG_HOME': str(root / 'config')},
        project={'discovery': {'include_user': False, 'include_entry_points': False}})
    return ProviderResolver(cfg, UserTrustStore(root / 'trust', project)).invocation(
        limits=InvocationLimits(max_entries=max_entries, max_bytes=max_bytes))


def seed_entry(invocation, number):
    """Pure cache fixture: validated host result, NOT evidence of a worker run."""
    from queuetie.provider_contract import PluginIdentity
    from queuetie.provider_resolution import ProviderResolution
    from queuetie.provider_results import ModelResolution
    seed = hashlib.sha256(str(number).encode('ascii')).hexdigest()
    model = ModelResolution(model_override={'provider': 'fixture', 'spec': str(number)},
                            status='valid', plugin=PluginIdentity(1, 'fixture', '1', 'fixture.v1'),
                            description={'raw': str(number), 'nested': [1, 2]})
    result = ProviderResolution(model, provenance={'schema_version': 1, 'execution_requested': False})
    invocation._finish(result, seed, None, False)
    return seed


class ScanCounter(OrderedDict):
    """Observe the old scan without substituting for production lookup."""
    examined = 0

    def items(self):
        for item in super().items():
            self.examined += 1
            yield item


def lookup_probe(root, capacity, repeats):
    with invocation_fixture(root, max_entries=capacity, max_bytes=64 * 1024 * 1024) as inv:
        seeds = [seed_entry(inv, number) for number in range(capacity)]
        inv._entries = ScanCounter(inv._entries)
        def operation():
            inv._entries.examined = 0
            before = inv.cache_info()
            # Repeated newest hits and full misses expose capacity-dependent scans.
            for _ in range(128):
                found = inv._lookup(seeds[-1])
                assert found is not None and found[1].resolution.model_override['spec'] == str(capacity - 1)
                assert inv._lookup('not-a-retained-seed') is None
            after = inv.cache_info()
            return dict(lookups=256, entries_examined=inv._entries.examined,
                        hits=after['hits'] - before['hits'], misses=after['misses'] - before['misses'],
                        retained_entries=after['entries'], retained_bytes=after['retained_bytes'])
        return dict(capacity=capacity, samples=measure(operation, repeats))


def report_probe(root, size, repeats):
    from queuetie.model_checks import check_model_requests
    from queuetie.model_inspection import _request_rows, resolve_model_report
    from queuetie.catalogue import Task
    report = [{'task': f'01.{n:05d}', 'model_override': None,
               'metadata': {'model_override': {'provider': 'decoy', 'spec': 'not a row'}}}
              for n in range(size)]
    def walk():
        rows = path_bytes = 0
        for _, path, _ in _request_rows(report):
            rows += 1
            path_bytes += len(path)
        assert rows == size
        return dict(request_rows=rows, emitted_path_characters=path_bytes)
    def decorate():
        result = resolve_model_report(None, report)
        assert len(result) == size
        assert all(row['model_resolution']['status'] == 'not_applicable' for row in result)
        return dict(request_rows=len(result), output_bytes=encoded_size(result))
    records = dict(size=size, walk=measure(walk, repeats), absent_report=measure(decorate, repeats))
    for label, group_size in (('many_units', 4), ('one_large_unit', size)):
        tracker = tracker_fixture(root, size, group_size=group_size)
        def units():
            reads = 0
            original = Task.model_override.fget
            def request(task):
                nonlocal reads
                reads += 1
                return original(task)
            with patch.object(Task, 'model_override', property(request)):
                result = check_model_requests(tracker, single_model_units=True)
            members = sum(len(row['unit_model']['members']) for row in result['units'])
            assert members == size
            return dict(units=len(result['units']), members=members, request_reads=reads,
                        output_bytes=encoded_size(result))
        records[label] = measure(units, repeats)
    return records


def preview_probe(spec, repeats):
    from queuetie.model_presentation import model_text
    import queuetie.model_presentation as presentation
    def operation():
        lengths = []
        original = json.dumps
        def encode(value, **kwargs):
            if type(value) is str:
                lengths.append(len(value))
            return original(value, **kwargs)
        with patch.object(presentation.json, 'dumps', encode):
            output = model_text({'provider': 'fixture', 'spec': spec}, compact=True)
        return dict(encoded_input_characters=sum(lengths), largest_encoder_input=max(lengths),
                    output_bytes=len(output.encode('ascii')),
                    output_sha256=hashlib.sha256(output.encode('ascii')).hexdigest())
    return dict(spec_utf8_bytes=len(spec.encode('utf-8')), samples=measure(operation, repeats))


def bundled_pairs(source_root):
    """Read shipped local cases; these identifiers are not live-service claims."""
    pairs = []
    for provider in ('codex', 'claude', 'grok', 'kimi', 'deepseek'):
        path = source_root / 'tests' / 'fixtures' / ('provider_' + provider) / 'conformance-1.json'
        corpus = json.loads(path.read_text(encoding='utf-8'))
        case = next(row for row in corpus['cases']
                    if row['expect']['status'] == 'valid' and not row.get('config'))
        pairs.append({'provider': provider, 'spec': case['spec']})
    return pairs


def resolution_probe(root, pairs, size, repeats):
    """Real selected worker calls; freshness checks and cache restores stay real."""
    from queuetie.provider_trust import AuthorizedArtifact
    from queuetie.provider_configuration import ProviderConfiguration
    import queuetie.provider_resolution as resolution
    def operation():
        calls, captures = Counter(), Counter()
        discovery = 0
        original_execute = AuthorizedArtifact.execute
        original_capture = resolution.capture_artifact
        original_discover = ProviderConfiguration.discover
        def execute(handle, **kwargs):
            calls[kwargs['model_override']['provider']] += 1
            return original_execute(handle, **kwargs)
        def capture(candidate, **kwargs):
            captures[candidate.provider_id] += 1
            return original_capture(candidate, **kwargs)
        def discover(cfg):
            nonlocal discovery
            discovery += 1
            return original_discover(cfg)
        total_bytes = 0
        with invocation_fixture(root) as inv:
            with patch.object(AuthorizedArtifact, 'execute', execute), \
                 patch.object(resolution, 'capture_artifact', capture), \
                 patch.object(ProviderConfiguration, 'discover', discover):
                for number in range(size):
                    pair = pairs[number % len(pairs)]
                    report = inv.resolve(pair)
                    assert report.resolution.status == 'valid', report.to_dict()
                    assert report.resolution.model_override == pair
                    total_bytes += encoded_size(report.to_dict())
            info = inv.cache_info()
        assert dict(calls) == {pair['provider']: 1 for pair in pairs}
        assert set(captures) == {pair['provider'] for pair in pairs}
        closed = inv.cache_info()
        assert closed['entries'] == closed['retained_bytes'] == closed['providers'] == 0
        return dict(worker_calls=dict(calls), artifact_captures=dict(captures),
                    discovery_calls=discovery, output_bytes=total_bytes, cache=info,
                    closed_cache=closed)
    return dict(requests=size, requested_providers=[p['provider'] for p in pairs],
                samples=measure(operation, repeats))


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument('--source-root', type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument('--sizes', type=int, nargs='+', default=[256, 2048, 8192])
    parser.add_argument('--cache-sizes', type=int, nargs='+', default=[32, 128, 1024, 4096])
    parser.add_argument('--requests', type=int, nargs='+', default=[40, 160])
    parser.add_argument('--repeat', type=int, default=2)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args(argv)
    if (not 1 <= args.repeat <= 10 or any(not 4 <= n <= 16384 for n in args.sizes)
            or any(not 1 <= n <= 4096 for n in args.cache_sizes)
            or any(not 5 <= n <= 1024 for n in args.requests)):
        parser.error('bounded probes require repeat 1..10, sizes 4..16384, cache sizes 1..4096, requests 5..1024')
    if args.output.exists():
        parser.error('--output exists; use a new path to preserve evidence')
    source_root = args.source_root.resolve()
    package = source_root / 'src' / 'queuetie'
    if not (package / '__init__.py').is_file():
        parser.error('--source-root must contain src/queuetie')
    sys.path.insert(0, str(source_root / 'src'))
    import queuetie
    if Path(queuetie.__file__).resolve() != package / '__init__.py':
        parser.error('another queuetie installation was already imported')
    pairs = bundled_pairs(source_root)
    identity = {str(path.relative_to(source_root)): hashlib.sha256(path.read_bytes()).hexdigest()
                for path in sorted(package.rglob('*')) if path.is_file() and path.suffix in {'.py', '.json'}}
    with tempfile.TemporaryDirectory(prefix='qt model work ') as temporary:
        root = Path(temporary)
        result = dict(schema_version=1, python=platform.python_version(), platform=platform.platform(),
            machine=platform.machine(), source_root=str(source_root), source_sha256=identity,
            benchmark_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(), repeat=args.repeat,
            scope='Host Python allocations and bounded offline fixtures; not RSS, worker memory, service access, or a release speed threshold.',
            lookup=[lookup_probe(root, n, args.repeat) for n in args.cache_sizes],
            reports=[report_probe(root, n, args.repeat) for n in args.sizes],
            previews={name: preview_probe(spec, args.repeat) for name, spec in (
                ('ascii', 'x' * 16384), ('escape', '\x1b' * 16384), ('unicode', '🧠' * 4096))},
            resolution=[resolution_probe(root, pairs[:2], n, args.repeat) for n in args.requests])
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open('x', encoding='utf-8') as stream:
        json.dump(result, stream, ensure_ascii=True, indent=2)
        stream.write('\n')
    print(json.dumps(dict(output=str(args.output), sizes=args.sizes, requests=args.requests,
                          source_root=str(source_root))))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
