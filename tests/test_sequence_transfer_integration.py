"""25.02 internal engine under actual source, launcher and installed interpreters."""
from pathlib import Path
import os
import subprocess
import sys
import tarfile
import tempfile
import unittest

from sequence_transfer_scenario import run_scenario

SOURCE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SOURCE / 'scripts'))
from release_support import FIRST_LAUNCH_TIMEOUT, copy_sources, clean_environment, first_executions_timeout
from first_execution import setUpModule  # first executions get the scan allowance (44.09)


class SequenceTransferIntegrationTests(unittest.TestCase):
    def run_command(self, command, cwd, env, timeout=120):
        result = subprocess.run(list(map(str, command)), cwd=cwd, env=env, text=True,
                                capture_output=True, timeout=timeout)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        return result

    def test_source_interpreter_workflow(self):
        with tempfile.TemporaryDirectory(prefix='qt transfer source ') as directory:
            report = run_scenario(sys.executable, Path(directory) / 'project',
                                  env=dict(os.environ, PYTHONPATH=str(SOURCE / 'src')))
            self.assertTrue(report['passed'])
            self.assertEqual(Path(report['engine_origin']), SOURCE / 'src/queuetie/sequence_transfer_operations.py')

    def test_fresh_and_reused_wrapper_interpreter_workflow(self):
        with tempfile.TemporaryDirectory(prefix='qt transfer wrapper ') as directory:
            root = Path(directory); source = root / 'source with spaces'
            copy_sources(SOURCE, source)
            env = clean_environment(python=sys.executable)
            self.run_command([source / 'queuetie', '--version'], root, env, timeout=FIRST_LAUNCH_TIMEOUT)
            marker = source / '.venv/.queuetie-bootstrap.json'
            stamp = marker.read_bytes(), marker.stat().st_mtime_ns
            for name in ('fresh project', 'reused project'):
                report = run_scenario(source / '.venv/bin/python', root / name,
                                      env=dict(env, PYTHONPATH=str(source / 'src')))
                self.assertTrue(report['passed'])
                self.assertEqual(Path(report['engine_origin']).resolve(), (source / 'src/queuetie/sequence_transfer_operations.py').resolve())
                self.run_command([source / 'queuetie', '--root', root / name,
                                  'check', '--generated', '--strict-evidence'], root, env)
            self.assertEqual((marker.read_bytes(), marker.stat().st_mtime_ns), stamp)

    def test_sdist_built_wheel_installed_offline_without_source_pythonpath(self):
        # Missing infrastructure is a failure, not a quietly skipped requirement.
        with tempfile.TemporaryDirectory(prefix='qt transfer wheel ') as directory:
            root = Path(directory); source = root / 'source'
            copy_sources(SOURCE, source)
            env = clean_environment(python=sys.executable)
            output = root / 'dist'; output.mkdir()
            self.run_command([sys.executable, '-c', 'from setuptools.build_meta import build_sdist; '
                              'import sys; build_sdist(sys.argv[1])', output], source, env)
            archive, = output.glob('*.tar.gz')
            unpacked = root / 'unpacked'; unpacked.mkdir()
            with tarfile.open(archive) as data:
                # Match the project's Python 3.11-compatible safe extraction.
                for member in data.getmembers():
                    relative = Path(member.name)
                    self.assertFalse(relative.is_absolute())
                    self.assertNotIn('..', relative.parts)
                    self.assertTrue(member.isdir() or member.isfile())
                    target = unpacked / relative
                    if member.isdir():
                        target.mkdir(parents=True, exist_ok=True)
                    else:
                        target.parent.mkdir(parents=True, exist_ok=True)
                        target.write_bytes(data.extractfile(member).read())
                        target.chmod(member.mode & 0o777)
            delivered, = unpacked.iterdir()
            self.run_command([sys.executable, '-c', 'from setuptools.build_meta import build_wheel; '
                              'import sys; build_wheel(sys.argv[1])', output], delivered, env)
            wheel, = output.glob('*.whl')
            installed = root / 'isolated environment'
            self.run_command([sys.executable, '-m', 'venv', installed], root, env, timeout=first_executions_timeout(1))
            python = installed / 'bin/python'
            self.run_command([python, '-m', 'pip', 'install', '--disable-pip-version-check',
                              '--no-index', '--no-deps', wheel], root, env, timeout=first_executions_timeout(1))
            report = run_scenario(python, root / 'installed project', env=env)
            self.assertTrue(report['passed'])
            self.assertTrue(Path(report['engine_origin']).resolve().is_relative_to(Path(installed).resolve()))
            self.assertIn('site-packages', report['engine_origin'])
            # The installed entry point's first execution (44.08).
            self.run_command([installed / 'bin/queuetie', '--root', root / 'installed project',
                              'check', '--generated', '--strict-evidence'], root, env,
                             timeout=first_executions_timeout(1))
