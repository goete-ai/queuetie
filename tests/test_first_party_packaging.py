"""22.01/22.04: real distribution identities and offline installation workflows.

Build a source ZIP from a clean copy, a source distribution from that ZIP, and a
wheel from the delivered sdist. Run the public CLI outside every source tree;
also check a real editable installation and a relocated checkout/fresh wrapper.
Only local build tools are used. No vendor SDK or service is part of this test.

Set QUEUETIE_PACKAGING_EVIDENCE to a new JSON path outside the source tree to
retain child command receipts and compared observations after temporary cleanup.
"""
from __future__ import annotations

import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
import zipfile


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
from build_bundle import build as build_bundle
from release_support import copy_sources, digest, manifest, save_json
from verify_bundle import extract_verified
from verify_model_metadata import extract_sdist
from first_party_offline_support import OfflineAudit, guarded_probe, validate_audit, verify_wheel
from release_scenario import run_scenario as release_scenario


PROVIDERS = ('claude', 'codex', 'deepseek', 'grok', 'kimi')
PACKAGE = 'queuetie/provider_plugins/'
DATA_NAMES = ('capabilities.json', 'description-schema.json', 'sources.json')
SPECS = {
    'claude': ' \tclaude-opus-4-6\r\n',
    'codex': ' \tgpt-5.2\r\n',
    'deepseek': ' \tdeepseek-flash\r\n',
    'grok': ' \tgrok-4.7\r\n',
    'kimi': ' \tkimi-k3\r\n',
}
FILES = tuple(sorted(['__init__.py', *(
    name
    for provider in PROVIDERS
    for name in (provider + '.py', provider + '.provider.json',
                 *(provider + '_data/' + data for data in DATA_NAMES))
)]))
MODES = ('source', 'source_zip', 'sdist', 'wheel', 'editable', 'relocated', 'wrapper')
PROBE = guarded_probe((ROOT / 'tests/first_party_packaging_probe.py').read_text(encoding='utf-8'))
from first_execution import setUpModule  # first executions get the scan allowance (44.09)


def portable_digest(value):
    return digest(json.dumps(value, sort_keys=True, ensure_ascii=True,
                             separators=(',', ':'), allow_nan=False).encode('ascii'))


@unittest.skipUnless(importlib.util.find_spec('setuptools'),
                     'five-provider packaging needs setuptools (requirements-dev.txt)')
