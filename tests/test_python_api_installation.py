"""28.02 installed import/use from an offline wheel built from its verified sdist."""
import json
from pathlib import Path
import subprocess
import sys
import tarfile
import tempfile
import unittest

from python_api_scenario import run_scenario

SOURCE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SOURCE / 'scripts'))
from release_support import clean_environment, copy_sources, digest, manifest
from first_execution import setUpModule  # first executions get the scan allowance (44.09)


class PythonApiInstallationTests(unittest.TestCase):
    def command(self, args, cwd, env):
        result = subprocess.run(list(map(str, args)), cwd=cwd, env=env, text=True,
                                capture_output=True, timeout=120)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        return result

    def test_sdist_built_wheel_import_and_paired_cli_api_use_outside_source(self):
        with tempfile.TemporaryDirectory(prefix='qt API installed ') as folder:
            root = Path(folder).resolve()
            source = root / 'source'
            copy_sources(SOURCE, source)
            inputs = manifest(source)
            env = clean_environment(python=sys.executable)
            dist = root / 'dist'
            dist.mkdir()
            self.command([sys.executable, '-c', 'from setuptools.build_meta import build_sdist; '
                          'import sys; build_sdist(sys.argv[1])', dist], source, env)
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
                    if member.isdir(): target.mkdir(parents=True, exist_ok=True)
                    else:
                        target.parent.mkdir(parents=True, exist_ok=True)
                        target.write_bytes(stream.extractfile(member).read())
                        target.chmod(member.mode & 0o777)
            delivered, = extraction.iterdir()
            self.command([sys.executable, '-c', 'from setuptools.build_meta import build_wheel; '
                          'import sys; build_wheel(sys.argv[1])', dist], delivered, env)
            wheel, = dist.glob('*.whl')
            installation = root / 'venv'
            self.command([sys.executable, '-m', 'venv', installation], root, env)
            python = installation / 'bin/python'
            self.command([python, '-m', 'pip', 'install', '--no-index', '--no-deps', wheel], root, env)
            self.assertNotIn('PYTHONPATH', env)
            result = run_scenario(python, root / 'paired', env=env,
                                  scenario=delivered / 'tests/python_api_scenario.py')
            self.assertTrue(result['passed'])
            self.assertEqual(len(result['phases']), 4)
            self.assertTrue(Path(result['api_origin']).is_relative_to(installation))
            self.assertIn('site-packages', Path(result['api_origin']).parts)
            self.assertEqual(manifest(SOURCE), inputs, 'installed qualification changed maintained source')
            print('python-api-installed: ' + json.dumps(result), flush=True)
