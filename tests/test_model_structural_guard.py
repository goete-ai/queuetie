"""Positive controls: the acceptance guard must detect real forbidden actions."""
from __future__ import annotations

from importlib import metadata
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from model_structural_support import BROKEN_PROVIDER, ProviderTripwire


class ModelStructuralGuardTests(unittest.TestCase):
    def _guard(self, base, *, startup_directory=None):
        project = base/'project'; project.mkdir()
        package = base/'installation/queuetie'; package.mkdir(parents=True)
        return ProviderTripwire(project, base/'guard', env=dict(os.environ),
                                package_directory=package, startup_directory=startup_directory)

    def _child(self, guard, code):
        env = guard.prepare('probe')
        with subprocess.Popen([sys.executable, '-c', code], env=env, cwd=guard.project,
                              stdout=subprocess.PIPE, stderr=subprocess.PIPE) as process:
            stdout, stderr = process.communicate(timeout=15)
            return env, process.pid, process.returncode, stdout, stderr

    def _rejected(self, snippets):
        for code in snippets:
            with self.subTest(code=code), tempfile.TemporaryDirectory() as directory:
                with self._guard(Path(directory)) as guard:
                    env, pid, code_, stdout, stderr = self._child(guard, code)
                    self.assertNotEqual(code_, 0)
                    self.assertIn(b'structural acceptance forbids provider work', stderr)
                    self.assertTrue((guard.sandbox/'attempts.jsonl').is_file())
                    with self.assertRaises(AssertionError):
                        guard.receipt(env, pid)

    def test_guard_receipt_is_bound_to_each_actual_process_and_invocation(self):
        with tempfile.TemporaryDirectory() as directory, self._guard(Path(directory)) as guard:
            first_env, first_pid, code, _, _ = self._child(guard, 'pass')
            self.assertEqual(code, 0)
            self.assertTrue(guard.receipt(first_env, first_pid)['active'])
            second_env, second_pid, code, _, _ = self._child(guard, 'pass')
            self.assertEqual(code, 0)
            self.assertNotEqual(first_env['QT_STRUCTURAL_TOKEN'], second_env['QT_STRUCTURAL_TOKEN'])
            self.assertTrue(guard.receipt(second_env, second_pid)['active'])
            with self.assertRaises(AssertionError):
                guard.receipt(first_env, second_pid)
            self.assertTrue(guard.unchanged_candidates())

    def test_plain_and_fromlist_provider_imports_are_detected(self):
        self._rejected(['import queuetie.provider_plugins', 'from queuetie import provider_plugins',
                        'import broken_native_1308', 'import qt_native_broken'])

    def test_relative_and_absolute_dynamic_imports_are_detected(self):
        self._rejected(["import importlib; importlib.import_module('queuetie.provider_plugins')",
                        "import importlib; importlib.import_module('.provider_plugins', 'queuetie')",
                        "__import__('provider_plugins', globals(), locals(), ['anything'])"])

    def test_file_load_scan_and_direct_execution_are_detected(self):
        directory = "os.path.join(os.environ['XDG_CONFIG_HOME'], 'queuetie', 'providers')"
        self._rejected([
            'import os; os.listdir('+directory+')',
            'import os; list(os.scandir('+directory+'))',
            'import os; open(os.path.join('+directory+", '"+BROKEN_PROVIDER+".py')).read()",
            'import os; exec(compile("pass", os.path.join('+directory+", 'x.py'), 'exec'))",
            'import os, runpy; runpy.run_path(os.path.join('+directory+", '"+BROKEN_PROVIDER+".py'))",
        ])

    def test_filtered_and_unfiltered_entrypoint_discovery_are_detected(self):
        self._rejected(["from importlib.metadata import entry_points; entry_points(group='queuetie.providers')",
                        'from importlib.metadata import entry_points; entry_points()'])

    def test_network_resolution_is_rejected_before_external_access(self):
        self._rejected(["import socket; socket.getaddrinfo('example.invalid', 443)"])

    def test_candidate_fixtures_include_real_entrypoint_metadata_and_all_locations(self):
        with tempfile.TemporaryDirectory() as directory, self._guard(Path(directory)) as guard:
            points = [e for d in metadata.distributions(path=[str(guard.sandbox)]) for e in d.entry_points]
            self.assertEqual([(e.name, e.group, e.value) for e in points],
                             [(BROKEN_PROVIDER, 'queuetie.providers', 'qt_native_broken:plugin')])
            self.assertEqual({c['role'] for c in guard.candidates}, {'project','user','bundled','entry_point'})
            self.assertFalse((guard.sandbox/'candidate-executed').exists())

    def test_failed_startup_cannot_reuse_an_earlier_receipt(self):
        with tempfile.TemporaryDirectory() as directory, self._guard(Path(directory)) as guard:
            env, pid, code, _, _ = self._child(guard, 'pass')
            self.assertEqual(code, 0)
            guard.receipt(env, pid)
            (guard.startup_directory/'sitecustomize.py').write_text("raise RuntimeError('startup failed')\n")
            env, pid, code, _, stderr = self._child(guard, 'pass')
            self.assertEqual(code, 0)  # Python continues after a bad sitecustomize.
            self.assertIn(b'startup failed', stderr)
            with self.assertRaises(AssertionError):
                guard.receipt(env, pid)

    def test_existing_startup_hook_is_never_replaced(self):
        with tempfile.TemporaryDirectory() as directory:
            base = Path(directory); startup = base/'startup'; startup.mkdir()
            hook = startup/'sitecustomize.py'; hook.write_text('# owned by someone else\n')
            with self.assertRaises(FileExistsError):
                with self._guard(base, startup_directory=startup):
                    self.fail('existing hook was accepted')
            self.assertEqual(hook.read_text(), '# owned by someone else\n')
            self.assertFalse((base/'project/.queuetie/providers').exists())

    def test_existing_provider_is_preserved_when_fixture_setup_fails(self):
        with tempfile.TemporaryDirectory() as directory:
            guard = self._guard(Path(directory))
            provider = guard.package_directory/'provider_plugins'/(BROKEN_PROVIDER+'.py')
            provider.parent.mkdir(); provider.write_text('# not a test fixture\n')
            with self.assertRaises(FileExistsError):
                with guard:
                    self.fail('existing provider was replaced')
            self.assertEqual(provider.read_text(), '# not a test fixture\n')
            self.assertFalse((guard.project/'.queuetie/providers').exists())
            self.assertFalse((guard.startup_directory/'sitecustomize.py').exists())

    def test_fixture_cleanup_happens_after_workflow_failure(self):
        with tempfile.TemporaryDirectory() as directory:
            guard = self._guard(Path(directory))
            with self.assertRaisesRegex(RuntimeError, 'failure in workflow'):
                with guard:
                    raise RuntimeError('failure in workflow')
            self.assertFalse((guard.package_directory/'provider_plugins').exists())
            self.assertFalse((guard.project/'.queuetie/providers').exists())
            self.assertFalse((guard.startup_directory/'sitecustomize.py').exists())
