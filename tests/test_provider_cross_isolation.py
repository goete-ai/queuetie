"""22.02: provider-local revisions cannot redefine a neighbour's language.

These are disposable revision experiments, not new provider catalogue facts.
All production source/resources are copied byte for byte before an experiment;
only a temporary provider is changed and explicitly approved again. Fresh public
resolutions intentionally replace an old invocation: an invocation is allowed
to invalidate conservatively when discovery or trust changes.
"""
from contextlib import contextmanager
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import re
import shutil
import tempfile
import unittest

from queuetie.model_overrides import validate_model_override
from queuetie.provider_artifacts import capture_artifact
from queuetie.provider_configuration import resolve_provider_configuration
from queuetie.provider_resolution import ProviderResolver
from queuetie.provider_trust import UserTrustStore


ROOT = Path(__file__).resolve().parents[1]
FIRST_PARTY = ('codex', 'claude', 'grok', 'kimi', 'deepseek')
PROVIDERS = (*FIRST_PARTY, 'demo_tokens', 'demo_json')
EXAMPLES = ROOT / 'docs/examples/providers'
SYNTHETIC_MODEL = 'cross-isolation-model'


def canonical(value):
    """Do not let Python's bool/int or int/float equality hide a wire change."""
    return json.dumps(value, ensure_ascii=True, sort_keys=True,
                      allow_nan=False, separators=(',', ':'))


def source_fingerprints():
    return {path.relative_to(ROOT).as_posix(): hashlib.sha256(path.read_bytes()).hexdigest()
            for path in sorted((ROOT / 'src').rglob('*'))
            if path.is_file() and '__pycache__' not in path.parts
            and path.suffix not in ('.pyc', '.pyo')}


def reference_suite(provider):
    if provider in FIRST_PARTY:
        path = ROOT / f'tests/fixtures/provider_{provider}/conformance-1.json'
    else:
        kind = 'file' if provider == 'demo_tokens' else 'entry-point'
        path = EXAMPLES / kind / 'corpus.json'
    return json.loads(path.read_text(encoding='utf-8'))


class ProviderCrossIsolationTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory(prefix='qt provider cross isolation ')
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name).resolve()
        self.project = self.root / 'project'
        self.plugins = self.project / 'plugins'
        self.plugins.mkdir(parents=True, mode=0o700)
        self.store = UserTrustStore(self.root / 'user/trust', self.project)
        production = ROOT / 'src/queuetie/provider_plugins'
        for provider in FIRST_PARTY:
            for suffix in ('.py', '.provider.json'):
                shutil.copy2(production / (provider + suffix), self.plugins)
            shutil.copytree(production / (provider + '_data'), self.plugins / (provider + '_data'))
        shutil.copy2(EXAMPLES / 'file/demo_tokens.py', self.plugins)
        shutil.copytree(EXAMPLES / 'entry-point/src/qt_demo_json', self.plugins / 'qt_demo_json')
        # The same shipped JSON grammar is loaded through the public file-plugin
        # seam here. Installation/entry-point qualification has its own suite.
        (self.plugins / 'demo_json.py').write_text('from qt_demo_json import plugin\n', encoding='utf-8')
        (self.plugins / 'demo_json.provider.json').write_text(json.dumps({
            'schema_version': 1,
            'files': ['qt_demo_json/__init__.py', 'qt_demo_json/profiles.py'],
        }), encoding='utf-8')
        self.bindings = {}
        configuration = self.configuration()
        for candidate in configuration.registry(configuration.discover()).candidates:
            if candidate.source == 'file' and candidate.provider_id in PROVIDERS:
                self.bindings[candidate.provider_id] = candidate.candidate_id
        self.assertEqual(set(self.bindings), set(PROVIDERS))
        for provider in PROVIDERS:
            self.approve(provider)
        self.suites = {provider: reference_suite(provider) for provider in PROVIDERS}
        # Both acceptance and rejection are compared in every unaffected peer.
        self.probes = {provider: tuple(next(case for case in suite['cases']
            if case['expect']['status'] == status and not case['config'])
            for status in ('valid', 'invalid')) for provider, suite in self.suites.items()}
        source_before = source_fingerprints()
        self.addCleanup(lambda: self.assertEqual(source_fingerprints(), source_before))

    def configuration(self, settings=None):
        return resolve_provider_configuration(project_root=self.project, environment={}, project={
            'discovery': {'directories': ['plugins'], 'include_user': False,
                          'include_entry_points': False},
            'bindings': self.bindings,
            'settings': {} if settings is None else settings,
        })

    def artifact(self, provider):
        configuration = self.configuration()
        candidates = configuration.registry(configuration.discover()).candidates
        selected = next(candidate for candidate in candidates
                        if candidate.candidate_id == self.bindings[provider])
        return capture_artifact(selected, project_root=self.project)

    def approve(self, provider):
        artifact = self.artifact(provider)
        self.store.approve(artifact)
        return artifact

    def resolve(self, provider, raw, config=None):
        pair = {'provider': provider, 'spec': raw}
        original = deepcopy(pair)
        # Core validates only the unchanged structural pair, including syntax
        # which the provider's current version deliberately rejects.
        validate_model_override(pair)
        self.assertEqual(pair, original)
        resolver = ProviderResolver(self.configuration({provider: config or {}}), self.store)
        result = resolver.resolve(pair)
        self.assertEqual(result.resolution.model_override, original)
        self.assertEqual(result.provenance['source'], 'file')
        self.assertEqual(result.provenance['selection']['reason'], 'explicit_binding')
        self.assertEqual(result.provenance['worker']['returncode'], 0, result.to_dict())
        self.assertTrue(result.provenance['worker']['cleanup']['leader_reaped'])
        self.assertEqual(result.provenance['worker']['cleanup']['errors'], [])
        self.assertEqual((result.stdout, result.stderr), (b'', b''))
        return result.resolution.to_dict()['model_resolution']

    def expected(self, provider, case):
        identity = self.suites[provider]['identity']
        return deepcopy(case['expect']) | {
            'validation_scope': 'local',
            'plugin': {'provider': provider, 'api_version': identity['api_version'],
                       'version': identity['plugin_version']},
            'description_schema': identity['description_schema'],
        }

    def assert_reference(self, provider):
        for case in self.probes[provider]:
            with self.subTest(peer=provider, reference_case=case['id']):
                actual = self.resolve(provider, case['spec'], case['config'])
                self.assertEqual(canonical(actual), canonical(self.expected(provider, case)))

    def baseline(self):
        for provider in PROVIDERS:
            self.assert_reference(provider)
        return {provider: self.artifact(provider).fingerprint for provider in PROVIDERS}

    def assert_peers_unchanged(self, changed, fingerprints):
        self.assertNotEqual(self.artifact(changed).fingerprint, fingerprints[changed])
        for provider in PROVIDERS:
            if provider != changed:
                self.assertEqual(self.artifact(provider).fingerprint, fingerprints[provider])
                self.assert_reference(provider)

    @contextmanager
    def temporary_revision(self, provider, changes):
        saved = {self.plugins / name: (self.plugins / name).read_bytes() for name in changes}
        try:
            for name, content in changes.items():
                (self.plugins / name).write_bytes(content)
            self.approve(provider)
            yield
        finally:
            for path, content in saved.items():
                path.write_bytes(content)
            self.approve(provider)

    def test_each_first_party_capability_and_description_revision_is_local(self):
        fingerprints = self.baseline()
        for provider in FIRST_PARTY:
            with self.subTest(revised_provider=provider):
                before = self.resolve(provider, SYNTHETIC_MODEL, {'unknown_model_policy': 'reject'})
                self.assertEqual((before['status'], before['reason']), ('invalid', 'invalid_model_spec'))
                self.assertEqual([item['code'] for item in before['diagnostics']],
                                 ['invalid_model_spec', provider + '.unknown_model'])
                positive = self.probes[provider][0]
                capability_name = provider + '_data/capabilities.json'
                table = json.loads((self.plugins / capability_name).read_bytes())
                old_revision = table['revision']
                new_revision = provider + '-isolated-test-revision'
                known_model = positive['expect']['description']['requested']['model']
                table['models'][SYNTHETIC_MODEL] = deepcopy(table['models'][known_model])
                table['revision'] = new_revision
                capability_bytes = (canonical(table) + '\n').encode('ascii')
                source = (self.plugins / (provider + '.py')).read_text(encoding='utf-8')
                source, pin_count = re.subn(r"^CAPABILITY_SHA256 = '[0-9a-f]{64}'$",
                    'CAPABILITY_SHA256 = ' + repr(hashlib.sha256(capability_bytes).hexdigest()),
                    source, flags=re.MULTILINE)
                self.assertEqual(pin_count, 1)
                old_schema = self.suites[provider]['identity']['description_schema']
                new_schema = f'queuetie.{provider}.isolated-test.v2'
                source = source.replace(old_revision, new_revision).replace(old_schema, new_schema)
                source = source.replace("plugin_version = '1.0.0'", "plugin_version = '2.0.0-test'")
                schema_name = provider + '_data/description-schema.json'
                schema = (self.plugins / schema_name).read_text(encoding='utf-8')
                schema = schema.replace(old_schema, new_schema).replace(old_revision, new_revision)
                schema = schema.replace(f'urn:queuetie:{provider}:model:v1',
                                        f'urn:queuetie:{provider}:isolated-test:v2')
                changes = {provider + '.py': source.encode('utf-8'),
                           capability_name: capability_bytes, schema_name: schema.encode('utf-8')}
                with self.temporary_revision(provider, changes):
                    actual = self.resolve(provider, SYNTHETIC_MODEL, {'unknown_model_policy': 'reject'})
                    expected = self.expected(provider, positive)
                    expected['plugin']['version'] = '2.0.0-test'
                    expected['description_schema'] = new_schema
                    expected['description']['schema'] = new_schema
                    expected['description']['raw_spec'] = SYNTHETIC_MODEL
                    expected['description']['requested']['model'] = SYNTHETIC_MODEL
                    expected['description']['capability_check']['revision'] = new_revision
                    self.assertEqual(canonical(actual), canonical(expected))
                    self.assertFalse(actual['description']['capability_check']['service_verified'])
                    self.assert_peers_unchanged(provider, fingerprints)
                    for peer in FIRST_PARTY:
                        if peer != provider:
                            unknown = self.resolve(peer, SYNTHETIC_MODEL, {'unknown_model_policy': 'reject'})
                            self.assertEqual([item['code'] for item in unknown['diagnostics']],
                                             ['invalid_model_spec', peer + '.unknown_model'])
                self.assertEqual(self.artifact(provider).fingerprint, fingerprints[provider])

    def test_third_party_token_grammar_extension_needs_no_core_change(self):
        fingerprints = self.baseline()
        raw = 'atlas@ultra'
        before = self.resolve('demo_tokens', raw)
        self.assertEqual(before['status'], 'invalid')
        self.assertEqual([item['code'] for item in before['diagnostics']],
                         ['invalid_model_spec', 'token_syntax'])
        source = (self.plugins / 'demo_tokens.py').read_text(encoding='utf-8')
        self.assertEqual(source.count('low|medium|high'), 2)
        source = source.replace('low|medium|high', 'low|medium|high|ultra')
        source = source.replace("plugin_version = '1.0.0'", "plugin_version = '2.0.0-test'")
        source = source.replace('demo_tokens.model.v1', 'demo_tokens.model.v2')
        with self.temporary_revision('demo_tokens', {'demo_tokens.py': source.encode('utf-8')}):
            expected = self.expected('demo_tokens', self.probes['demo_tokens'][0])
            expected['description']['effort'] = 'ultra'
            expected['plugin']['version'] = '2.0.0-test'
            expected['description_schema'] = 'demo_tokens.model.v2'
            self.assertEqual(canonical(self.resolve('demo_tokens', raw)), canonical(expected))
            self.assert_peers_unchanged('demo_tokens', fingerprints)

    def test_third_party_json_grammar_and_helper_update_needs_no_core_change(self):
        fingerprints = self.baseline()
        raw = '{"model":"atlas","controls":{"temperature":0}}'
        self.assertEqual(self.resolve('demo_json', raw)['status'], 'invalid')
        source_name = 'qt_demo_json/__init__.py'
        source = (self.plugins / source_name).read_text(encoding='utf-8')
        self.assertIn("'model', 'profile', 'options'", source)
        self.assertIn("data.get('options', {})", source)
        source = source.replace("'model', 'profile', 'options'", "'model', 'profile', 'controls'")
        source = source.replace("data.get('options', {})", "data.get('controls', {})")
        source = source.replace("plugin_version = '1.0.0'", "plugin_version = '2.0.0-test'")
        source = source.replace('demo_json.model.v1', 'demo_json.model.v2')
        helper_name = 'qt_demo_json/profiles.py'
        helper = (self.plugins / helper_name).read_text(encoding='utf-8')
        self.assertEqual(helper.count("'max_output_tokens': 256"), 1)
        helper = helper.replace("'max_output_tokens': 256", "'max_output_tokens': 512")
        with self.temporary_revision('demo_json', {
                source_name: source.encode('utf-8'), helper_name: helper.encode('utf-8')}):
            expected = self.expected('demo_json', self.probes['demo_json'][0])
            expected['plugin']['version'] = '2.0.0-test'
            expected['description_schema'] = 'demo_json.model.v2'
            expected['description']['parameters'].update(max_output_tokens=512, temperature=0)
            self.assertEqual(canonical(self.resolve('demo_json', raw)), canonical(expected))
            old_grammar = '{"model":"atlas","options":{"temperature":0}}'
            self.assertEqual(self.resolve('demo_json', old_grammar)['status'], 'invalid')
            self.assert_peers_unchanged('demo_json', fingerprints)

    def test_damaged_provider_resource_does_not_disable_other_grammars(self):
        fingerprints = self.baseline()
        with self.temporary_revision('codex', {'codex_data/capabilities.json': b'{}\n'}):
            actual = self.resolve('codex', self.probes['codex'][0]['spec'])
            self.assertEqual((actual['status'], actual['reason']), ('plugin_error', 'import_failed'))
            self.assertIsNone(actual['description'])
            self.assert_peers_unchanged('codex', fingerprints)


if __name__ == '__main__':
    unittest.main()
