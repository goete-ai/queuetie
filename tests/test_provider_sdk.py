"""14.01: public types and explicit interface checks, not provider discovery."""
from __future__ import annotations

from dataclasses import FrozenInstanceError
from enum import IntEnum
from functools import wraps
import inspect
from pathlib import Path
import subprocess
import sys
from types import ModuleType, SimpleNamespace
import unittest

from queuetie.provider_api import (
    Diagnostic, InvalidModelSpecError, InvalidProviderConfigError,
    ModelSpecResult, ProviderPlugin, PROVIDER_API_VERSION,
)
from queuetie.provider_contract import (
    DESCRIPTION_SCHEMA_MAX_CHARS, PLUGIN_VERSION_MAX_CHARS, PluginContractError,
    PluginIdentity, validate_plugin, validate_plugin_module,
)

ROOT = Path(__file__).resolve().parents[1]


def parse(raw_spec, *, config):
    return ModelSpecResult({'raw': raw_spec, 'option': config.get('option')})


def candidate(**changes):
    fields = dict(api_version=PROVIDER_API_VERSION, provider_id='example',
                  plugin_version='9.0.0+data.2026', description_schema='example.model.v2',
                  parse_model_spec=parse)
    fields.update(changes)
    return SimpleNamespace(**fields)


class PublicProviderTypesTests(unittest.TestCase):
    def test_exported_sdk_surface_is_explicit(self):
        from queuetie import provider_api
        self.assertEqual(set(provider_api.__all__), {
            'PROVIDER_API_VERSION', 'JSONValue', 'JSONObject', 'ProviderConfig', 'Severity',
            'Diagnostic', 'ModelSpecResult', 'InvalidModelSpecError', 'InvalidProviderConfigError',
            'ModelSpecParser', 'ProviderPlugin'})
        self.assertEqual(PROVIDER_API_VERSION, 1)
        for name in provider_api.__all__:
            self.assertTrue(hasattr(provider_api, name))

    def test_results_are_data_containers_not_validation_claims(self):
        description = {'model': 'opaque'}
        warning = Diagnostic('alias_used', 'An alias was used.', severity='warning', start=0, end=3)
        result = ModelSpecResult(description, (warning,))
        self.assertEqual(result.description, description)
        self.assertEqual(result.diagnostics, (warning,))
        self.assertEqual(ModelSpecResult({}).diagnostics, ())
        with self.assertRaises(FrozenInstanceError): result.description = {}  # type: ignore[misc]
        with self.assertRaises(FrozenInstanceError): warning.code = 'changed'  # type: ignore[misc]
        # Immutability is deliberately shallow; task 14.02 must validate and
        # detach nested values, never assume dataclasses establish conformance.
        self.assertIs(result.description, description)
        self.assertIsNone(Diagnostic('code', 'message').start)
        self.assertEqual(Diagnostic('code', 'message').severity, 'error')

    def test_documented_exceptions_remain_distinct_and_retain_diagnostics(self):
        diagnostics = [Diagnostic('bad_option', 'Rejected.')]
        for kind in (InvalidModelSpecError, InvalidProviderConfigError):
            error = kind('Problem.', diagnostics=diagnostics)
            self.assertEqual(str(error), 'Problem.')
            self.assertEqual(error.args, ('Problem.',))
            self.assertEqual(error.diagnostics, tuple(diagnostics))
            diagnostics.append(Diagnostic('another', 'Second.'))
            self.assertEqual(len(error.diagnostics), len(diagnostics) - 1)
            self.assertEqual(kind('Problem.').diagnostics, ())
        self.assertFalse(issubclass(InvalidModelSpecError, InvalidProviderConfigError))
        self.assertFalse(issubclass(InvalidProviderConfigError, InvalidModelSpecError))
        self.assertFalse(issubclass(PluginContractError, InvalidModelSpecError))

    def test_protocol_is_for_structural_typing_not_runtime_membership(self):
        plugin = candidate()
        self.assertNotIn(ProviderPlugin, type(plugin).__mro__)
        with self.assertRaises(TypeError): isinstance(plugin, ProviderPlugin)
        self.assertEqual(validate_plugin(plugin, provider_id='example').identity.api_version, 1)

    def test_existing_import_and_cli_do_not_import_sdk_or_discover_providers(self):
        snippet = """
import sys
from queuetie.cli import main
assert main(['--version']) == 0
assert 'queuetie.provider_api' not in sys.modules
assert 'queuetie.provider_contract' not in sys.modules
assert 'queuetie.provider_plugins' not in sys.modules
"""
        run = subprocess.run([sys.executable, '-B', '-c', snippet], capture_output=True, text=True, timeout=30)
        self.assertEqual(run.returncode, 0, run.stderr)
        self.assertEqual(run.stderr, '')

    def test_sdk_sources_use_minimum_supported_python_syntax(self):
        import ast
        for name in ('provider_api.py', 'provider_contract.py'):
            ast.parse((ROOT/'src/queuetie'/name).read_text(), feature_version=(3, 11))
        # This is syntax compatibility, not a claim of a Python 3.11 test run.
        self.assertTrue((ROOT/'src/queuetie/py.typed').is_file())