class FirstPartyPackagingTests(unittest.TestCase):
    def test_all_five_providers_are_identical_and_resolvable_in_every_distribution(self):
        evidence = os.environ.get('QUEUETIE_PACKAGING_EVIDENCE')
        self.evidence = Path(evidence).resolve() if evidence else None
        self.audit = None
        self.report = {'schema_version': 1, 'task': '22.04', 'passed': False,
                       'commands': [], 'artifacts': {}, 'modes': {}}
        if self.evidence is not None:
            self.assertFalse(self.evidence == ROOT or ROOT in self.evidence.parents,
                             'packaging evidence must be outside source inputs')
            self.evidence.parent.mkdir(parents=True, exist_ok=True)
            # Claim the requested output once; subsequent writes update only
            # this run's receipt, never a pre-existing verification result.
            with self.evidence.open('x', encoding='utf-8') as stream:
                json.dump(self.report, stream)
        self.addCleanup(self.save_evidence)

        expected = {name: (ROOT / 'src' / PACKAGE / name).read_bytes() for name in FILES}
        self.expected_files = [dict(path=name, size=len(data), sha256=digest(data))
                               for name, data in expected.items()]
        self.assertEqual(len(self.expected_files), 26)
        self.report['provider_files'] = self.expected_files
        self.report['package_content_sha256'] = portable_digest(self.expected_files)
        self.revisions = {}
        for provider in PROVIDERS:
            declared = [provider + '_data/' + name for name in DATA_NAMES]
            self.assertEqual(json.loads(expected[provider + '.provider.json']),
                             {'schema_version': 1, 'files': declared})
            self.revisions[provider] = json.loads(expected[declared[0]])['revision']
        self.report['capability_revisions'] = self.revisions
        self.results = {}
        original_inputs = manifest(ROOT)

        with tempfile.TemporaryDirectory(prefix='qt five-provider packaging Ω ') as temporary:
            # Packaging, not path aliasing, is under test here (test_host_aliases
            # covers aliases): use the canonical spelling that discovery reports.
            base = Path(temporary).resolve()
            self.outside = base / 'outside every checkout'
            self.outside.mkdir(mode=0o700)
            home, scratch = base / 'home', base / 'temporary'
            home.mkdir(mode=0o700)
            scratch.mkdir(mode=0o700)
            # Explicit allowlist: no inherited credentials, interpreter paths,
            # Git configuration, pip configuration or user provider policy.
            self.env = {
                'PATH': os.defpath, 'HOME': str(home), 'TMPDIR': str(scratch),
                'XDG_CONFIG_HOME': str(home / 'config'),
                'XDG_STATE_HOME': str(home / 'state'), 'LANG': 'C.UTF-8',
                'PIP_NO_INDEX': '1', 'PIP_CONFIG_FILE': os.devnull,
                'PIP_DISABLE_PIP_VERSION_CHECK': '1',
                'PYTHONDONTWRITEBYTECODE': '1', 'PYTHONNOUSERSITE': '1',
                'GIT_CONFIG_NOSYSTEM': '1', 'GIT_CONFIG_GLOBAL': os.devnull,
                'QUEUETIE_PYTHON': sys.executable,
            }
            self.extra = base / 'configured extra providers'
            self.extra.mkdir(mode=0o700)
            self.empty_extra = base / 'invocation extra providers'
            self.empty_extra.mkdir(mode=0o700)
            self.marker = base / 'external provider was imported'
            for provider in PROVIDERS:
                (self.extra / (provider + '.py')).write_text(
                    'from pathlib import Path\n'
                    'Path(' + repr(str(self.marker)) + ').write_text("unexpected import")\n'
                    'raise RuntimeError("untrusted collision must not replace bundled code")\n',
                    encoding='utf-8',
                )
            self.user_config = home / 'provider-settings.toml'
            self.user_config.write_text(
                'schema = 1\n[providers.discovery]\n'
                'include_user = false\ninclude_entry_points = false\n'
                'directories = ' + json.dumps([str(self.extra)]) + '\n', encoding='utf-8',
            )
            self.user_config.chmod(0o600)

            source_python = self.make_environment(base / 'source interpreter Ω', 'source')
            self.env['QUEUETIE_PYTHON'] = str(source_python)
            self.report['environment_keys'] = sorted(self.env)
            source = base / 'clean source'
            before = copy_sources(ROOT, source)
            self.assertEqual(before, original_inputs)
            self.source_roots = [ROOT, source]
            self.qualify('source', python=source_python, source=source)

            archive = base / 'queuetie-source.zip'
            info = build_bundle(source, archive)
            self.report['artifacts']['source_zip'] = info
            delivered_zip, index = extract_verified(archive, base / 'extracted source ZIP')
            self.assertEqual(index['files'], before)
            self.source_roots.append(delivered_zip)
            self.qualify('source_zip', python=source_python, source=delivered_zip)

            distributions = base / 'distributions'
            distributions.mkdir()
            self.run_command('build-sdist', [sys.executable, '-I', '-B', '-c',
                'from setuptools.build_meta import build_sdist; '
                'import sys; build_sdist(sys.argv[1])', distributions], cwd=delivered_zip)
            sdist, = distributions.glob('*.tar.gz')
            delivered_sdist = extract_sdist(sdist, base / 'extracted source distribution', before)
            self.report['artifacts']['sdist'] = {
                'path': str(sdist), 'sha256': digest(sdist.read_bytes()),
                'verified_source_files': len(before), 'built_from_source_zip': True,
            }
            self.source_roots.append(delivered_sdist)
            self.qualify('sdist', python=source_python, source=delivered_sdist)
            self.run_command('build-wheel-from-sdist', [sys.executable, '-I', '-B', '-c',
                'from setuptools.build_meta import build_wheel; '
                'import sys; build_wheel(sys.argv[1])', distributions], cwd=delivered_sdist)
            wheel, = distributions.glob('*.whl')
            with zipfile.ZipFile(wheel) as bundle:
                names = bundle.namelist()
                self.assertEqual(len(names), len(set(names)))
                packaged = sorted(name[len(PACKAGE):] for name in names
                                  if name.startswith(PACKAGE) and not name.endswith('/'))
                self.assertEqual(packaged, list(FILES))
                for name, data in expected.items():
                    self.assertEqual(bundle.read(PACKAGE + name), data, name)
                self.assertFalse(any({'tests', '.git', '.projector', '__pycache__'}
                                     & set(Path(name).parts) for name in names), names)
                for name in names:
                    if name.endswith(('.py', '.pth', 'METADATA', 'entry_points.txt')):
                        data = bundle.read(name)
                        self.assertFalse(any(str(root).encode() in data for root in self.source_roots),
                                         'absolute build/source path embedded in ' + name)
            self.report['artifacts']['wheel'] = {
                'path': str(wheel), 'sha256': digest(wheel.read_bytes()),
                'built_from_verified_sdist': True, 'verified_provider_files': len(FILES),
                **verify_wheel(wheel, before),
            }
            wheel_python = self.install(wheel, base / 'wheel installation', 'wheel')
            self.qualify('wheel', python=wheel_python, installation=base / 'wheel installation')

            editable_source = base / 'editable checkout'
            copy_sources(source, editable_source)
            self.source_roots.append(editable_source)
            editable_dist = base / 'editable distribution'
            editable_dist.mkdir()
            self.run_command('build-editable', [sys.executable, '-I', '-B', '-c',
                'from setuptools.build_meta import build_editable; '
                'import sys; build_editable(sys.argv[1])', editable_dist], cwd=editable_source)
            editable_wheel, = editable_dist.glob('*.whl')
            self.report['artifacts']['editable'] = {
                'path': str(editable_wheel), 'sha256': digest(editable_wheel.read_bytes()),
                'source': str(editable_source),
            }
            editable_python = self.install(editable_wheel, base / 'editable installation', 'editable')
            self.qualify('editable', python=editable_python,
                         source=editable_source, installation=base / 'editable installation')

            old = base / 'original checkout location'
            copy_sources(source, old)
            relocated = base / 'relocated checkout Ω'
            old.rename(relocated)
            self.assertFalse(old.exists())
            self.source_roots.extend((old, relocated))
            self.qualify('relocated', python=source_python, source=relocated)
            self.report['modes']['relocated']['old_source_absent'] = not old.exists()

            wrapper = relocated / 'queuetie'
            self.assertFalse((relocated / '.venv').exists())
            first = self.run_command('fresh-wrapper', [wrapper, '--version'])
            marker = relocated / '.venv/.queuetie-bootstrap.json'
            stamp = marker.read_bytes(), marker.stat().st_mtime_ns
            self.qualify('wrapper', python=relocated / '.venv/bin/python',
                         source=relocated, wrapper=wrapper)
            second = self.run_command('reused-wrapper', [wrapper, '--version'])
            self.assertEqual(first.stdout, second.stdout)
            self.assertEqual(stamp, (marker.read_bytes(), marker.stat().st_mtime_ns))
            self.report['modes']['wrapper'].update(fresh_venv_created=True, wrapper_reused=True)
            self.assertFalse(self.marker.exists(), 'an untrusted external collision was executed')

            for checkout in (source, delivered_zip, delivered_sdist, editable_source, relocated):
                self.assertEqual(manifest(checkout), before, 'source inputs changed: ' + str(checkout))
            self.assertEqual(manifest(ROOT), original_inputs)

        self.assertEqual(tuple(self.report['modes']), MODES)
        self.report.update(passed=True, source_inputs_unchanged=True,
                           expected_results=self.results)
        self.save_evidence()
        print(json.dumps({
            'task': '22.04', 'passed': True, 'modes': list(self.report['modes']),
            'providers': list(PROVIDERS), 'provider_files': len(FILES),
            'package_content_sha256': self.report['package_content_sha256'],
            'capability_revisions': self.revisions, 'commands': len(self.report['commands']),
            'evidence': None if self.evidence is None else str(self.evidence),
        }, sort_keys=True))

    def save_evidence(self):
        if self.evidence is not None:
            save_json(self.evidence, self.report)

    def run_command(self, label, argv, *, cwd=None, env=None, timeout=90,
                    level='runtime', expected=0, input=None):
        argv = list(map(str, argv))
        cwd = self.outside if cwd is None else Path(cwd)
        row = {'label': label, 'argv': argv, 'cwd': str(cwd), 'expected_exit_status': expected}
        environment = self.env if env is None else env
        policy = None
        if self.audit is not None:
            environment, policy = self.audit.prepare(environment, level=level)
        try:
            with subprocess.Popen(argv, cwd=cwd, env=environment,
                    stdin=subprocess.PIPE if input is not None else None,
                    stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                    text=True, encoding='utf-8', start_new_session=True) as process:
                row['pid'] = process.pid
                try:
                    stdout, stderr = process.communicate(input, timeout=timeout)
                except BaseException:
                    import signal
                    os.killpg(process.pid, signal.SIGKILL)
                    process.wait()
                    raise
                result = subprocess.CompletedProcess(argv, process.returncode, stdout, stderr)
        except (OSError, subprocess.TimeoutExpired) as error:
            row.update(outcome='error', exit_status=None, detail=str(error))
            self.report['commands'].append(row)
            self.save_evidence()
            raise
        row.update(outcome='passed' if result.returncode == expected else 'failed', exit_status=result.returncode)
        for stream in ('stdout', 'stderr'):
            content = getattr(result, stream).encode('utf-8')
            row[stream + '_sha256'] = digest(content)
            row[stream + '_bytes'] = len(content)
            if result.returncode != expected:
                row[stream] = content.decode('utf-8')[-16000:]
        self.report['commands'].append(row)
        self.save_evidence()
        self.assertEqual(result.returncode, expected,
                         label + '\n' + repr(argv) + '\n' + result.stdout + result.stderr)
        if policy is not None:
            row['audit'] = self.audit.collect(policy, row['pid'], verify=False)
            self.save_evidence()
            try:
                validate_audit(row['audit'])
            except AssertionError as error:
                row.update(audit_passed=False, audit_error=str(error))
                self.save_evidence()
                raise
            row['audit_passed'] = True
            self.save_evidence()
        return result

    def make_environment(self, environment, label):
        self.run_command('create-' + label + '-environment',
                         [sys.executable, '-I', '-B', '-m', 'venv', environment])
        return environment / 'bin/python'

    def install(self, wheel, environment, label):
        python = self.make_environment(environment, label)
        self.run_command('install-' + label, [python, '-I', '-B', '-m', 'pip', 'install',
                         '--no-index', '--no-deps', '--disable-pip-version-check', wheel])
        return python

    def qualify(self, mode, *, python, source=None, installation=None, wrapper=None):
        startup = (source / 'src' if mode not in ('wheel', 'editable')
                   else self.outside.parent / (mode + ' audit startup'))
        audit = OfflineAudit(self.outside.parent / (mode + ' audit'), startup)
        with audit.installed():
            self.audit = audit
            try:
                self.qualify_guarded(mode, python=python, source=source,
                                     installation=installation, wrapper=wrapper)
            finally:
                self.audit = None
        self.report['modes'][mode]['guard_removed'] = not audit.hook.exists()
        self.save_evidence()

    def qualify_guarded(self, mode, *, python, source=None, installation=None, wrapper=None):
        environment = dict(self.env)
        injected_source = source is not None and mode != 'editable'
        if injected_source and wrapper is None:
            environment['PYTHONPATH'] = str(source / 'src')
        command = ([wrapper] if wrapper is not None else
                   [installation / 'bin/queuetie'] if installation is not None else
                   [python, '-B', '-m', 'queuetie'])
        probe = self.run_command(mode + '-package-resource-probe',
            [python, '-I', '-B', '-c', PROBE, str(source / 'src') if injected_source else '-',
             json.dumps(SPECS, sort_keys=True)], env=environment)
        self.assertEqual(probe.stderr, '')
        observed = json.loads(probe.stdout)
        package = Path(observed['package'])
        if mode == 'wheel':
            self.assertTrue(package.is_relative_to(installation), observed)
            self.assertFalse(any(str(root) in item for root in self.source_roots
                                 for item in observed['sys_path']), observed)
        else:
            self.assertEqual(package, source / 'src/queuetie')
        self.assertEqual(observed['files'], self.expected_files)
        self.assertEqual(set(observed['providers']), set(PROVIDERS))
        self.assertEqual(observed['test_modules'], [])
        self.assertEqual(observed['vendor_modules'], [])
        self.assertFalse(any(observed['vendor_sdk_present'].values()), observed)
        self.assertFalse(any(observed['vendor_commands'].values()), observed)
        self.assertEqual(observed['provider_entry_points'], [])
        self.assertLessEqual({row['name'].lower() for row in observed['packages']},
                             {'pip', 'setuptools', 'queuetie'})
        expected_application = [dict(path=name.removeprefix('src/queuetie/'),
                                    size=entry['size'], sha256=entry['sha256'])
            for name, entry in manifest(ROOT).items() if name.startswith('src/queuetie/')]
        self.assertEqual(observed['application_files'], expected_application)
        if installation is not None:
            self.assertEqual(Path(observed['prefix']), installation)
        self.assertFalse(any(self.outside == root or root in self.outside.parents
                             for root in self.source_roots))

        base_options = ['--no-project', '--no-user-directory', '--no-entry-points']
        baseline = self.cli(mode + '-bundled-list', command, environment,
                            'providers', *base_options, '--no-user-config', 'list', level='metadata')
        roots = baseline['discovery']['roots']
        self.assertEqual([(root['source'], root['required'], root['path'], root['status'])
                          for root in roots], [('bundled', True, str((package / 'provider_plugins').resolve()), 'ok')])
        baseline_ids = self.assert_candidates(baseline, package, include_external=False)
        options = [*base_options, '--user-config', self.user_config,
                   '--provider-directory', self.empty_extra]
        expanded = self.cli(mode + '-configured-list', command, environment,
                            'providers', *options, 'list', level='metadata')
        self.assertEqual(self.assert_candidates(expanded, package, include_external=True), baseline_ids)
        self.assertEqual({root['path'] for root in expanded['discovery']['roots']},
                         {str(package / 'provider_plugins'), str(self.extra), str(self.empty_extra)})

        row = {
            'package': str(package), 'executable': observed['executable'], 'prefix': observed['prefix'],
            'cwd': str(self.outside), 'sys_path': observed['sys_path'],
            'packages': observed['packages'], 'python_version': observed['python_version'],
            'package_directories': observed['package_directories'],
            'vendor_sdk_present': observed['vendor_sdk_present'],
            'vendor_commands': observed['vendor_commands'],
            'provider_entry_points': observed['provider_entry_points'],
            'application_files_verified': len(observed['application_files']),
            'source_imports_absent': mode == 'wheel',
            'package_content_sha256': portable_digest(observed['files']),
            'resource_access': 'importlib.resources-and-module-loader',
            'configured_roots': [root['path'] for root in expanded['discovery']['roots']],
            'bundled_candidates': baseline_ids, 'providers': {},
        }
        self.report['modes'][mode] = row
        for provider in PROVIDERS:
            data = observed['providers'][provider]
            expected_identity = {'provider_id': provider, 'api_version': 1, 'plugin_version': '1.0.0',
                                 'description_schema': 'queuetie.' + provider + '.model.v1'}
            self.assertEqual(data['identity'], expected_identity)
            self.assertEqual(Path(data['origin']), package / 'provider_plugins' / (provider + '.py'))
            self.assertEqual(data['capability_revision'], self.revisions[provider])
            resources = {entry['path']: entry['sha256'] for entry in self.expected_files
                         if entry['path'].startswith(provider + '_data/')}
            self.assertEqual(data['loader_resources'], resources)
            self.assertEqual(data['capability_sha256'], resources[provider + '_data/capabilities.json'])

            resolved = self.cli(mode + '-resolve-' + provider, command, environment,
                'model', *options, 'describe', '--provider', provider,
                '--spec', SPECS[provider], '--strict')
            resolution = resolved['model_resolution']
            provenance = resolution.pop('provenance')
            self.assertEqual(resolved, data['result'])
            if provider not in self.results:
                self.results[provider] = resolved
            self.assertEqual(resolved, self.results[provider])
            self.assertEqual(resolved['model_override'], {'provider': provider, 'spec': SPECS[provider]})
            self.assertEqual((resolution['status'], resolution['reason']), ('valid', None))
            self.assertEqual(resolution['description']['raw_spec'], SPECS[provider])
            self.assertEqual(resolution['description']['capability_check']['revision'], self.revisions[provider])
            self.assertIs(resolution['description']['capability_check']['service_verified'], False)
            self.assertEqual(provenance['source'], 'bundled')
            self.assertEqual(provenance['authorization']['scope'], 'bundled_installation')
            self.assertIs(provenance['authorization']['trusted'], True)
            candidate = provenance['selection']['selected']['candidate']
            self.assertEqual(candidate['candidate_id'], baseline_ids[provider])
            self.assertEqual(candidate['path'], data['origin'])
            artifact_files = [entry for entry in self.expected_files
                              if entry['path'] in (provider + '.py', provider + '.provider.json')
                              or entry['path'].startswith(provider + '_data/')]
            self.assertEqual(provenance['artifact']['files'], artifact_files)
            worker = provenance['worker']
            workers = [receipt for receipt in self.report['commands'][-1]['audit']['receipts']
                       if receipt['role'] == 'worker']
            self.assertEqual([receipt['pid'] for receipt in workers], [worker['pid']])
            self.assertEqual(workers[0]['package'], str(package))
            # macOS adds __CF_USER_TEXT_ENCODING to every process; it carries no credential.
            self.assertLessEqual(set(workers[0]['environment_keys']),
                                 {'HOME', 'TMPDIR', 'PATH', 'LANG', 'LC_CTYPE', '__CF_USER_TEXT_ENCODING'})
            self.assertGreater(worker['pid'], 0)
            self.assertEqual((worker['phase'], worker['returncode']), ('parse', 0))
            self.assertTrue(worker['cleanup']['leader_reaped'])
            self.assertEqual(provenance['runtime']['package_directory'], str(package))
            row['providers'][provider] = {
                'identity': data['identity'], 'revision': data['capability_revision'],
                'capability_sha256': data['capability_sha256'],
                'artifact_content_sha256': portable_digest(artifact_files),
                'artifact_fingerprint': provenance['artifact']['fingerprint'],
                'result_sha256': portable_digest(resolved), 'worker_pid': worker['pid'],
                'selected_origin': candidate['path'],
            }
            if mode == 'wheel':
                loaded = self.cli(mode + '-inspect-' + provider, command, environment,
                    'providers', *options, 'show', provider, '--load')
                self.assertIs(loaded['passed'], True)
                self.assertEqual(loaded['inspection']['status'], 'loaded')
                self.assertEqual(loaded['inspection']['plugin'], expected_identity)
                self.assertEqual(loaded['artifact']['files'], artifact_files)
                self.assertEqual(loaded['selection']['selected']['candidate']['path'], data['origin'])
                row['providers'][provider]['installed_interface_loaded'] = True
            self.save_evidence()

        self.offline_workflow(mode, command, environment, package)

    def offline_workflow(self, mode, command, environment, package):
        conventional = Path(environment['XDG_CONFIG_HOME']) / 'queuetie/queuetie.toml'
        self.assertFalse(conventional.exists(), 'user provider configuration must be absent')
        # Defaults, rather than --no-user-* flags, must work without optional plugins.
        inventory = self.cli(mode + '-empty-defaults', command, environment,
                             'providers', 'list', level='metadata')
        ids = self.assert_candidates(inventory, package, include_external=False)
        self.assertEqual(ids, self.report['modes'][mode]['bundled_candidates'])
        for provider in PROVIDERS:
            shown = self.cli(mode + '-metadata-' + provider, command, environment,
                             'providers', 'show', provider, level='metadata')
            self.assertTrue(shown['metadata_only'])
        alternate = self.outside.parent / (mode + ' alternate project café Ω')
        self.cli(mode + '-alternate-init', command, environment,
                 '--root', alternate, 'init', level='ordinary')
        rooted = [*command, '--root', alternate]
        listed = self.cli(mode + '-alternate-list', rooted, environment,
                          'providers', 'list', level='metadata')
        self.assertEqual(self.assert_candidates(listed, package, include_external=False), ids)
        for provider in PROVIDERS:
            result = self.cli(mode + '-empty-resolve-' + provider, rooted, environment,
                              'model', 'describe', '--provider', provider,
                              '--spec', SPECS[provider], '--strict')
            provenance = result['model_resolution'].pop('provenance')
            self.assertEqual(result, self.results[provider])
            workers = [row for row in self.report['commands'][-1]['audit']['receipts']
                       if row['role'] == 'worker']
            self.assertEqual([row['pid'] for row in workers], [provenance['worker']['pid']])
            self.assertEqual(provenance['selection']['selected']['candidate']['root'],
                             str(package / 'provider_plugins'))
        # The inherited all-verb newcomer/maintainer scenario retains all of its
        # assertions. Only its subprocess adapter and CWD change for this matrix.
        def smoke_run(argv, *, cwd, env, expected, input):
            level = 'runtime' if 'model' in argv else 'metadata'
            return self.run_command(mode + '-inherited-smoke', argv, cwd=cwd,
                                    env=env, expected=expected, input=input, level=level)
        smoke = release_scenario(command, self.outside.parent / (mode + ' smoke café Ω'),
            env=environment, cwd=self.outside, runner=smoke_run)
        self.assertTrue(smoke['passed'])
        self.assertTrue(smoke['all_canonical_verbs_exercised'])
        self.assertTrue(smoke['no_unresolved_receipts'])
        self.assertFalse(conventional.exists())
        self.report['modes'][mode]['offline'] = dict(
            empty_user_configuration=True, default_discovery=True, alternate_root=str(alternate),
            metadata_import_free=True, all_five_resolved=True, inherited_smoke_commands=smoke['commands'],
            optional_plugins_absent=True, network_sentinels=True)
        self.save_evidence()

    def cli(self, label, command, environment, *args, level='runtime'):
        process = self.run_command(label, [*command, *args, '--json'], env=environment,
                                   timeout=30, level=level)
        self.assertEqual(process.stderr, '', label)
        envelope = json.loads(process.stdout)
        self.assertIs(envelope['ok'], True)
        self.assertEqual(envelope['exit_code'], 0)
        return envelope['data']

    def assert_candidates(self, report, package, *, include_external):
        bundled = [row for row in report['candidates'] if row['candidate']['source'] == 'bundled']
        self.assertEqual(len(bundled), len(PROVIDERS))
        self.assertEqual({row['candidate']['provider_id'] for row in bundled}, set(PROVIDERS))
        expected_root = str((package / 'provider_plugins').resolve())  # discovery roots are canonical
        for row in bundled:
            provider = row['candidate']['provider_id']
            self.assertEqual(row['candidate']['root'], expected_root)
            self.assertEqual(report['providers'][provider]['selected']['candidate']['source'], 'bundled')
        external = [row for row in report['candidates'] if row['candidate']['source'] != 'bundled']
        self.assertEqual(len(external), len(PROVIDERS) if include_external else 0)
        for row in external:
            self.assertEqual(row['candidate']['root'], str(Path(self.extra).resolve()))
            self.assertFalse(row['trusted'])
        return {row['candidate']['provider_id']: row['candidate']['candidate_id'] for row in bundled}


if __name__ == '__main__':
    unittest.main()
