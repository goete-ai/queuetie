"""27.05 connected lifecycle through source, launchers and the verified offline wheel."""
from pathlib import Path
import subprocess
import sys
import tarfile
import tempfile
import unittest

from planning_lifecycle_scenario import run_scenario
from test_planning_lifecycle_qualification import qualified

SOURCE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SOURCE / 'scripts'))
from release_support import (FIRST_LAUNCH_TIMEOUT, clean_environment, copy_sources, digest, manifest,
                             first_executions_timeout)
from first_execution import setUpModule  # first executions get the scan allowance (44.09)


class PlanningLifecycleInstallationTests(unittest.TestCase):
    def command(self, argv, *, cwd, env, timeout=120):
        result = subprocess.run(list(map(str, argv)), cwd=cwd, env=env, text=True,
                                capture_output=True, timeout=timeout)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        return result

    def test_connected_lifecycle_from_fresh_and_reused_launcher(self):
        with tempfile.TemporaryDirectory(prefix='qt 27.05 launcher ') as directory:
            root = Path(directory)
            source = root / 'fresh source with spaces'
            copy_sources(SOURCE, source)
            env = clean_environment(python=sys.executable)
            self.command([source / 'queuetie', '--version'], cwd=root, env=env, timeout=FIRST_LAUNCH_TIMEOUT)
            marker = source / '.venv/.queuetie-bootstrap.json'
            original = marker.read_bytes(), marker.stat().st_mtime_ns
            for name in ('fresh lifecycle', 'reused lifecycle'):
                with self.subTest(installation=name):
                    report = run_scenario([source / 'queuetie'], source / '.venv/bin/python',
                                          root / name, fixtures=source / 'tests',
                                          env=dict(env, PYTHONPATH=str(source / 'src')))
                    qualified(self, report)
                    self.assertEqual(Path(report['operation_origin']).resolve(), (source / 'src/queuetie/commitments.py').resolve())
            self.assertEqual((marker.read_bytes(), marker.stat().st_mtime_ns), original)

    def test_connected_lifecycle_from_offline_sdist_built_wheel(self):
        with tempfile.TemporaryDirectory(prefix='qt 27.05 installed ') as directory:
            root = Path(directory)
            source = root / 'source'
            copy_sources(SOURCE, source)
            env = clean_environment(python=sys.executable)
            dist = root / 'dist'
            dist.mkdir()
            self.command([sys.executable, '-c', 'from setuptools.build_meta import build_sdist; '
                          'import sys; build_sdist(sys.argv[1])', dist], cwd=source, env=env)
            archive, = dist.glob('*.tar.gz')
            unpacked = root / 'fresh extraction'
            unpacked.mkdir()
            with tarfile.open(archive) as stream:
                top = Path(stream.getmembers()[0].name).parts[0]
                for relative, expected in manifest(source).items():
                    member = stream.getmember(top + '/' + relative)
                    self.assertEqual(digest(stream.extractfile(member).read()), expected['sha256'], relative)
                    self.assertEqual(member.mode & 0o777, expected['mode'], relative)
                for member in stream.getmembers():
                    relative = Path(member.name)
                    self.assertFalse(relative.is_absolute())
                    self.assertNotIn('..', relative.parts)
                    self.assertTrue(member.isdir() or member.isfile())
                    target = unpacked / relative
                    if member.isdir():
                        target.mkdir(parents=True, exist_ok=True)
                    else:
                        target.parent.mkdir(parents=True, exist_ok=True)
                        target.write_bytes(stream.extractfile(member).read())
                        target.chmod(member.mode & 0o777)
            delivered, = unpacked.iterdir()
            self.command([sys.executable, '-c', 'from setuptools.build_meta import build_wheel; '
                          'import sys; build_wheel(sys.argv[1])', dist], cwd=delivered, env=env)
            wheel, = dist.glob('*.whl')
            installed = root / 'isolated environment'
            self.command([sys.executable, '-m', 'venv', installed], cwd=root, env=env,
                         timeout=first_executions_timeout(1))
            python = installed / 'bin/python'
            self.command([python, '-m', 'pip', 'install', '--disable-pip-version-check',
                          '--no-index', '--no-deps', wheel], cwd=root, env=env,
                         timeout=first_executions_timeout(1))
            self.assertNotIn('PYTHONPATH', env)
            report = run_scenario([installed / 'bin/queuetie'], python, root / 'qualification',
                                  env=env, fixtures=delivered / 'tests',
                                  first_timeout=first_executions_timeout(1))
            qualified(self, report)
            for key in ('operation_origin', 'move_origin'):
                self.assertTrue(Path(report[key]).resolve().is_relative_to(Path(installed).resolve()))
                self.assertIn('site-packages', Path(report[key]).parts)
            self.command([installed / 'bin/queuetie', '--root', delivered,
                          'check', '--generated', '--strict-evidence'], cwd=root, env=env)
