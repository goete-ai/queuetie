"""31.05 installed workflow built offline from a verified source distribution."""
from pathlib import Path
import subprocess
import sys
import tarfile
import tempfile
import unittest

from milestone_workflow_scenario import run_scenario
from test_milestone_workflow import qualified

SOURCE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SOURCE / 'scripts'))
from release_support import clean_environment, copy_sources, digest, manifest
from first_execution import setUpModule  # first executions get the scan allowance (44.09)


class MilestoneWorkflowInstallationTests(unittest.TestCase):
    def command(self, args, *, cwd, env):
        result = subprocess.run(list(map(str, args)), cwd=cwd, env=env, text=True,
                                capture_output=True, timeout=120)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        return result

    def test_offline_sdist_built_wheel_without_source_imports(self):
        with tempfile.TemporaryDirectory(prefix='qt 31.05 installed ') as folder:
            root = Path(folder).resolve()
            source = root / 'copied source'
            copy_sources(SOURCE, source)
            inputs = manifest(source)
            env = clean_environment(python=sys.executable)
            dist = root / 'dist'
            dist.mkdir()
            self.command([sys.executable, '-c', 'from setuptools.build_meta import build_sdist; '
                          'import sys; build_sdist(sys.argv[1])', dist], cwd=source, env=env)
            archive, = dist.glob('*.tar.gz')
            extraction = root / 'extracted source'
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
            installation = root / 'isolated environment'
            self.command([sys.executable, '-m', 'venv', installation], cwd=root, env=env)
            python = installation / 'bin/python'
            self.command([python, '-m', 'pip', 'install', '--no-index', '--no-deps', wheel], cwd=root, env=env)
            self.assertNotIn('PYTHONPATH', env)
            # The scenario's own driver process runs the entry point, beyond this module's
            # first-execution fixture; its first execution happens here instead (07.01).
            self.command([installation / 'bin/queuetie', '--version'], cwd=root, env=env)
            report = run_scenario([installation / 'bin/queuetie'], python, root / 'qualification',
                                  env=env, scenario=delivered / 'tests/milestone_workflow_scenario.py')
            qualified(self, report)
            self.assertTrue(Path(report['origin']).is_relative_to(installation))
            self.assertIn('site-packages', Path(report['origin']).parts)
            self.command([installation / 'bin/queuetie', '--root', delivered,
                          'check', '--generated', '--strict-evidence'], cwd=root, env=env)
            self.assertEqual(manifest(SOURCE), inputs, 'qualification changed source inputs')
