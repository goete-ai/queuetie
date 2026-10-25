"""26.05 connected CLI intake/review/withdrawal/recommitment in every installation."""
from pathlib import Path
import subprocess
import sys
import tarfile
import tempfile
import unittest

from unplanned_qualification_scenario import run_scenario

SOURCE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SOURCE / 'scripts'))
from release_support import clean_environment, copy_sources, digest, manifest
from first_execution import setUpModule  # first executions get the scan allowance (44.09)


class UnplannedQualificationInstallationTests(unittest.TestCase):
    def command(self, argv, *, cwd, env):
        result = subprocess.run(list(map(str, argv)), cwd=cwd, env=env, text=True,
                                capture_output=True, timeout=120)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        return result

    def qualified(self, report):
        self.assertTrue(report['passed'])
        self.assertEqual(len(report['phases']), 6)
        self.assertEqual(len(report['differential']), 4)
        self.assertGreaterEqual(len(report['refusals']), 14)
        self.assertEqual(report['actual_completed_ids'], ['01.01', 'G01.1'])
        self.assertEqual(report['final_sequence'], ['03.01', '05.01', '05.02', '04.01'])
        self.assertEqual(report['final_review_ids'], ['01.02', '90.01'])
        for key in ('provider_guard_control', 'readonly_review', 'history_preserved',
                    'recovered_exactly_once', 'no_implicit_promotion'):
            self.assertTrue(report[key], key)
        self.assertTrue(all(r['exit_code'] == r['expected'] for r in report['commands']))
        self.assertTrue(all('stdout' in r and 'stderr' in r for r in report['commands']))

    def test_complete_connected_workflow_from_source(self):
        with tempfile.TemporaryDirectory(prefix='qt 26.05 source ') as directory:
            report = run_scenario([sys.executable, '-m', 'queuetie'], sys.executable,
                                  Path(directory) / 'qualification',
                                  env=dict(clean_environment(), PYTHONPATH=str(SOURCE / 'src')))
            self.qualified(report)
            self.assertEqual(Path(report['operation_origin']), SOURCE / 'src/queuetie/commitments.py')

    def test_every_workflow_command_under_positive_provider_guards(self):
        with tempfile.TemporaryDirectory(prefix='qt 26.05 provider guards ') as directory:
            report = run_scenario([sys.executable, '-m', 'queuetie'], sys.executable,
                                  Path(directory) / 'qualification', guarded=True,
                                  env=dict(clean_environment(), PYTHONPATH=str(SOURCE / 'src')))
            self.qualified(report)
            self.assertTrue(report['guarded_cli'])

    def test_complete_connected_workflow_from_fresh_and_reused_launcher(self):
        with tempfile.TemporaryDirectory(prefix='qt 26.05 launcher ') as directory:
            root = Path(directory)
            source = root / 'fresh source with spaces'
            copy_sources(SOURCE, source)
            env = clean_environment(python=sys.executable)
            self.command([source / 'queuetie', '--version'], cwd=root, env=env)
            marker = source / '.venv/.queuetie-bootstrap.json'
            original = marker.read_bytes(), marker.stat().st_mtime_ns
            for name in ('fresh intake', 'reused intake'):
                with self.subTest(installation=name):
                    report = run_scenario([source / 'queuetie'], source / '.venv/bin/python', root / name,
                                          fixtures=source / 'tests', env=dict(env, PYTHONPATH=str(source / 'src')))
                    self.qualified(report)
                    self.assertEqual(Path(report['operation_origin']).resolve(), (source / 'src/queuetie/commitments.py').resolve())
            self.assertEqual((marker.read_bytes(), marker.stat().st_mtime_ns), original)

    def test_complete_connected_workflow_from_verified_sdist_offline_wheel(self):
        with tempfile.TemporaryDirectory(prefix='qt 26.05 installed ') as directory:
            root = Path(directory)
            source = root / 'source'
            copy_sources(SOURCE, source)
            env = clean_environment(python=sys.executable)
            dist = root / 'dist'; dist.mkdir()
            self.command([sys.executable, '-c', 'from setuptools.build_meta import build_sdist; '
                          'import sys; build_sdist(sys.argv[1])', dist], cwd=source, env=env)
            archive, = dist.glob('*.tar.gz')
            unpacked = root / 'fresh extraction'; unpacked.mkdir()
            with tarfile.open(archive) as stream:
                top = Path(stream.getmembers()[0].name).parts[0]
                for relative, expected in manifest(source).items():
                    member = stream.getmember(top + '/' + relative)
                    self.assertEqual(digest(stream.extractfile(member).read()), expected['sha256'], relative)
                    self.assertEqual(member.mode & 0o777, expected['mode'], relative)
                for member in stream.getmembers():
                    relative = Path(member.name)
                    self.assertFalse(relative.is_absolute()); self.assertNotIn('..', relative.parts)
                    self.assertTrue(member.isdir() or member.isfile())
                    target = unpacked / relative
                    if member.isdir():
                        target.mkdir(parents=True, exist_ok=True)
                    else:
                        target.parent.mkdir(parents=True, exist_ok=True)
                        target.write_bytes(stream.extractfile(member).read()); target.chmod(member.mode & 0o777)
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
            self.assertTrue(Path(report['operation_origin']).resolve().is_relative_to(Path(installed).resolve()))
            self.assertIn('site-packages', Path(report['operation_origin']).parts)
            # Every operation is additionally guarded through this installed CLI,
            # so not just raw source inspection proves the no-provider boundary.
            guarded = run_scenario([installed / 'bin/queuetie'], python, root / 'guarded qualification',
                                   env=env, fixtures=delivered / 'tests', guarded=True)
            self.qualified(guarded)
            self.command([installed / 'bin/queuetie', '--root', delivered,
                          'check', '--generated', '--strict-evidence'], cwd=root, env=env)
