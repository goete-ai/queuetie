"""20.03: exact Kimi resources survive an offline sdist-to-wheel build.

The import smoke test uses the wheel alone under ``-I -S``. CLI bundled
discovery and authoring are qualified by scripts/verify_kimi_provider.py in an
independently installed wheel, as well as source and fresh wrapper modes.
"""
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

from queuetie import __version__


SOURCE = Path(__file__).resolve().parents[1]
PACKAGE = 'queuetie/provider_plugins/'
KIMI_FILES = (
    '__init__.py',
    'kimi.py',
    'kimi.provider.json',
    'kimi_data/capabilities.json',
    'kimi_data/description-schema.json',
    'kimi_data/sources.json',
)
RAW = ' \t{"model":"kimi-k2.6","surface":"chat-completions","thinking":{"type":"enabled","keep":null}}\r\n'

WHEEL_PROBE = r'''
import json
import sys

wheel, raw = sys.argv[1:]
sys.path.insert(0, wheel)
import queuetie.provider_plugins.kimi as provider
from queuetie import provider_api
from queuetie.provider_contract import validate_plugin_module
from queuetie.provider_results import result_from_plugin

checked = validate_plugin_module(provider, provider_id='kimi')
result = checked.parse_model_spec(raw, config={})
resolution = result_from_plugin({'provider': 'kimi', 'spec': raw}, checked.identity, result)
print(json.dumps({
    'origin': provider.__file__,
    'api_origin': provider_api.__file__,
    'loader': type(provider.__loader__).__name__,
    'sys_path': sys.path,
    'loaded_test_modules': [name for name in sys.modules
                            if name == 'kimi_grammar_contract'
                            or name == 'tests' or name.startswith('tests.')],
    'loaded_vendor_modules': [name for name in sys.modules
                              if name.split('.')[0] in ('kimi_cli', 'kimi_sdk', 'openai', 'anthropic', 'litellm')],
    'result': resolution.to_dict(),
}, ensure_ascii=True, allow_nan=False, sort_keys=True))
'''
from first_execution import setUpModule  # first executions get the scan allowance (44.09)


@unittest.skipUnless(importlib.util.find_spec('setuptools'),
                     'Kimi package verification needs setuptools (requirements-dev.txt)')
