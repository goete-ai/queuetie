"""25.06 connected qualification through source, reused launchers and packaging."""
from pathlib import Path
import subprocess
import sys
import tarfile
import tempfile
import unittest

from sequence_move_qualification_scenario import run_scenario

SOURCE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SOURCE / 'scripts'))
from release_support import clean_environment, copy_sources, digest, manifest
from first_execution import setUpModule  # first executions get the scan allowance (44.09)


class SequenceMoveQualificationInstallationTests(unittest.TestCase):
    def command(self, argv, *, cwd, env):
        result = subprocess.run(list(map(str, argv)), cwd=cwd, env=env, text=True,
                                capture_output=True, timeout=120)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        return result

    def qualified(self, report):
        self.assertTrue(report['passed'])
        self.assertEqual(report['successful_transfers'], 10)
        self.assertEqual(len(report['phases']), 10)
        self.assertEqual(len(report['refusals']), 5)
        self.assertEqual(report['preserved_notes'], 7)
        self.assertEqual(report['prior_decisions'], 2)
        self.assertEqual(report['final_sequences'], dict(
            alpha=['G01.1'], beta=['02.01', 'G02.1'], empty=['05.03', '05.02'],
            gamma=['01.01', '03.01'], delta=['05.01', '06.01', '05.04']))

    def test_connected_workflow_from_source(self):
        with tempfile.TemporaryDirectory(prefix='qt 25.06 source ') as directory:
            report = run_scenario([sys.executable, '-m', 'queuetie'], sys.executable,
                                  Path(directory) / 'qualification',
                                  env=dict(clean_environment(), PYTHONPATH=str(SOURCE / 'src')))
            self.qualified(report)
            self.assertEqual(Path(report['move_origin']), SOURCE / 'src/queuetie/moves.py')

    def test_connected_workflow_from_fresh_and_reused_launcher(self):
        with tempfile.TemporaryDirectory(prefix='qt 25.06 launcher ') as directory:
            root = Path(directory)
            source = root / 'fresh source with spaces'
            copy_sources(SOURCE, source)
            env = clean_environment(python=sys.executable)
            self.command([source / 'queuetie', '--version'], cwd=root, env=env)
            marker = source / '.venv/.queuetie-bootstrap.json'
            original = marker.read_bytes(), marker.stat().st_mtime_ns
            for name in ('fresh qualification', 'reused qualification'):
                with self.subTest(installation=name):
                    report = run_scenario([source / 'queuetie'], source / '.venv/bin/python',
                                          root / name, fixtures=source / 'tests',
                                          env=dict(env, PYTHONPATH=str(source / 'src')))
                    self.qualified(report)
                    self.assertEqual(Path(report['move_origin']).resolve(), (source / 'src/queuetie/moves.py').resolve())
            self.assertEqual((marker.read_bytes(), marker.stat().st_mtime_ns), original)

    def test_connected_workflow_from_offline_sdist_built_wheel(self):
        with tempfile.TemporaryDirectory(prefix='qt 25.06 installed ') as directory:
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
                # Qualify the shipped scenario, fixtures and real project
                # configuration; do not accidentally use checkout-only files.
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
            self.command([sys.executable, '-m', 'venv', installed], cwd=root, env=env)
            python = installed / 'bin/python'
            self.command([python, '-m', 'pip', 'install', '--disable-pip-version-check',
                          '--no-index', '--no-deps', wheel], cwd=root, env=env)
            self.assertNotIn('PYTHONPATH', env)
            report = run_scenario([installed / 'bin/queuetie'], python, root / 'qualification',
                                  env=env, fixtures=delivered / 'tests')
            self.qualified(report)
            self.assertTrue(Path(report['move_origin']).resolve().is_relative_to(Path(installed).resolve()))
            self.assertIn('site-packages', Path(report['move_origin']).parts)
            # Strict validation also applies to the freshly extracted shipped
            # tracker, independently of the scenario's disposable mixed tracker.
            self.command([installed / 'bin/queuetie', '--root', delivered,
                          'check', '--generated', '--strict-evidence'], cwd=root, env=env)
