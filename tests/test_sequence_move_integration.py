"""Run the public 25.05 command through source, wrappers and an isolated wheel."""
from pathlib import Path
import subprocess
import sys
import tarfile
import tempfile
import unittest

from sequence_move_cli_scenario import run_scenario
from queuetie import __version__

SOURCE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SOURCE / 'scripts'))
from release_support import (FIRST_LAUNCH_TIMEOUT, copy_sources, clean_environment, manifest, digest,
                             first_executions_timeout)
from first_execution import setUpModule  # first executions get the scan allowance (44.09)


class MoveInstallationTests(unittest.TestCase):
    def command(self, command, cwd, env, timeout=120):
        result = subprocess.run(list(map(str, command)), cwd=cwd, env=env, text=True,
                                capture_output=True, timeout=timeout)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        return result

    def test_source_move_scenario(self):
        with tempfile.TemporaryDirectory(prefix='qt graph source ') as directory:
            report = run_scenario([sys.executable, '-m', 'queuetie'], sys.executable, Path(directory) / 'graph cases',
                                  env=dict(clean_environment(), PYTHONPATH=str(SOURCE / 'src')))
            self.assertTrue(report['passed'])
            self.assertEqual(Path(report['move_origin']), SOURCE / 'src/queuetie/moves.py')

    def test_fresh_and_reused_launcher_move_scenario(self):
        with tempfile.TemporaryDirectory(prefix='qt graph launcher ') as directory:
            root = Path(directory); source = root / 'source with spaces'
            copy_sources(SOURCE, source)
            env = clean_environment(python=sys.executable)
            self.command([source / 'queuetie', '--version'], root, env, timeout=FIRST_LAUNCH_TIMEOUT)
            marker = source / '.venv/.queuetie-bootstrap.json'
            original = marker.read_bytes(), marker.stat().st_mtime_ns
            for name in ('fresh graph cases', 'reused graph cases'):
                report = run_scenario([source / 'queuetie'], source / '.venv/bin/python', root / name,
                                      env=dict(env, PYTHONPATH=str(source / 'src')), fixtures=source/'tests')
                self.assertTrue(report['passed'])
                self.assertEqual(Path(report['move_origin']).resolve(), (source / 'src/queuetie/moves.py').resolve())
                for project in ('ordinary public commands', 'compound public commands', 'recovery public commands'):
                    self.command([source / 'queuetie', '--root', root / name / project,
                                  'check', '--generated', '--strict-evidence'], root, env)
            self.assertEqual((marker.read_bytes(), marker.stat().st_mtime_ns), original)

    def test_offline_sdist_built_wheel_move_scenario(self):
        with tempfile.TemporaryDirectory(prefix='qt graph installed ') as directory:
            root = Path(directory); source = root / 'source'
            copy_sources(SOURCE, source)
            env = clean_environment(python=sys.executable)
            dist = root / 'dist'; dist.mkdir()
            self.command([sys.executable, '-c', 'from setuptools.build_meta import build_sdist; '
                          'import sys; build_sdist(sys.argv[1])', dist], source, env)
            archive, = dist.glob('*.tar.gz')
            unpacked = root / 'unpacked'; unpacked.mkdir()
            with tarfile.open(archive) as stream:
                # Run against the shipped fixture catalogue, including TOML
                # project configuration in authentic older-writer snapshots.
                for relative, expected in manifest(source).items():
                    member = stream.getmember(f'queuetie-{__version__}/' + relative)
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
                          'import sys; build_wheel(sys.argv[1])', dist], delivered, env)
            wheel, = dist.glob('*.whl')
            installed = root / 'isolated environment'
            self.command([sys.executable, '-m', 'venv', installed], root, env, timeout=first_executions_timeout(1))
            python = installed / 'bin/python'
            self.command([python, '-m', 'pip', 'install', '--disable-pip-version-check',
                          '--no-index', '--no-deps', wheel], root, env, timeout=first_executions_timeout(1))
            report = run_scenario([installed/'bin/queuetie'], python, root / 'graph cases', env=env, fixtures=delivered/'tests',
                                  first_timeout=first_executions_timeout(1))
            self.assertTrue(report['passed'])
            self.assertTrue(Path(report['move_origin']).resolve().is_relative_to(Path(installed).resolve()))
            self.assertIn('site-packages', report['move_origin'])
            for project in ('ordinary public commands', 'compound public commands', 'recovery public commands'):
                self.command([installed / 'bin/queuetie', '--root', root / 'graph cases' / project,
                              'check', '--generated', '--strict-evidence'], root, env)
