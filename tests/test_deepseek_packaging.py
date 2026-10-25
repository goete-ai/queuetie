"""21.02: exact DeepSeek data survive an offline sdist/wheel installation.

This is a focused resource and installed-loader smoke test. Full authoring,
inspection, fresh-wrapper and installed-corpus workflows remain task 21.03.
"""
from __future__ import annotations

import hashlib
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
PROVIDER_FILES = (
    'deepseek.py', 'deepseek.provider.json',
    'deepseek_data/capabilities.json',
    'deepseek_data/description-schema.json',
    'deepseek_data/sources.json',
)

INSTALLED_PROBE = r'''
import json
import sys
import queuetie.provider_plugins.deepseek as provider
from queuetie import provider_api
from queuetie.provider_contract import validate_plugin_module
from queuetie.provider_results import result_from_plugin

raw = sys.argv[1]
checked = validate_plugin_module(provider, provider_id='deepseek')
parsed = checked.parse_model_spec(raw, config={})
result = result_from_plugin({'provider': 'deepseek', 'spec': raw}, checked.identity, parsed)
print(json.dumps({
    'origin': provider.__file__, 'api_origin': provider_api.__file__,
    'sys_prefix': sys.prefix, 'sys_path': sys.path,
    'loaded_test_modules': [name for name in sys.modules
        if name == 'deepseek_grammar_contract' or name == 'tests' or name.startswith('tests.')],
    'loaded_vendor_modules': [name for name in sys.modules
        if name.split('.')[0] in ('deepseek', 'deepseek_sdk', 'openai', 'anthropic', 'litellm')],
    'result': result.to_dict(),
}, ensure_ascii=True, allow_nan=False, sort_keys=True))
'''
from first_execution import setUpModule  # first executions get the scan allowance (44.09)


@unittest.skipUnless(importlib.util.find_spec('setuptools'),
                     'DeepSeek package verification needs setuptools (requirements-dev.txt)')
