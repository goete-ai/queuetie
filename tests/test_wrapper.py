"""Exercise the real Bash entrypoint and isolated venv setup, not a mocked wrapper."""
from __future__ import annotations
import json
from queuetie import __version__
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

SOURCE = Path(__file__).resolve().parents[1]
from first_execution import setUpModule  # first executions get the scan allowance (44.09)


class WrapperTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory(prefix='queuetie wrapper tests ')
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.source = self.root / 'source with spaces'
        self.source.mkdir()
        shutil.copytree(SOURCE / 'src', self.source / 'src', ignore=shutil.ignore_patterns('__pycache__'))
        (self.source / 'scripts').mkdir()
        shutil.copy2(SOURCE / 'scripts/bootstrap.py', self.source / 'scripts/bootstrap.py')
        for name in ('queuetie', 'requirements.txt'):
            shutil.copy2(SOURCE / name, self.source / name)
        self.project = self.root / 'project with spaces'
        self.project.mkdir()
        self.wrapper = self.source / 'queuetie'
        self.env = dict(os.environ, QUEUETIE_PYTHON=sys.executable, PIP_NO_INDEX='1')
        self.env.pop('QUEUETIE_VENV', None)

    def invoke(self, *args, expected=0, executable=None, env=None):
        result = subprocess.run([str(executable or self.wrapper), *args], cwd=self.project,
                                env=env or self.env, text=True, capture_output=True, timeout=90)
        self.assertEqual(result.returncode, expected, result.stdout + result.stderr)
        return result

    def test_bootstrap_is_offline_and_reuses_venv_without_touching_marker(self):
        first = self.invoke('--version')
        self.assertEqual(first.stdout.strip(), f'queuetie {__version__}')
        self.assertIn('creating virtual environment', first.stderr)
        marker = self.source / '.venv/.queuetie-bootstrap.json'
        before = (marker.read_bytes(), marker.stat().st_mtime_ns,
                  (self.source / '.venv/pyvenv.cfg').stat().st_mtime_ns)
        second = self.invoke('--version')
        self.assertEqual(second.stdout, first.stdout)
        self.assertNotIn('creating virtual environment', second.stderr)
        self.assertEqual(before, (marker.read_bytes(), marker.stat().st_mtime_ns,
                                 (self.source / '.venv/pyvenv.cfg').stat().st_mtime_ns))

    def test_wrapper_uses_callers_cwd_and_forwards_arguments_and_exit_status(self):
        self.invoke('init')
        self.invoke('add', '01.01', '--title', 'Quoted café title')
        status = json.loads(self.invoke('status', '01.01', '--json').stdout)['data']
        self.assertEqual(status['title'], 'Quoted café title')
        self.assertFalse((self.source / 'TASKS.md').exists())
        self.invoke('done', '01.01', expected=2)
        self.invoke('done', '01.01', '--message', 'Argument with spaces and café.')
        self.invoke('check', '--generated')
        journal = (self.project / 'DONE.md').read_bytes()
        self.invoke('add', '01.02', '--title', 'Remove through Bash')
        self.invoke('remove', '01.02', '--dry-run')
        self.invoke('remove', '01.02')
        self.invoke('remove', '01.01', '--allow-done')
        self.assertEqual((self.project / 'DONE.md').read_bytes(), journal)
        self.assertEqual(json.loads(self.invoke('status', '01.01', '--json').stdout)['data']['status'], 'removed')
        self.invoke('sync')
        self.invoke('check', '--generated')
        error = self.invoke('complete', '01.01', '--no-message', expected=2)
        self.assertIn("invalid choice: 'complete'", error.stderr)
        self.assertNotIn('retired', error.stderr)

    def test_symlinked_wrapper_and_custom_venv_paths_work(self):
        bin_dir = self.root / 'bin'
        bin_dir.mkdir()
        link = bin_dir / 'queuetie'
        link.symlink_to(Path('../source with spaces/queuetie'))
        env = dict(self.env, QUEUETIE_VENV=str(self.root / 'env with spaces'))
        self.invoke('init', executable=link, env=env)
        self.assertTrue((self.root / 'env with spaces/bin/python').exists())
        self.assertFalse((self.source / '.venv').exists())
        self.assertTrue((self.project / 'TASKS.md').exists())

    def test_simultaneous_bootstraps_create_one_environment(self):
        children = [subprocess.Popen([str(self.wrapper), '--version'], cwd=self.project, env=self.env,
                                     stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True) for _ in range(3)]
        outputs = []
        try:
            for child in children:
                out, err = child.communicate(timeout=90)
                self.assertEqual(child.returncode, 0, out + err)
                self.assertEqual(out.strip(), f'queuetie {__version__}')
                outputs.append(err)
        finally:
            for child in children:
                if child.poll() is None:
                    child.kill()
                    child.communicate()
        self.assertEqual(sum(o.count('creating virtual environment') for o in outputs), 1)
        self.assertTrue((self.source / '.venv/.queuetie-bootstrap.json').is_file())

    def test_failed_dependency_install_does_not_dispatch_or_mark_setup_successful(self):
        self.invoke('--version')
        marker = self.source / '.venv/.queuetie-bootstrap.json'
        before = marker.read_bytes()
        (self.source / 'requirements.txt').write_text('queuetie-impossible-fixture-dependency==0\n')
        result = self.invoke('init', expected=2)
        self.assertIn('setup failed', result.stderr)
        self.assertFalse((self.project / 'TASKS.md').exists())
        self.assertEqual(marker.read_bytes(), before)

    def test_comment_only_requirements_change_does_not_recreate_environment(self):
        self.invoke('--version')
        marker = self.source / '.venv/.queuetie-bootstrap.json'
        before = json.loads(marker.read_text())
        cfg = self.source / '.venv/pyvenv.cfg'
        timestamp = cfg.stat().st_mtime_ns
        (self.source / 'requirements.txt').write_text('# A harmless dependency-free change\n')
        self.invoke('--version')
        after = json.loads(marker.read_text())
        self.assertNotEqual(before['requirements_sha256'], after['requirements_sha256'])
        self.assertEqual(cfg.stat().st_mtime_ns, timestamp)

    def test_project_files_and_ambient_pythonpath_cannot_shadow_the_product(self):
        (self.project / 'queuetie.py').write_text('raise SystemExit(97)\n')
        poison = self.root / 'ambient Python path'
        poison.mkdir()
        (poison / 'json.py').write_text('raise SystemExit(96)\n')
        env = dict(self.env, PYTHONPATH=str(poison))
        result = self.invoke('--version', env=env)
        self.assertEqual(result.stdout.strip(), f'queuetie {__version__}')

    def test_missing_python_fails_clearly_without_creating_a_venv(self):
        env = dict(self.env, QUEUETIE_PYTHON='queuetie-no-such-python')
        result = self.invoke('--version', expected=2, env=env)
        self.assertIn('Python 3.11+ not found', result.stderr)
        self.assertFalse((self.source / '.venv').exists())

    def test_non_environment_directory_is_not_overwritten(self):
        env_path = self.root / 'valuable directory'
        env_path.mkdir()
        (env_path / 'keep.txt').write_text('Do not delete user files.')
        result = self.invoke('--version', expected=2, env=dict(self.env, QUEUETIE_VENV=str(env_path)))
        self.assertIn('refusing to overwrite', result.stderr)
        self.assertEqual((env_path / 'keep.txt').read_text(), 'Do not delete user files.')


if __name__ == '__main__':
    unittest.main()
