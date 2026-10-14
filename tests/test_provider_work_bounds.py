"""22.05: bounded cache indexing, selected loads and real cancellation cleanup."""
from __future__ import annotations

from collections import OrderedDict
from concurrent.futures import ThreadPoolExecutor
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from model_work_support import ROOT, probe
from queuetie.provider_artifacts import capture_artifact
from queuetie.provider_configuration import resolve_provider_configuration
from queuetie.provider_invocation import InvocationLimits
from queuetie.provider_limits import CancellationToken
from queuetie.provider_resolution import ProviderResolver
from queuetie.provider_trust import UserTrustStore
from test_provider_worker import source
from test_provider_worker_bounds import await_file, open_fds


class NoScan(OrderedDict):
    def items(self):
        raise AssertionError('cache lookup scanned all entries')

    def values(self):
        raise AssertionError('cache lookup scanned all values')

    def __iter__(self):
        raise AssertionError('cache lookup scanned all keys')


class ProviderWorkBoundsTests(unittest.TestCase):
    def test_cache_hits_and_misses_never_scan_even_at_maximum_capacity(self):
        with tempfile.TemporaryDirectory() as temporary:
            with probe.invocation_fixture(Path(temporary), max_entries=4096,
                                           max_bytes=64 * 1024 * 1024) as inv:
                seeds = [probe.seed_entry(inv, number) for number in range(4096)]
                inv._entries = NoScan(inv._entries)
                for number in (4095, 0, 2048, 4095):
                    key, report = inv._lookup(seeds[number])
                    self.assertEqual(key, inv._entries[key].key)
                    self.assertEqual(report.resolution.model_override['spec'], str(number))
                self.assertIsNone(inv._lookup('absent'))
                self.assertEqual(inv.cache_info()['entries'], 4096)
                self.assertEqual(inv.cache_info()['hits'], 4)
                self.assertEqual(inv.cache_info()['misses'], 1)

    def test_index_eviction_byte_count_and_cleanup_share_the_same_lifetime(self):
        with tempfile.TemporaryDirectory() as temporary:
            for limits in ({'max_entries': 3}, {'max_entries': 64, 'max_bytes': 2048},
                           {'max_entries': 0}, {'max_bytes': 0}):
                with self.subTest(limits=limits):
                    inv = probe.invocation_fixture(Path(temporary), **limits)
                    try:
                        seeds = []
                        for number in range(40):
                            seeds.append(probe.seed_entry(inv, number))
                            info = inv.cache_info()
                            self.assertLessEqual(info['entries'], info['limits']['max_entries'])
                            self.assertLessEqual(info['retained_bytes'], info['limits']['max_bytes'])
                            self.assertEqual(len(inv._seeds), info['entries'])
                            self.assertEqual(inv._seeds, {e.seed: key for key, e in inv._entries.items()})
                            self.assertEqual(info['retained_bytes'], sum(e.size for e in inv._entries.values()))
                        self.assertIsNone(inv._lookup(seeds[0]))
                        inv.clear_cache()
                        self.assertEqual(inv._seeds, {})
                        probe.seed_entry(inv, 100)
                        inv._invalidate()
                        self.assertEqual(inv._seeds, {})
                        self.assertEqual(inv.cache_info()['retained_bytes'], 0)
                    finally:
                        inv.close()
                    self.assertEqual(inv._seeds, {})
                    self.assertEqual(inv.cache_info()['providers'], 0)

    def test_index_preserves_lru_recency_and_detached_loaded_identity(self):
        with tempfile.TemporaryDirectory() as temporary:
            with probe.invocation_fixture(Path(temporary), max_entries=2) as inv:
                first = probe.seed_entry(inv, 0)
                second = probe.seed_entry(inv, 1)
                key, report = inv._lookup(first)
                report.resolution.description['nested'].append('mutated')
                third = probe.seed_entry(inv, 2)
                self.assertIsNone(inv._lookup(second))
                self.assertIsNotNone(inv._lookup(third))
                again_key, again = inv._lookup(first)
                self.assertEqual(again_key, key)
                self.assertEqual(again.resolution.description['nested'], [1, 2])
                self.assertEqual(inv.cache_info()['evictions'], 1)

    def test_bounded_real_provider_subsets_only_load_requested_code(self):
        with tempfile.TemporaryDirectory() as temporary:
            pairs = probe.bundled_pairs(ROOT)
            for requested in (pairs[:1], pairs[2:4], pairs):
                with self.subTest(providers=[pair['provider'] for pair in requested]):
                    record = probe.resolution_probe(Path(temporary), requested, 40, 1)['samples'][0]
                    self.assertEqual(record['worker_calls'], {p['provider']: 1 for p in requested})
                    self.assertEqual(set(record['artifact_captures']), {p['provider'] for p in requested})
                    self.assertEqual(sum(record['artifact_captures'].values()), 40)
                    self.assertEqual(record['discovery_calls'], 80)  # before AND after; no stale-hit shortcut
                    self.assertEqual(record['cache']['hits'], 40 - len(requested))
                    self.assertEqual(record['cache']['entries'], len(requested))
                    self.assertLessEqual(record['cache']['retained_bytes'], record['cache']['limits']['max_bytes'])
                    self.assertEqual(record['closed_cache']['entries'], 0)
                    self.assertLess(record['output_bytes'], 40 * 32768)

    def test_cancelled_real_worker_reaps_and_closes_after_cache_churn(self):
        with tempfile.TemporaryDirectory(prefix='qt cancelled model budget ') as temporary:
            root = Path(temporary)
            project = root / 'project'; project.mkdir(mode=0o700)
            plugins = project / 'plugins'; plugins.mkdir(mode=0o700)
            marker = root / 'entered-parse'
            path = plugins / 'fixture.py'
            path.write_text(source("if raw_spec == 'hang':\n"
                "    open(config['marker'], 'w').write('READY')\n"
                "    import time\n    time.sleep(60)\n"
                "return ModelSpecResult({'raw': raw_spec})"), encoding='utf-8')
            cfg = resolve_provider_configuration(project_root=project,
                environment={'HOME': str(root / 'home'), 'XDG_CONFIG_HOME': str(root / 'config')},
                project={'discovery': {'include_user': False, 'include_entry_points': False,
                                       'directories': ['plugins']},
                         'settings': {'fixture': {'marker': str(marker)}},
                         'limits': {'timeout_seconds': 5}})
            store = UserTrustStore(root / 'trust', project)
            candidate = next(c for c in cfg.registry(cfg.discover()).candidates if c.provider_id == 'fixture')
            store.approve(capture_artifact(candidate, project_root=project))
            before = open_fds()
            token = CancellationToken()
            with ProviderResolver(cfg, store).invocation(limits=InvocationLimits(max_entries=3)) as inv:
                for number in range(8):
                    self.assertEqual(inv.resolve({'provider': 'fixture', 'spec': str(number)}).resolution.status, 'valid')
                self.assertEqual(inv.cache_info()['entries'], 3)
                self.assertEqual(inv.cache_info()['evictions'], 5)
                with ThreadPoolExecutor(1) as pool:
                    future = pool.submit(inv.resolve, {'provider': 'fixture', 'spec': 'hang'}, cancellation=token)
                    try:
                        self.assertEqual(await_file(marker), 'READY')
                    finally:
                        token.cancel()
                    result = future.result(timeout=15)
                self.assertEqual(result.resolution.reason, 'worker_cancelled')
                self.assertIsNone(result.resolution.description)
                worker = result.provenance['worker']
                self.assertTrue(worker['cleanup']['leader_reaped'])
                self.assertEqual(worker['cleanup']['errors'], [])
                with self.assertRaises(ChildProcessError):
                    os.waitpid(worker['pid'], os.WNOHANG)
                with patch.object(type(cfg), 'discover', side_effect=AssertionError('cancelled work')):
                    self.assertEqual(inv.resolve({'provider': 'fixture', 'spec': '0'}, cancellation=token).resolution.reason,
                                     'worker_cancelled')
            self.assertEqual(open_fds(), before)
            self.assertEqual(inv.cache_info()['entries'], 0)
            self.assertEqual(inv.cache_info()['retained_bytes'], 0)
            self.assertEqual(inv._seeds, {})
