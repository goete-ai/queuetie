"""22.05: linear emitted-report work and bounded adversarial-string previews."""
from __future__ import annotations

from contextlib import ExitStack
import json
import os
from pathlib import Path
import random
import shutil
import subprocess
import sys
import tempfile
import tracemalloc
import unittest
from unittest.mock import patch

from model_work_support import ROOT, probe
from model_structural_support import ProviderTripwire
from queuetie.catalogue import Task
from queuetie.model_checks import check_model_requests
from queuetie.model_inspection import _request_rows, resolve_model_report
from queuetie.model_presentation import COMPACT_SPEC_LIMIT, model_text


def reference_compact(pair):
    """Independent frozen presentation spelling, not an optimized work budget."""
    encoded = json.dumps(pair['spec'], ensure_ascii=True)
    if len(encoded) > COMPACT_SPEC_LIMIT:
        pieces, size = [], 2
        for char in pair['spec']:
            token = json.dumps(char, ensure_ascii=True)[1:-1]
            if size + len(token) > COMPACT_SPEC_LIMIT:
                break
            pieces.append(token)
            size += len(token)
        encoded = '"' + ''.join(pieces) + '" ... (truncated)'
    return pair['provider'] + ' ' + encoded


class ModelWorkBoundsTests(unittest.TestCase):
    def test_compact_encoder_never_receives_the_full_adversarial_spec(self):
        for spec in ('x' * 16384, '\x1b' * 16384, '🧠' * 4096,
                     ('\r\n\t<!-- --> ${HOME} `\\"\u202e' * 400)):
            with self.subTest(prefix=repr(spec[:8])):
                pair = dict(provider='x' * 64, spec=spec)
                expected = reference_compact(pair)
                lengths = []
                original = json.dumps
                def encode(value, **kwargs):
                    if type(value) is str:
                        lengths.append(len(value))
                    return original(value, **kwargs)
                with patch('queuetie.model_presentation.json.dumps', encode):
                    actual = model_text(pair, compact=True)
                self.assertEqual(actual, expected)
                self.assertLessEqual(max(lengths), COMPACT_SPEC_LIMIT)
                self.assertLessEqual(sum(lengths), 2 * COMPACT_SPEC_LIMIT)
                self.assertLessEqual(len(actual), 64 + 1 + COMPACT_SPEC_LIMIT + len(' ... (truncated)'))
                self.assertTrue(actual.isascii())
                self.assertNotIn('\x1b', actual)
                self.assertEqual(json.loads(model_text(pair).split(' ', 1)[1]), spec)

    def test_compact_display_preserves_every_escape_at_clipping_boundaries(self):
        rng = random.Random(2205)
        alphabet = ['x', ' ', 'é', '🧠', '\u0301', '\x1b', '\r', '\n', '\t', '\\', '"', '\u202e', '<', '>']
        for size in range(110):
            for char in (rng.choice(alphabet), 'x'):
                pair = dict(provider='fixture', spec=char * size + ''.join(rng.choices(alphabet, k=7)))
                self.assertEqual(model_text(pair, compact=True), reference_compact(pair))

    def test_walker_preserves_paths_and_never_enters_provider_data_or_metadata(self):
        decoy = {'model_override': {'provider': 'not_a_request', 'spec': 'data'}}
        report = {'items': [{'task': '01.1', 'model_override': None, 'metadata': decoy,
                            'model_resolution': {'description': decoy}},
                           {'unit_model': {'status': 'mixed', 'model_override': None,
                            'members': [{'task': '01.2', 'model_override': {'provider': 'fixture', 'spec': 'x'}}]}}]}
        rows = list(_request_rows(report))
        self.assertEqual([(path, aggregate) for _, path, aggregate in rows],
            [('data.items[0]', False), ('data.items[1].unit_model', True),
             ('data.items[1].unit_model.members[0]', False)])
        self.assertIs(rows[0][0], report['items'][0])
        self.assertIs(rows[2][0], report['items'][1]['unit_model']['members'][0])

    def test_wide_walker_retains_a_depth_frontier_not_every_sibling_path(self):
        # Input allocation is outside the measurement. This generous byte guard
        # distinguishes a lazy frontier from thousands of retained path tuples;
        # it is not a Python/RSS throughput threshold.
        report = [{'model_override': None} for _ in range(16384)]
        tracemalloc.start()
        walker = _request_rows(report)
        try:
            row, path, _ = next(walker)
            _, peak = tracemalloc.get_traced_memory()
            self.assertIs(row, report[0])
            self.assertEqual(path, 'data[0]')
        finally:
            walker.close()
            tracemalloc.stop()
        self.assertLess(peak, 128 * 1024)

    def test_pathless_deep_walk_does_not_construct_unused_paths(self):
        leaf = {'model_override': None}
        report = leaf
        for _ in range(2048):
            report = {'child': report}
        with patch('queuetie.model_inspection._request_path', side_effect=AssertionError('unused path'), create=True):
            rows = list(_request_rows(report, paths=False))
        self.assertEqual(rows, [(leaf, '', False)])
        self.assertEqual(next(_request_rows(report))[1], 'data' + '.child' * 2048)

    def test_decoration_disables_path_work_and_does_not_mutate_the_raw_input(self):
        import queuetie.model_inspection as inspection
        report = [{'task': f'01.{i:05d}', 'model_override': None} for i in range(4096)]
        options = []
        original = inspection._request_rows
        def walk(value, **kwargs):
            options.append(kwargs.get('paths', True))
            return original(value, **kwargs)
        with patch.object(inspection, '_request_rows', walk):
            result = resolve_model_report(None, report)
        self.assertEqual(options, [False])
        self.assertNotIn('model_resolution', report[0])
        result[0]['model_resolution']['diagnostics'].append('not source')
        self.assertEqual(result[1]['model_resolution']['diagnostics'], [])

    def test_absent_report_output_is_linear_in_complete_emitted_rows(self):
        sizes = []
        for count in (1024, 2048):
            report = [{'task': f'01.{i:05d}', 'model_override': None} for i in range(count)]
            result = resolve_model_report(None, report)
            self.assertEqual(len(result), count)
            self.assertTrue(all(row['model_resolution']['status'] == 'not_applicable' for row in result))
            sizes.append(probe.encoded_size(result))
        self.assertEqual(sizes[1] - 1, 2 * (sizes[0] - 1))

    def test_large_unit_sets_read_each_member_once_and_build_each_unit_once(self):
        with tempfile.TemporaryDirectory() as temporary:
            for size in (1024, 4096):
                for group_size in (1, 32, size):
                    with self.subTest(size=size, group_size=group_size):
                        tracker = probe.tracker_fixture(Path(temporary), size, group_size=group_size,
                            pair={'provider': 'fixture', 'spec': '\u202e<!-- -->\r\n${UNCHANGED}'})
                        reads = []
                        original = Task.model_override.fget
                        def request(task):
                            reads.append(task.id)
                            return original(task)
                        with patch.object(Task, 'model_override', property(request)), \
                             patch.object(tracker, 'unit_model', wraps=tracker.unit_model) as calls:
                            report = check_model_requests(tracker, single_model_units=True)
                        self.assertEqual(reads, list(tracker.tasks))
                        self.assertEqual(calls.call_count, len(tracker.units))
                        self.assertEqual(sum(len(r['unit_model']['members']) for r in report['units']), size)
                        self.assertEqual(report['counts']['units'], len(tracker.units))
                        self.assertEqual(report['counts']['unit_states']['uniform'], len(tracker.units))
                        members = [member for row in report['units'] for member in row['unit_model']['members']]
                        self.assertEqual(sum(row['complete'] for row in members), (size + 6) // 7)
                        self.assertLess(probe.encoded_size(report), size * 1024 + 4096)

    def test_large_basic_commands_never_import_scan_or_execute_provider_services(self):
        from queuetie.operations import initialize
        with tempfile.TemporaryDirectory(prefix='qt basic model budget ') as temporary:
            base = Path(temporary)
            project = base / 'project'
            project.mkdir()
            package = base / 'installation' / 'queuetie'
            shutil.copytree(ROOT / 'src' / 'queuetie', package)
            (project / 'TASKS.md').write_text(probe.catalogue(1024, group_size=32,
                pair={'provider': 'codex', 'spec': 'opaque ${RAW}\u202e'}), encoding='utf-8')
            initialize(project)
            env = dict(os.environ, PYTHONPATH=str(package.parent))
            with ProviderTripwire(project, base / 'guard', env=env, package_directory=package) as guard:
                for arguments in (('status', '--all'), ('status', '01.00001', '--context'),
                                  ('plan', '--next', '16'), ('next',), ('check', '--generated'),
                                  ('check', '--single-model-units')):
                    with self.subTest(argv=arguments):
                        settings = guard.prepare('large-basic')
                        argv = [sys.executable, '-B', '-m', 'queuetie', '--root', str(project),
                                *arguments, '--json']
                        with subprocess.Popen(argv, cwd=project, env=settings,
                                stdout=subprocess.PIPE, stderr=subprocess.PIPE) as process:
                            stdout, stderr = process.communicate(timeout=60)
                        self.assertEqual(process.returncode, 0, stderr.decode(errors='replace'))
                        self.assertEqual(stderr, b'')
                        self.assertTrue(json.loads(stdout)['ok'])
                        self.assertLess(len(stdout), 1024 * 16384)
                        self.assertTrue(guard.receipt(settings, process.pid)['active'])
                self.assertTrue(guard.unchanged_candidates())
                self.assertFalse((guard.sandbox / 'attempts.jsonl').exists())
                self.assertFalse((guard.sandbox / 'candidate-executed').exists())

    def test_public_model_check_deduplicates_after_capturing_complete_rows(self):
        from queuetie.provider_configuration import ProviderConfiguration
        from queuetie.provider_resolution import ProviderResolver
        from queuetie.provider_trust import AuthorizedArtifact, UserTrustStore
        import queuetie.provider_resolution as resolution
        with tempfile.TemporaryDirectory(prefix='qt catalogue resolution budget ') as temporary:
            root = Path(temporary)
            inv = probe.invocation_fixture(root)
            self.addCleanup(inv.close)
            cfg, store = inv._resolver.configuration, inv._resolver.trust_store
            pair = probe.bundled_pairs(ROOT)[0]
            tracker = probe.tracker_fixture(root / 'project', 256, group_size=32, pair=pair)
            calls, captures = [], []
            original_execute = AuthorizedArtifact.execute
            original_capture = resolution.capture_artifact
            def execute(handle, **kwargs):
                calls.append(kwargs['model_override'].copy())
                return original_execute(handle, **kwargs)
            def capture(candidate, **kwargs):
                captures.append(candidate.provider_id)
                return original_capture(candidate, **kwargs)
            with ExitStack() as stack:
                stack.enter_context(patch('queuetie.provider_configuration.capture_provider_configuration', return_value=cfg))
                stack.enter_context(patch.object(UserTrustStore, 'from_user_environment', return_value=store))
                stack.enter_context(patch.object(ProviderResolver, 'invocation', return_value=inv))
                stack.enter_context(patch.object(AuthorizedArtifact, 'execute', execute))
                stack.enter_context(patch.object(resolution, 'capture_artifact', capture))
                report = check_model_requests(tracker, models=True, single_model_units=True)
            self.assertEqual(calls, [pair])
            self.assertEqual(captures, [pair['provider']] * 256)
            self.assertEqual(report['counts']['resolutions']['valid'], 256)
            self.assertEqual(report['counts']['distinct_requests'], 1)
            self.assertEqual(report['counts']['units'], 8)
            self.assertEqual(inv.cache_info()['hits'], 255)
            self.assertEqual(inv.cache_info()['entries'], 0)
            self.assertTrue(inv.cache_info()['closed'])
            self.assertEqual([row['model_override'] for row in report['tasks']], [pair] * 256)
            self.assertLess(probe.encoded_size(report), 256 * 32768)
            report['tasks'][0]['model_resolution']['description']['requested']['model'] = 'tampered'
            self.assertNotEqual(report['tasks'][1]['model_resolution']['description']['requested']['model'], 'tampered')
            self.assertEqual(tracker.tasks['01.00000'].model_override, pair)
