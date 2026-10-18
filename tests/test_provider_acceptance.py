"""22.02 shared corpus: heterogeneous descriptions survive the same host boundary."""
from contextlib import contextmanager, ExitStack
from copy import deepcopy
import importlib
import importlib.util
import sys
import unittest
from unittest.mock import patch

from provider_acceptance_support import (ROOT, MANIFEST, FIRST_PARTY, PROVIDERS,
                                        canonical, load_corpus, read_json)
from queuetie.provider_api import InvalidModelSpecError, InvalidProviderConfigError
from queuetie.provider_contract import validate_plugin
from queuetie.provider_results import result_from_plugin, result_from_exception


@contextmanager
def no_services():
    """Positive-controlled test guard, not a sandbox claim about external plugins."""
    with ExitStack() as stack:
        guards = [stack.enter_context(patch(target, side_effect=AssertionError('offline corpus service call')))
                  for target in ('socket.socket', 'socket.create_connection', 'socket.getaddrinfo',
                                 'subprocess.Popen', 'os.system')]
        for operation in guards:
            try:
                operation()
            except AssertionError as error:
                if str(error) != 'offline corpus service call':
                    raise
            else:
                raise AssertionError('offline guard positive control failed')
            operation.reset_mock()
        yield
        for operation in guards:
            operation.assert_not_called()


@contextmanager
def plugins():
    """Load explicitly selected teaching examples without installing or discovering."""
    objects = {provider: importlib.import_module('queuetie.provider_plugins.' + provider).plugin
               for provider in FIRST_PARTY}
    names = ('qt_acceptance_tokens', 'qt_demo_json')
    saved = {name: value for name, value in sys.modules.items()
             if any(name == prefix or name.startswith(prefix + '.') for prefix in names)}
    try:
        for provider, name, path, package in (
            ('demo_tokens', names[0], ROOT/'docs/examples/providers/file/demo_tokens.py', False),
            ('demo_json', names[1], ROOT/'docs/examples/providers/entry-point/src/qt_demo_json/__init__.py', True),
        ):
            for key in tuple(sys.modules):
                if key == name or key.startswith(name + '.'):
                    del sys.modules[key]
            spec = importlib.util.spec_from_file_location(name, path,
                submodule_search_locations=[str(path.parent)] if package else None)
            module = importlib.util.module_from_spec(spec)
            sys.modules[name] = module
            spec.loader.exec_module(module)
            objects[provider] = module.plugin
        yield objects
    finally:
        for key in tuple(sys.modules):
            if any(key == prefix or key.startswith(prefix + '.') for prefix in names):
                del sys.modules[key]
        sys.modules.update(saved)


def interpret(plugin, provider, case):
    identity = validate_plugin(plugin, provider_id=provider).identity
    request = {'provider': provider, 'spec': case['spec']}
    try:
        result = plugin.parse_model_spec(case['spec'], config=deepcopy(case['config']))
    except (InvalidModelSpecError, InvalidProviderConfigError) as error:
        return result_from_exception(request, identity, error)
    return result_from_plugin(request, identity, result)


class ProviderAcceptanceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.corpus = load_corpus()

    def test_shared_index_is_complete_and_data_only(self):
        with patch('importlib.import_module', side_effect=AssertionError('provider import')):
            corpus = load_corpus()
        self.assertEqual(set(corpus), set(PROVIDERS))
        self.assertEqual(sum(row['counts']['direct'] for p, row in corpus.items() if p in FIRST_PARTY), 1666)
        self.assertEqual(sum(row['counts']['worker'] for p, row in corpus.items() if p in FIRST_PARTY), 1560)
        self.assertEqual(sum(row['counts']['direct_only'] for row in corpus.values()), 106)
        self.assertEqual(sum(row['counts']['worker'] for p, row in corpus.items() if p not in FIRST_PARTY), 33)
        self.assertEqual(len({row['fingerprint'] for row in corpus.values()}), 7)

    def test_manifest_cannot_silently_drop_provider_case_version_or_facet(self):
        document = read_json(ROOT / MANIFEST)
        changes = (
            lambda value: value['providers'].pop(),
            lambda value: value['providers'].__setitem__(1, deepcopy(value['providers'][0])),
            lambda value: value['providers'][0]['identity'].update(description_schema='invented.v2'),
            lambda value: value['providers'][0]['identity'].update(api_version=True),
            lambda value: value['providers'][0]['coverage'].pop('aliases'),
            lambda value: value['providers'][0]['coverage']['aliases'].update(case_ids=['missing-case']),
            lambda value: value['providers'][0]['counts'].update(worker=0),
            lambda value: value['providers'][0]['suites'].pop(),
            lambda value: value['providers'][0]['suites'].__setitem__(0, '../outside.json'),
            lambda value: value['providers'][-1].update(grammar=value['providers'][-2]['grammar']),
            lambda value: value.update(schema_version=True),
        )
        for change in changes:
            with self.subTest(change=changes.index(change)):
                mutated = deepcopy(document)
                change(mutated)
                with self.assertRaises(ValueError):
                    load_corpus(document=mutated)

    def test_every_literal_case_uses_exact_typed_common_host_json_offline(self):
        # Each provider crosses the identical result/exception boundary. The
        # description remains opaque to that boundary, including both examples.
        with no_services(), plugins() as selected:
            for provider, row in self.corpus.items():
                identity = row['entry']['identity']
                for case_id, case in row['cases'].items():
                    with self.subTest(provider=provider, case=case_id):
                        before = canonical(case)
                        result = interpret(selected[provider], provider, case)
                        expected = {'model_override': {'provider': provider, 'spec': case['spec']},
                            'model_resolution': deepcopy(case['expect']) | {
                                'validation_scope': 'local',
                                'plugin': {'provider': provider, 'api_version': identity['api_version'],
                                           'version': identity['plugin_version']},
                                'description_schema': identity['description_schema']}}
                        self.assertEqual(canonical(result.to_dict()), canonical(expected))
                        self.assertEqual(canonical(case), before)
                        if result.status == 'valid' and provider in FIRST_PARTY:
                            check = result.description['capability_check']
                            self.assertIs(check['service_verified'], False)
                            self.assertIs(check['effective_defaults_resolved'], False)
                            if 'alias_resolved' in check:
                                self.assertIs(check['alias_resolved'], False)
                        # A consumer cannot mutate either a later provider or
                        # an earlier result through shared nested JSON objects.
                        detached = result.to_dict()
                        detached['model_override']['spec'] = 'changed by consumer'
                        if detached['model_resolution']['description'] is not None:
                            detached['model_resolution']['description'].clear()
                        self.assertEqual(canonical(result.to_dict()), canonical(expected))

    def test_shared_coverage_retains_each_provider_interpretation_boundary(self):
        with no_services(), plugins() as selected:
            for provider, row in self.corpus.items():
                for facet, evidence in row['entry']['coverage'].items():
                    with self.subTest(provider=provider, facet=facet):
                        outcomes = [interpret(selected[provider], provider, row['cases'][name])
                                    for name in evidence['case_ids']]
                        if facet == 'invalid_combinations':
                            self.assertTrue(any(result.status == 'invalid' for result in outcomes))
                        if facet == 'diagnostics':
                            self.assertTrue(any(result.diagnostics for result in outcomes))
                            self.assertTrue(any(result.reason == 'invalid_provider_config' for result in outcomes))
                        if facet in ('versioned_descriptions', 'known_models', 'omitted_and_default_controls'):
                            self.assertTrue(any(result.status == 'valid' for result in outcomes))
                        if provider in FIRST_PARTY and facet == 'unknown_models':
                            self.assertTrue(any(result.status == 'valid' and result.diagnostics for result in outcomes))
                            self.assertTrue(any(result.status == 'invalid' for result in outcomes))
                        if provider not in FIRST_PARTY:
                            for result in outcomes:
                                if result.status == 'valid':
                                    self.assertNotIn('capability_check', result.description)
                                    self.assertNotIn('schema', result.description)
                                    self.assertNotIn('requested', result.description)

    def test_examples_have_distinct_languages_and_explicit_local_defaults(self):
        with no_services(), plugins() as selected:
            token = self.corpus['demo_tokens']['cases']
            structured = self.corpus['demo_json']['cases']
            self.assertEqual(interpret(selected['demo_tokens'], 'demo_tokens', token['default']).description,
                             {'model': 'atlas', 'effort': 'medium'})
            self.assertEqual(interpret(selected['demo_tokens'], 'demo_tokens', token['configuration']).description,
                             {'model': 'atlas', 'effort': 'low'})
            self.assertEqual(interpret(selected['demo_json'], 'demo_json', structured['default']).description,
                {'model': 'atlas', 'profile': 'fast',
                 'parameters': {'effort': 'low', 'max_output_tokens': 256, 'temperature': 1.0}})
            for provider, cases, name in (('demo_tokens', token, 'json-language'),
                                           ('demo_json', structured, 'token-language')):
                self.assertEqual(interpret(selected[provider], provider, cases[name]).status, 'invalid')


if __name__ == '__main__':
    unittest.main()
