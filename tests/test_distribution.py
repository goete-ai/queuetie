"""Optional build-backend test: source distribution, wheel, and isolated installation."""
from __future__ import annotations
import importlib.util
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tarfile
import tempfile
import unittest
import zipfile

SOURCE = Path(__file__).resolve().parents[1]


@unittest.skipUnless(importlib.util.find_spec('setuptools'), 'distribution verification needs setuptools (requirements-dev.txt)')
class DistributionTests(unittest.TestCase):
    def test_sdist_wheel_and_offline_installed_cli_without_source_pythonpath(self):
        with tempfile.TemporaryDirectory(prefix='queuetie distribution ') as directory:
            root = Path(directory)
            source = root / 'source'
            shutil.copytree(SOURCE, source, ignore=shutil.ignore_patterns(
                '.venv', '__pycache__', '*.egg-info', 'build', 'dist', '*.lock', '.pytest_cache'))
            output = root / 'distributions'
            output.mkdir()
            env = dict(os.environ, PIP_NO_INDEX='1', PYTHONNOUSERSITE='1')
            env.pop('PYTHONPATH', None)
            def run(argv, cwd=source):
                result = subprocess.run(argv, cwd=cwd, env=env, text=True, capture_output=True, timeout=120)
                self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
                return result
            run([sys.executable, '-c',
                 'from setuptools.build_meta import build_sdist, build_wheel; '
                 'import sys; destination = sys.argv[1]; build_sdist(destination); build_wheel(destination)', str(output)])
            sdist, = output.glob('*.tar.gz')
            wheel, = output.glob('*.whl')
            with tarfile.open(sdist) as archive:
                names = archive.getnames()
                for relative in ('pyproject.toml', 'requirements.txt', 'queuetie', 'scripts/bootstrap.py',
                                 'tests/test_legacy.py', 'tests/test_product.py', 'tests/test_wrapper.py',
                                 'tests/fixtures/plymux/TASKS.md', 'src/queuetie/cli.py'):
                    self.assertTrue(any(n.endswith('/' + relative) for n in names), relative)
                self.assertFalse(any('/.venv/' in n or '/__pycache__/' in n for n in names))
                self.assertEqual(archive.getmember('queuetie-0.1.0/queuetie').mode & 0o111, 0o111)
            with zipfile.ZipFile(wheel) as archive:
                self.assertIn('queuetie/cli.py', archive.namelist())
                self.assertTrue(any(n.endswith('entry_points.txt') for n in archive.namelist()))
                self.assertFalse(any('fixtures/' in n for n in archive.namelist()))
            environment = root / 'installed env'
            run([sys.executable, '-m', 'venv', str(environment)])
            python = environment / 'bin/python'
            run([str(python), '-m', 'pip', 'install', '--disable-pip-version-check',
                 '--no-index', '--no-deps', str(wheel)])
            project = root / 'installed project'
            project.mkdir()
            command = str(environment / 'bin/queuetie')
            run([command, 'init'], cwd=project)
            run([command, 'add', '01.01', '--title', 'Installed package task'], cwd=project)
            run([command, 'edit', '01.01', '--priority', '3'], cwd=project)
            status = json.loads(run([command, 'status', '01.01', '--json'], cwd=project).stdout)
            self.assertEqual(status['priority'], 3)
            run([command, 'done', '01.01', '-m', 'Installed invocation passed.'], cwd=project)
            run([command, 'check', '--generated'], cwd=project)
            self.assertEqual(run([str(python), '-m', 'queuetie', '--version'], cwd=project).stdout.strip(), 'queuetie 0.1.0')
            location = run([str(python), '-c', 'import queuetie; print(queuetie.__file__)'], cwd=project).stdout
            self.assertIn(str(environment), location)
            self.assertNotIn(str(SOURCE), location)


if __name__ == '__main__':
    unittest.main()