class ProviderContractTests(unittest.TestCase):
    def assert_bad(self, plugin, code, member, *, provider_id='example'):
        with self.assertRaises(PluginContractError) as caught:
            validate_plugin(plugin, provider_id=provider_id)
        self.assertEqual(caught.exception.code, code)
        self.assertEqual(caught.exception.member, member)
        return caught.exception

    def test_duck_typed_instance_needs_no_base_class_or_annotations(self):
        plugin = candidate()
        checked = validate_plugin(plugin, provider_id='example')
        self.assertEqual(checked.identity, PluginIdentity(1, 'example', '9.0.0+data.2026', 'example.model.v2'))
        self.assertIs(checked.parse_model_spec, parse)
        self.assertEqual(checked.parse_model_spec('  literal\r\n', config={}).description['raw'], '  literal\r\n')

    def test_file_module_and_entrypoint_object_share_the_same_contract(self):
        module = ModuleType('fixture'); module.plugin = candidate()
        self.assertEqual(validate_plugin_module(module, provider_id='example'),
                         validate_plugin(module.plugin, provider_id='example'))

    def test_missing_export_does_not_call_dynamic_module_getattr(self):
        module = ModuleType('fixture')
        module.__getattr__ = lambda name: self.fail('dynamic module exports must not be evaluated')
        with self.assertRaises(PluginContractError) as caught:
            validate_plugin_module(module, provider_id='example')
        self.assertEqual(caught.exception.code, 'missing_export')
        self.assertEqual(caught.exception.member, 'plugin')

    def test_module_checker_rejects_non_modules(self):
        with self.assertRaises(PluginContractError) as caught:
            validate_plugin_module(candidate(), provider_id='example')
        self.assertEqual(caught.exception.code, 'invalid_module')

    def test_classes_modules_and_none_are_not_instantiated_or_used_as_plugins(self):
        class Factory:
            def __new__(cls): raise AssertionError('must not instantiate plugins')
        for plugin in (None, Factory, ModuleType('plugin')):
            with self.subTest(plugin=type(plugin).__name__):
                self.assert_bad(plugin, 'invalid_plugin', 'plugin')

    def test_every_required_member_is_checked(self):
        for member in ('api_version', 'provider_id', 'plugin_version', 'description_schema', 'parse_model_spec'):
            plugin = candidate(); delattr(plugin, member)
            with self.subTest(member=member): self.assert_bad(plugin, 'missing_member', member)

    def test_expected_identity_is_mandatory_and_checked_before_plugin_access(self):
        class Trap:
            def __getattribute__(self, name): raise AssertionError('must validate caller identity first')
        for identity in (None, 1, '', 'Example', '../example', 'example\n', 'a'*65, 'é'):
            with self.subTest(identity=repr(identity)), self.assertRaises(ValueError):
                validate_plugin(Trap(), provider_id=identity)
        with self.assertRaises(TypeError): validate_plugin(candidate())

    def test_api_is_an_exact_integer_not_a_coerced_version(self):
        class Version(IntEnum): ONE = 1
        for version in (True, False, '1', 1.0, None, Version.ONE, [], {}):
            with self.subTest(version=repr(version)):
                self.assert_bad(candidate(api_version=version), 'invalid_member', 'api_version')

    def test_unsupported_integer_api_versions_are_distinct(self):
        for version in (-1, 0, 2, 999):
            with self.subTest(version=version):
                self.assert_bad(candidate(api_version=version), 'unsupported_api_version', 'api_version')

    def test_unsupported_api_does_not_access_or_call_the_parser(self):
        class Future:
            api_version = 2
            @property
            def parse_model_spec(self): raise AssertionError('must stop before parser inspection')
        self.assert_bad(Future(), 'unsupported_api_version', 'api_version')

    def test_provider_identifiers_follow_native_grammar_and_exact_identity(self):
        for identity in ('a', 'example', 'a_' + 'x'*62, 'a-b_09'):
            with self.subTest(identity=identity):
                self.assertEqual(validate_plugin(candidate(provider_id=identity), provider_id=identity).identity.provider_id, identity)
        for identity in (None, True, 1, '', 'Example', 'é', 'example\n', '../example', 'a'*65):
            with self.subTest(identity=repr(identity)):
                self.assert_bad(candidate(provider_id=identity), 'invalid_member', 'provider_id')
        self.assert_bad(candidate(provider_id='other'), 'provider_identity_mismatch', 'provider_id')

    def test_metadata_string_subclasses_are_not_coerced_or_trusted(self):
        class Text(str): pass
        for member, value in (('provider_id', 'example'), ('plugin_version', '1'), ('description_schema', 'x.v1')):
            with self.subTest(member=member):
                self.assert_bad(candidate(**{member:Text(value)}), 'invalid_member', member)

    def test_version_and_schema_are_independent_bounded_opaque_tokens(self):
        for member, maximum in (('plugin_version', PLUGIN_VERSION_MAX_CHARS),
                                ('description_schema', DESCRIPTION_SCHEMA_MAX_CHARS)):
            with self.subTest(member=member):
                value = 'x' * maximum
                self.assertEqual(getattr(validate_plugin(candidate(**{member:value}), provider_id='example').identity, member), value)
                for invalid in (None, False, 1, '', ' ', 'x y', 'x\n', 'x\x1b', 'é', 'x'*(maximum+1)):
                    with self.subTest(invalid=repr(invalid)):
                        self.assert_bad(candidate(**{member:invalid}), 'invalid_member', member)
        self.assertEqual(validate_plugin(candidate(plugin_version='2026.9+local', description_schema='urn:example:model:v4'),
                                         provider_id='example').identity.description_schema, 'urn:example:model:v4')

    def test_member_errors_have_safe_messages_and_explicit_causes(self):
        secret = 'not-configuration\x1b[31m'
        class Broken:
            @property
            def api_version(self): raise RuntimeError(secret)
        error = self.assert_bad(Broken(), 'member_access_failed', 'api_version')
        self.assertNotIn(secret, str(error))
        self.assertIsInstance(error.__cause__, RuntimeError)
        self.assertEqual(str(error.__cause__), secret)

    def test_member_interrupts_and_exit_are_not_mislabeled(self):
        for exception in (KeyboardInterrupt, SystemExit):
            class Broken:
                @property
                def api_version(self): raise exception()
            with self.subTest(exception=exception), self.assertRaises(exception):
                validate_plugin(Broken(), provider_id='example')

    def test_noncallable_and_callable_class_parsers_are_rejected(self):
        class Factory:
            def __init__(self, raw_spec, *, config): self.fail = 'not a result'
        for parser in (None, 'parse', 1, {}, Factory):
            with self.subTest(parser=type(parser).__name__):
                self.assert_bad(candidate(parse_model_spec=parser), 'invalid_member', 'parse_model_spec')

    def test_normal_positional_only_static_and_class_methods_are_accepted(self):
        class Parsers:
            def normal(self, raw_spec, *, config): return parse(raw_spec, config=config)
            def positional(self, raw_spec, /, *, config): return parse(raw_spec, config=config)
            static = staticmethod(parse)
            @classmethod
            def class_method(cls, raw_spec, *, config): return parse(raw_spec, config=config)
        for name in ('normal', 'positional', 'static', 'class_method'):
            with self.subTest(name=name):
                checked = validate_plugin(candidate(parse_model_spec=getattr(Parsers(), name)), provider_id='example')
                self.assertEqual(checked.parse_model_spec('x', config={}).description['raw'], 'x')

    def test_callable_instance_parser_is_accepted(self):
        class Parser:
            def __call__(self, raw_spec, *, config): return parse(raw_spec, config=config)
        parser = Parser()
        self.assertIs(validate_plugin(candidate(parse_model_spec=parser), provider_id='example').parse_model_spec, parser)

    def test_wrong_call_shapes_are_rejected_without_invocation(self):
        signatures = ('()', '(raw_spec)', '(raw_spec, config)', '(raw_spec, config, /)',
                      '(*, raw_spec, config)', '(raw_spec, *, config=None)', '(raw_spec=None, *, config)',
                      '(text, *, config)', '(raw_spec, *, settings)', '(raw_spec, extra, *, config)',
                      '(raw_spec, *, config, extra=1)', '(*args, **kwargs)', '(raw_spec, *, config, **kwargs)',
                      '(raw_spec, *args, config)')
        for signature in signatures:
            namespace = {}
            exec('def bad'+signature+':\n    raise AssertionError("must not call parser")\n', namespace)
            with self.subTest(signature=signature):
                self.assert_bad(candidate(parse_model_spec=namespace['bad']), 'invalid_signature', 'parse_model_spec')

    def test_validation_never_invokes_parser_or_evaluates_annotation_strings(self):
        calls = []
        def parser(raw_spec, *, config):
            calls.append((raw_spec, config)); return ModelSpecResult({})
        parser.__annotations__ = {'raw_spec':'__import__("missing_annotation_trap")',
                                  'config':'not valid Python!', 'return':'DoesNotExist'}
        validate_plugin(candidate(parse_model_spec=parser), provider_id='example')
        self.assertEqual(calls, [])
        self.assertNotIn('missing_annotation_trap', sys.modules)

    def test_decorators_are_checked_as_called_not_unwrapped(self):
        @wraps(parse)
        def generic(*args, **kwargs): return parse(*args, **kwargs)
        @wraps(parse)
        def explicit(raw_spec, *, config): return parse(raw_spec, config=config)
        self.assert_bad(candidate(parse_model_spec=generic), 'invalid_signature', 'parse_model_spec')
        self.assertIs(validate_plugin(candidate(parse_model_spec=explicit), provider_id='example').parse_model_spec, explicit)

    def test_uninspectable_signature_is_a_contract_error_not_a_probe_call(self):
        def broken(raw_spec, *, config): self.fail('must not probe calls')
        broken.__signature__ = 'bad signature'
        error = self.assert_bad(candidate(parse_model_spec=broken), 'invalid_signature', 'parse_model_spec')
        self.assertIsInstance(error.__cause__, (TypeError, ValueError))
        class Broken:
            def __call__(self, raw_spec, *, config): self.fail('must not probe calls')
            @property
            def __signature__(self): raise RuntimeError('untrusted annotation error')
        error = self.assert_bad(candidate(parse_model_spec=Broken()), 'invalid_signature', 'parse_model_spec')
        self.assertNotIn('untrusted annotation error', str(error))

    def test_signature_descriptor_cannot_forge_a_contract_error(self):
        forged = PluginContractError('forged', 'credentials', '\x1b[31mforged output')
        class Parser:
            def __call__(self, raw_spec, *, config): raise AssertionError('do not call')
            @property
            def __signature__(self): raise forged
        error = self.assert_bad(candidate(parse_model_spec=Parser()), 'invalid_signature', 'parse_model_spec')
        self.assertIs(error.__cause__, forged)
        self.assertNotIn('forged', str(error))
        self.assertNotIn('\x1b', str(error))

    def test_async_and_generator_functions_and_callable_instances_are_rejected(self):
        async def coroutine(raw_spec, *, config): return ModelSpecResult({})
        def generator(raw_spec, *, config): yield ModelSpecResult({})
        async def async_generator(raw_spec, *, config): yield ModelSpecResult({})
        for parser in (coroutine, generator, async_generator):
            class Callable:
                __call__ = staticmethod(parser)
            for value in (parser, Callable()):
                with self.subTest(parser=parser.__name__, value=type(value).__name__):
                    self.assert_bad(candidate(parse_model_spec=value), 'unsupported_callable', 'parse_model_spec')

    def test_identity_and_callable_are_captured_once_and_not_refetched(self):
        reads = {}
        original = candidate()
        class Dynamic:
            def __getattr__(self, name):
                reads[name] = reads.get(name, 0) + 1
                return getattr(original, name)
        checked = validate_plugin(Dynamic(), provider_id='example')
        self.assertEqual(reads, {name:1 for name in vars(original)})
        original.plugin_version = 'changed'; original.provider_id = 'other'
        original.parse_model_spec = lambda *args, **kwargs: self.fail('must use captured callable')
        self.assertEqual(checked.identity.plugin_version, '9.0.0+data.2026')
        self.assertEqual(checked.parse_model_spec('x', config={}).description['raw'], 'x')
        with self.assertRaises(FrozenInstanceError): checked.identity.provider_id = 'other'
        with self.assertRaises(FrozenInstanceError): checked.parse_model_spec = parse

    def test_only_raw_string_and_explicit_config_are_in_the_call_contract(self):
        captured = []
        raw = '\ufeff  raw café 🧠\r\n\t${HOME}<!-- task: -->\x1b\u202e'
        config = {'option':'explicit', 'nested':{'value':[1, True, None]}}
        def parser(raw_spec, *, config):
            captured.append((raw_spec, config)); return ModelSpecResult({'raw':raw_spec})
        binding = validate_plugin(candidate(parse_model_spec=parser), provider_id='example')
        result = binding.parse_model_spec(raw, config=config)
        self.assertEqual(result.description['raw'].encode('utf-8'), raw.encode('utf-8'))
        self.assertEqual(captured, [(raw, config)])
        self.assertIs(captured[0][1], config)  # binding is not a transport/deep-copy boundary
        with self.assertRaises(TypeError): binding.parse_model_spec(raw)
        with self.assertRaises(TypeError): binding.parse_model_spec(raw, config)
        with self.assertRaises(TypeError): binding.parse_model_spec(raw, config=config, tracker=object())

    def test_expected_and_unexpected_call_failures_are_not_reclassified_by_interface_checks(self):
        failures = (InvalidModelSpecError('spec'), InvalidProviderConfigError('config'),
                    RuntimeError('unexpected'), TypeError('implementation bug'), SystemExit(9), KeyboardInterrupt())
        for failure in failures:
            def parser(raw_spec, *, config): raise failure
            with self.subTest(kind=type(failure).__name__):
                checked = validate_plugin(candidate(parse_model_spec=parser), provider_id='example')
                with self.assertRaises(type(failure)) as caught: checked.parse_model_spec('x', config={})
                self.assertIs(caught.exception, failure)

    def test_interface_check_does_not_trust_or_assert_a_return_annotation(self):
        def wrong(raw_spec, *, config) -> ModelSpecResult: return object()
        # The result boundary belongs to 14.02. Interface success is NOT a valid
        # resolution and must never be represented as one by later callers.
        self.assertEqual(validate_plugin(candidate(parse_model_spec=wrong), provider_id='example').identity.api_version, 1)


if __name__ == '__main__':
    unittest.main()
