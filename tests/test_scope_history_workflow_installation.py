"""38.05: the connected scope-history scenario through launchers and a verified offline wheel."""
import json
from pathlib import Path
import subprocess
import sys
import tarfile
import tempfile
import unittest

from scope_history_scenario import run_scenario
from test_scope_history_workflow import qualified

SOURCE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SOURCE / 'scripts'))
from release_support import clean_environment, copy_sources, digest, manifest
from first_execution import setUpModule  # first executions get the scan allowance (44.09)


class ScopeHistoryWorkflowInstallationTests(unittest.TestCase):
    def command(self, argv, *, cwd, env):
        result = subprocess.run(list(map(str, argv)), cwd=cwd, env=env, text=True,
                                capture_output=True, timeout=300)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        return result

    def test_scope_history_from_fresh_and_reused_launcher(self):
        with tempfile.TemporaryDirectory(prefix='qt scope history launcher ') as directory:
            root = Path(directory).resolve()
            source = root / 'fresh source with spaces'
            copy_sources(SOURCE, source)
            env = clean_environment(python=sys.executable)
            self.command([source / 'queuetie', '--version'], cwd=root, env=env)
            marker = source / '.venv/.queuetie-bootstrap.json'
            original = marker.read_bytes(), marker.stat().st_mtime_ns
            for name in ('fresh history', 'reused history'):
                with self.subTest(installation=name):
                    result = run_scenario(source / '.venv/bin/python', root / name,
                                          env=dict(env, PYTHONPATH=str(source / 'src'),
                                                   QUEUETIE_SCOPE_CLI=json.dumps([str(source / 'queuetie')])),
                                          scenario=source / 'tests/scope_history_scenario.py')
                    qualified(self, result)
                    self.assertEqual(result['cli'], [str(source / 'queuetie')])
                    self.assertTrue(all(Path(p).resolve().is_relative_to(source.resolve())
                                        for p in result['origins'].values()))
            self.assertEqual((marker.read_bytes(), marker.stat().st_mtime_ns), original)

    def test_scope_history_from_offline_sdist_built_wheel(self):
        with tempfile.TemporaryDirectory(prefix='qt scope history installed ') as directory:
            root = Path(directory).resolve()
            source = root / 'source'
            copy_sources(SOURCE, source)
            inputs = manifest(source)
            env = clean_environment(python=sys.executable)
            dist = root / 'dist'
            dist.mkdir()
            self.command([sys.executable, '-c', 'from setuptools.build_meta import build_sdist; '
                          'import sys; build_sdist(sys.argv[1])', dist], cwd=source, env=env)
            archive, = dist.glob('*.tar.gz')
            extraction = root / 'extracted'
            extraction.mkdir()
            with tarfile.open(archive) as stream:
                top = Path(stream.getmembers()[0].name).parts[0]
                for relative, entry in inputs.items():
                    member = stream.getmember(top + '/' + relative)
                    self.assertEqual(digest(stream.extractfile(member).read()), entry['sha256'], relative)
                    self.assertEqual(member.mode & 0o777, entry['mode'], relative)
                for member in stream.getmembers():
                    relative = Path(member.name)
                    self.assertFalse(relative.is_absolute())
                    self.assertNotIn('..', relative.parts)
                    self.assertTrue(member.isdir() or member.isfile())
                    target = extraction / relative
                    if member.isdir():
                        target.mkdir(parents=True, exist_ok=True)
                    else:
                        target.parent.mkdir(parents=True, exist_ok=True)
                        target.write_bytes(stream.extractfile(member).read())
                        target.chmod(member.mode & 0o777)
            delivered, = extraction.iterdir()
            self.command([sys.executable, '-c', 'from setuptools.build_meta import build_wheel; '
                          'import sys; build_wheel(sys.argv[1])', dist], cwd=delivered, env=env)
            wheel, = dist.glob('*.whl')
            installation = root / 'venv'
            self.command([sys.executable, '-m', 'venv', installation], cwd=root, env=env)
            python = installation / 'bin/python'
            self.command([python, '-m', 'pip', 'install', '--disable-pip-version-check', '--no-index', '--no-deps',
                          wheel], cwd=root, env=env)
            self.assertNotIn('PYTHONPATH', env)
            result = run_scenario(python, root / 'workflow',
                                  env=dict(env, QUEUETIE_SCOPE_CLI=json.dumps([str(installation / 'bin/queuetie')])),
                                  scenario=delivered / 'tests/scope_history_scenario.py')
            qualified(self, result)
            self.assertTrue(all(Path(p).is_relative_to(installation) and 'site-packages' in Path(p).parts
                                for p in result['origins'].values()))
            self.command([installation / 'bin/queuetie', '--root', root / 'workflow/history café',
                          'check', '--generated', '--strict-evidence'], cwd=root, env=env)
            self.assertEqual(manifest(SOURCE), inputs, 'installation changed maintained source')


if __name__ == '__main__':
    unittest.main()