class KimiPackagingTests(unittest.TestCase):
    def test_revisioned_resources_survive_sdist_and_wheel_without_test_dependencies(self):
        expected = {
            name: (SOURCE / 'src' / PACKAGE / name).read_bytes()
            for name in KIMI_FILES
        }
        declaration = json.loads(expected['kimi.provider.json'])
        self.assertEqual(declaration, {'schema_version': 1, 'files': list(KIMI_FILES[3:])})
        # The literal oracle is external to the package and never imported by
        # the child. Add only outer whitespace to test exact raw preservation.
        cases = json.loads((SOURCE / 'tests/fixtures/provider_kimi/cases.json').read_text(encoding='utf-8'))['cases']
        literal, = (case for case in cases if case['id'] == 'k26-type-enabled-keep-none')
        expected_description = literal['expected']['description']
        self.assertEqual(RAW.strip(' \t\r\n'), literal['raw_spec'])
        expected_description['raw_spec'] = RAW

        with tempfile.TemporaryDirectory(prefix='qt kimi package ') as temporary:
            root = Path(temporary)
            source = root / 'source'
            shutil.copytree(SOURCE, source, ignore=shutil.ignore_patterns(
                '.git', '.projector', '.venv', 'venv', '__pycache__', '*.egg-info',
                'build', 'dist', 'verification', '.pytest_cache', '.mypy_cache', '.ruff_cache',
                '.cache', '.tox', '.nox', '*.pyc', '*.pyo'))
            output = root / 'distributions'
            output.mkdir()
            home = root / 'home'
            home.mkdir(mode=0o700)
            scratch = root / 'tmp'
            scratch.mkdir(mode=0o700)
            # No dependency download, credentials, source PYTHONPATH or vendor
            # client configuration enters a build or the isolated wheel probe.
            environment = {
                'PATH': os.defpath,
                'HOME': str(home),
                'TMPDIR': str(scratch),
                'LANG': 'C.UTF-8',
                'PIP_NO_INDEX': '1',
                'PIP_DISABLE_PIP_VERSION_CHECK': '1',
                'PYTHONDONTWRITEBYTECODE': '1',
            }

            def run(argv, *, cwd, timeout=90):
                completed = subprocess.run(
                    argv, cwd=cwd, env=environment, capture_output=True,
                    text=True, encoding='utf-8', timeout=timeout,
                )
                self.assertEqual(completed.returncode, 0,
                                 repr(argv) + '\n' + completed.stdout + completed.stderr)
                return completed

            run([sys.executable, '-I', '-B', '-c',
                 'from setuptools.build_meta import build_sdist; '
                 'import sys; build_sdist(sys.argv[1])', str(output)], cwd=source)
            sdists = list(output.glob('*.tar.gz'))
            self.assertEqual(len(sdists), 1)
            prefix = f'queuetie-{__version__}'
            extracted = root / 'delivered sdist'
            extracted.mkdir()
            with tarfile.open(sdists[0], 'r:gz') as archive:
                names = archive.getnames()
                self.assertEqual(len(names), len(set(names)))
                for name, content in expected.items():
                    member = archive.getmember(f'{prefix}/src/{PACKAGE}{name}')
                    self.assertTrue(member.isfile(), member.name)
                    with archive.extractfile(member) as stream:
                        self.assertEqual(stream.read(), content, member.name)
                # Reject unsafe members before extracting the actual delivered
                # source distribution; wheel input is this archive, not source.
                members = archive.getmembers()
                for member in members:
                    path = Path(member.name)
                    self.assertFalse(path.is_absolute(), member.name)
                    self.assertNotIn('..', path.parts, member.name)
                    self.assertEqual(path.parts[0], prefix, member.name)
                    self.assertTrue(member.isdir() or member.isfile(), member.name)
                    self.assertFalse({'.git', '.projector', '__pycache__'} & set(path.parts), member.name)
                for member in members:
                    target = extracted / member.name
                    if member.isdir():
                        target.mkdir(parents=True, exist_ok=True)
                    else:
                        target.parent.mkdir(parents=True, exist_ok=True)
                        with archive.extractfile(member) as stream:
                            target.write_bytes(stream.read())
                        target.chmod(member.mode & 0o777)
            delivered = extracted / prefix
            for name, content in expected.items():
                self.assertEqual((delivered / 'src' / PACKAGE / name).read_bytes(), content)

            run([sys.executable, '-I', '-B', '-c',
                 'from setuptools.build_meta import build_wheel; '
                 'import sys; build_wheel(sys.argv[1])', str(output)], cwd=delivered)
            wheels = list(output.glob('*.whl'))
            self.assertEqual(len(wheels), 1)
            wheel = wheels[0]
            with zipfile.ZipFile(wheel) as archive:
                names = archive.namelist()
                self.assertEqual(len(names), len(set(names)))
                for name, content in expected.items():
                    self.assertIn(PACKAGE + name, names)
                    self.assertEqual(archive.read(PACKAGE + name), content, name)
                self.assertFalse(any(
                    {'tests', 'fixtures', '.git', '.projector', '__pycache__'} & set(Path(name).parts)
                    or Path(name).name == 'kimi_grammar_contract.py'
                    for name in names
                ), names)

            outside = root / 'outside project'
            outside.mkdir()
            smoke = run([sys.executable, '-I', '-S', '-B', '-c', WHEEL_PROBE, str(wheel), RAW],
                        cwd=outside, timeout=15)
            self.assertEqual(smoke.stderr, '')
            report = json.loads(smoke.stdout)
            self.assertEqual(report['loader'], 'zipimporter')
            self.assertEqual(report['origin'], str(wheel) + '/' + PACKAGE + 'kimi.py')
            self.assertEqual(report['api_origin'], str(wheel) + '/queuetie/provider_api.py')
            self.assertFalse(any(str(SOURCE) in path or str(source) in path or str(delivered) in path
                                 for path in report['sys_path']))
            self.assertEqual(report['loaded_test_modules'], [])
            self.assertEqual(report['loaded_vendor_modules'], [])
            expected_result = {
                'model_override': {'provider': 'kimi', 'spec': RAW},
                'model_resolution': {
                    'status': 'valid', 'reason': None, 'validation_scope': 'local',
                    'plugin': {'provider': 'kimi', 'api_version': 1, 'version': '1.0.0'},
                    'description_schema': 'queuetie.kimi.model.v1',
                    'diagnostics': [], 'description': expected_description,
                },
            }
            # Comparing JSON encodings preserves null/bool/number distinctions.
            self.assertEqual(json.dumps(report['result'], sort_keys=True, allow_nan=False),
                             json.dumps(expected_result, sort_keys=True, allow_nan=False))

        for name, content in expected.items():
            self.assertEqual((SOURCE / 'src' / PACKAGE / name).read_bytes(), content)


if __name__ == '__main__':
    unittest.main()