class DeepSeekPackagingTests(unittest.TestCase):
    def test_exact_resources_survive_sdist_wheel_and_real_installed_worker(self):
        expected = {name: (SOURCE / 'src' / PACKAGE / name).read_bytes()
                    for name in PROVIDER_FILES}
        self.assertEqual(json.loads(expected['deepseek.provider.json']),
                         {'schema_version': 1, 'files': list(PROVIDER_FILES[2:])})
        fixtures = SOURCE / 'tests/fixtures/provider_deepseek'
        for name in PROVIDER_FILES[2:]:
            self.assertEqual(expected[name], (fixtures / Path(name).name).read_bytes())
        cases = json.loads((fixtures / 'cases.json').read_text(encoding='utf-8'))['cases']
        literal, = (case for case in cases if case['id'] == 'flash-effort-ultra')
        raw = ' \t' + literal['raw_spec'] + '\r\n'
        expected_description = literal['expected']['description']
        expected_description['raw_spec'] = raw
        messages = json.loads((fixtures / 'diagnostics-v1.json').read_text(encoding='utf-8'))
        expected_diagnostics = [
            {'code': code, 'message': messages[code], 'severity': 'warning'}
            for code in literal['expected']['diagnostic_codes']
        ]

        with tempfile.TemporaryDirectory(prefix='qt deepseek package ') as temporary:
            root = Path(temporary)
            source = root / 'source'
            shutil.copytree(SOURCE, source, ignore=shutil.ignore_patterns(
                '.git', '.projector', '.venv', 'venv', '__pycache__', '*.egg-info',
                'build', 'dist', 'verification', '.pytest_cache', '.mypy_cache',
                '.ruff_cache', '.cache', '.tox', '.nox', '*.pyc', '*.pyo'))
            output = root / 'distributions'
            output.mkdir()
            home, scratch = root / 'home', root / 'tmp'
            home.mkdir(mode=0o700)
            scratch.mkdir(mode=0o700)
            environment = {
                'PATH': os.defpath, 'HOME': str(home), 'TMPDIR': str(scratch),
                'LANG': 'C.UTF-8', 'PIP_NO_INDEX': '1',
                'PIP_CONFIG_FILE': os.devnull,
                'PIP_DISABLE_PIP_VERSION_CHECK': '1', 'PYTHONDONTWRITEBYTECODE': '1',
            }

            def run(argv, *, cwd, timeout=90):
                completed = subprocess.run(argv, cwd=cwd, env=environment,
                    capture_output=True, text=True, encoding='utf-8', timeout=timeout)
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
                members = archive.getmembers()
                self.assertEqual(len(members), len({member.name for member in members}))
                for name, content in expected.items():
                    member = archive.getmember(f'{prefix}/src/{PACKAGE}{name}')
                    self.assertTrue(member.isfile(), member.name)
                    with archive.extractfile(member) as stream:
                        self.assertEqual(stream.read(), content, name)
                # Validate the actual archive before extraction. The wheel is
                # built from these delivered bytes, never from the source copy.
                for member in members:
                    path = Path(member.name)
                    self.assertFalse(path.is_absolute(), member.name)
                    self.assertNotIn('..', path.parts, member.name)
                    self.assertEqual(path.parts[0], prefix, member.name)
                    self.assertTrue(member.isdir() or member.isfile(), member.name)
                    self.assertFalse({'.git', '.projector', '__pycache__'} & set(path.parts))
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
                    self.assertEqual(archive.read(PACKAGE + name), content, name)
                self.assertFalse(any(
                    {'tests', 'fixtures', '.git', '.projector', '__pycache__'} & set(Path(name).parts)
                    or Path(name).name == 'deepseek_grammar_contract.py' for name in names))

            outside = root / 'outside project'
            outside.mkdir()
            installation = root / 'isolated installation'
            run([sys.executable, '-I', '-B', '-m', 'venv', str(installation)], cwd=outside)
            python = installation / 'bin/python'
            run([str(python), '-I', '-B', '-m', 'pip', 'install', '--no-index',
                 '--no-deps', str(wheel)], cwd=outside)
            smoke = run([str(python), '-I', '-B', '-c', INSTALLED_PROBE, raw],
                        cwd=outside, timeout=20)
            self.assertEqual(smoke.stderr, '')
            report = json.loads(smoke.stdout)
            self.assertEqual(Path(report['sys_prefix']), installation.resolve())
            self.assertTrue(Path(report['origin']).resolve().is_relative_to(Path(installation).resolve()))
            self.assertTrue(Path(report['api_origin']).resolve().is_relative_to(Path(installation).resolve()))
            self.assertFalse(any(str(directory) in item
                for directory in (SOURCE, source, delivered, outside)
                for item in report['sys_path']))
            self.assertEqual(report['loaded_test_modules'], [])
            self.assertEqual(report['loaded_vendor_modules'], [])
            expected_result = {
                'model_override': {'provider': 'deepseek', 'spec': raw},
                'model_resolution': {
                    'status': 'valid', 'reason': None, 'validation_scope': 'local',
                    'plugin': {'provider': 'deepseek', 'api_version': 1, 'version': '1.0.0'},
                    'description_schema': 'queuetie.deepseek.model.v1',
                    'diagnostics': expected_diagnostics, 'description': expected_description,
                },
            }
            self.assertEqual(json.dumps(report['result'], sort_keys=True, allow_nan=False),
                             json.dumps(expected_result, sort_keys=True, allow_nan=False))

            cli = run([str(python), '-I', '-B', '-m', 'queuetie', 'model',
                '--no-project', '--no-user-config', '--no-user-directory', '--no-entry-points',
                'describe', '--provider', 'deepseek', '--spec', raw, '--strict', '--json'],
                cwd=outside, timeout=20)
            self.assertEqual(cli.stderr, '')
            data = json.loads(cli.stdout)['data']
            self.assertEqual(data['model_override'], expected_result['model_override'])
            resolved = data['model_resolution']
            provenance = resolved.pop('provenance')
            self.assertEqual(json.dumps(resolved, sort_keys=True, allow_nan=False),
                             json.dumps(expected_result['model_resolution'], sort_keys=True, allow_nan=False))
            self.assertEqual(provenance['source'], 'bundled')
            self.assertEqual(provenance['authorization']['scope'], 'bundled_installation')
            self.assertIs(provenance['authorization']['trusted'], True)
            candidate = provenance['selection']['selected']['candidate']
            self.assertEqual(Path(candidate['path']), Path(report['origin']))
            self.assertEqual(provenance['artifact']['files'], [
                {'path': name, 'size': len(content), 'sha256': hashlib.sha256(content).hexdigest()}
                for name, content in sorted(expected.items())
            ])
            worker = provenance['worker']
            self.assertIs(type(worker['pid']), int)
            self.assertGreater(worker['pid'], 0)
            self.assertNotEqual(worker['pid'], os.getpid())
            self.assertEqual((worker['phase'], worker['returncode']), ('parse', 0))
            self.assertIs(worker['cleanup']['leader_reaped'], True)
            self.assertEqual(worker['cleanup']['errors'], [])
            self.assertIs(provenance['execution_requested'], True)

        for name, content in expected.items():
            self.assertEqual((SOURCE / 'src' / PACKAGE / name).read_bytes(), content)


if __name__ == '__main__':
    unittest.main()
