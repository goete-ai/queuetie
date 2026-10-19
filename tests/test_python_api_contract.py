"""28.01 executable protocol design; no production facade/writer is asserted."""
import ast
from copy import deepcopy
import json
from pathlib import Path
import unittest
from unittest import mock

import python_api_contract as contract

ROOT = Path(__file__).resolve().parents[1]
FIXTURES = ROOT / 'tests/fixtures/python_api'
PROFILE = json.loads((FIXTURES / 'contract.json').read_text(encoding='utf-8'))
CORPUS = json.loads((FIXTURES / 'cases.json').read_text(encoding='utf-8'))


def context(row=None):
    result = deepcopy(CORPUS['context'])
    result.update(deepcopy((row or {}).get('facts', {})))
    return result


def request():
    return dict(schema_version=1, request_id='bulk:base', operations=[
        dict(kind='edit', target='01.01', changes=dict(priority=5))])


def fixture(case, row):
    facts, raw = context(row), deepcopy(row['request'])
    before, original = deepcopy(facts), deepcopy(raw)
    expected = row['expected']
    options = dict(expected_revision=row.get('expected_revision', CORPUS['default_revision']),
                   dry_run=row.get('dry_run', True))
    if 'error' in expected:
        with case.assertRaises(contract.ContractViolation) as caught:
            contract.review(facts, raw, **options)
        case.assertEqual(caught.exception.reason, expected['error'])
        case.assertEqual(caught.exception.code, expected['code'])
        case.assertEqual(caught.exception.publication, 'not-started')
    else:
        result = contract.review(facts, raw, **options)
        for key, value in expected.items():
            case.assertEqual(result[key], value, key)
        case.assertFalse(result['reserve_key'])
        # Caller mutation cannot affect captured observations or future reports.
        result['created_ids'].clear()
        again = contract.review(facts, raw, **options)
        if 'created_ids' in expected:
            case.assertEqual(again['created_ids'], expected['created_ids'])
    case.assertEqual(facts, before)
    case.assertEqual(raw, original)


class PythonApiContractCases(unittest.TestCase):
    pass


def bind(row):
    def test(self):
        fixture(self, row)
    test.__name__ = 'test_' + row['id']
    setattr(PythonApiContractCases, test.__name__, test)


for row in CORPUS['cases']:
    bind(row)


class PythonApiContractInvariants(unittest.TestCase):
    def refuse(self, value, reason, *, facts=None):
        with self.assertRaises(contract.ContractViolation) as caught:
            contract.review(facts or context(), value, expected_revision=CORPUS['default_revision'])
        self.assertEqual(caught.exception.reason, reason)

    def test_frozen_vocabulary_and_positive_negative_case_coverage(self):
        self.assertEqual(PROFILE['fixture_schema'], CORPUS['fixture_schema'])
        self.assertEqual(PROFILE['owner_task'], CORPUS['owner_task'])
        self.assertEqual(PROFILE['owner_task'], '28.01')
        self.assertEqual(PROFILE['api_version'], 1)
        self.assertEqual(PROFILE['errors'], contract.ERRORS)
        self.assertEqual(PROFILE['actions'], list(contract.ACTIONS))
        self.assertEqual(PROFILE['limits'], dict(bytes=contract.MAX_BYTES, depth=contract.MAX_DEPTH,
                         operations=contract.MAX_OPERATIONS, references=contract.MAX_REFERENCES,
                         model_spec_bytes=16_384, request_id_characters=128))
        rows = CORPUS['cases']
        self.assertEqual(len(rows), 53)
        self.assertEqual(len({r['id'] for r in rows}), len(rows))
        for category in ('catalogue', 'references', 'final_graph', 'consent', 'models', 'retry'):
            selected = [r for r in rows if r['category'] == category]
            self.assertTrue(any('error' in r['expected'] for r in selected), category)
            self.assertTrue(any('route' in r['expected'] for r in selected), category)
        self.assertEqual(PROFILE['operation_kinds'], ['create', 'edit', 'sequence', 'delivery'])

    def test_inventory_names_real_delivered_owners_without_promising_a_facade(self):
        for module, names in PROFILE['entrypoints'].items():
            tree = ast.parse((ROOT / 'src/queuetie' / (module + '.py')).read_text())
            symbols = {node.name for node in tree.body if isinstance(node, (ast.FunctionDef, ast.ClassDef))}
            self.assertLessEqual(set(names), symbols, module)
        self.assertNotIn('done', PROFILE['operation_kinds'])
        self.assertIn('done_task', PROFILE['individual_commands'])
        self.assertIn('sync', PROFILE['individual_commands'])
        self.assertIn('reorganize_milestones', PROFILE['entrypoints']['milestone_reorganization'])

    def test_witness_has_no_io_native_graph_provider_clock_or_publisher(self):
        tree = ast.parse(Path(contract.__file__).read_text())
        imports = {node.module for node in ast.walk(tree) if isinstance(node, ast.ImportFrom)}
        imports |= {alias.name for node in ast.walk(tree) if isinstance(node, ast.Import) for alias in node.names}
        self.assertEqual(imports, {'copy', 'hashlib', 'json', 'math', 're'})
        row = CORPUS['cases'][0]
        facts, raw = context(row), deepcopy(row['request'])
        with mock.patch('builtins.open', side_effect=AssertionError('contract performed I/O')):
            self.assertTrue(contract.review(facts, raw, expected_revision=CORPUS['default_revision'])['can_apply'])

    def test_byte_depth_and_model_limits_are_exact_utf8_boundaries(self):
        value = {'x': 'a' * (contract.MAX_BYTES - 8)}
        self.assertEqual(contract.json_value(value), value)
        value['x'] += 'a'
        with self.assertRaises(contract.ContractViolation) as caught:
            contract.json_value(value)
        self.assertEqual(caught.exception.details['limit'], 'bytes')
        for count in (32, 33):
            value = 0
            for _ in range(count):
                value = [value]
            if count == 32:
                self.assertEqual(contract.json_value(value), value)
            else:
                with self.assertRaises(contract.ContractViolation):
                    contract.json_value(value)
        raw = request()
        raw['model_validation'] = 'skip'
        pair = dict(provider='example', spec='😀' * 4096)
        raw['operations'][0]['changes'] = dict(model_override=pair)
        self.assertFalse(contract.review(context(), raw, expected_revision=CORPUS['default_revision'])['provider_work'])
        pair['spec'] += 'a'
        self.refuse(raw, 'invalid_model')

    def test_operation_reference_and_nested_mutation_budgets(self):
        raw = request()
        facts = context()
        targets = [f'03.{i:05}' for i in range(10_001)]
        facts['tasks'].extend(targets)
        raw['operations'] = [dict(kind='edit', target=t, changes=dict(priority=1)) for t in targets[:1000]]
        self.assertTrue(contract.review(facts, raw, expected_revision=CORPUS['default_revision'])['can_apply'])
        raw['operations'].append(dict(kind='edit', target=targets[1000], changes=dict(priority=1)))
        self.refuse(raw, 'limit_exceeded', facts=facts)
        raw = request()
        # The edit target is also a task-reference occurrence: 1 + 9999.
        raw['operations'][0]['changes'] = dict(requires=targets[:9999])
        self.assertTrue(contract.review(facts, raw, expected_revision=CORPUS['default_revision'])['can_apply'])
        raw['operations'][0]['changes']['requires'].append(targets[9999])
        self.refuse(raw, 'limit_exceeded', facts=facts)
        row = next(r for r in CORPUS['cases'] if r['id'] == 'missing_consent_preview')
        raw = deepcopy(row['request'])
        raw['operations'][0]['request']['delivery']['milestones'] = {f'm{i}': {'items': []} for i in range(1000)}
        self.refuse(raw, 'limit_exceeded')

    def test_strict_json_and_custom_types_cannot_invoke_conversion_hooks(self):
        with self.assertRaises(contract.ContractViolation):
            contract.decode_request('{"schema_version":1,"schema_version":1}')
        for value in (float('nan'), float('inf'), '\ud800'):
            with self.assertRaises(contract.ContractViolation):
                contract.json_value(value)
        cycle = []
        cycle.append(cycle)
        with self.assertRaises(contract.ContractViolation):
            contract.json_value(cycle)

        class Hostile(dict):
            def items(self):
                raise AssertionError('caller conversion hook ran')
        with self.assertRaises(contract.ContractViolation):
            contract.json_value(Hostile())

    def test_provisional_tokens_are_not_replaced_in_prose_or_model_specs(self):
        raw = request()
        raw['operations'] = [dict(kind='create', ref='parser', title='$parser is prose',
            description='task:$parser:completion stays prose',
            model_override=dict(provider='example', spec='$parser')),
            dict(kind='edit', target='01.01', changes=dict(requires=['task:$parser:completion']))]
        normalized, metadata = contract.normalize(context(), raw)
        self.assertEqual(normalized['operations'][0]['title'], '$parser is prose')
        self.assertEqual(normalized['operations'][0]['model_override']['spec'], '$parser')
        self.assertEqual(normalized['operations'][1]['changes']['requires'], ['task:01.03:completion'])
        self.assertEqual(metadata['created_ids'], {'parser': '01.03'})

    def test_request_identity_preserves_order_but_normalizes_objects_aliases_and_consent_sets(self):
        first = request()
        second = dict(reversed(list(first.items())))
        second['operations'] = [dict(kind='edit', target='compiler', changes=dict(priority=5))]
        a, _ = contract.normalize(context(), first)
        b, _ = contract.normalize(context(), second)
        self.assertEqual(contract.intent_digest(a), contract.intent_digest(b))
        first['operations'].append(dict(kind='edit', target='01.02', changes=dict(priority=8)))
        reverse = deepcopy(first)
        reverse['operations'].reverse()
        self.assertNotEqual(contract.intent_digest(first), contract.intent_digest(reverse))
        row = next(r for r in CORPUS['cases'] if r['id'] == 'delivery_exact_reconciliation')
        raw = deepcopy(row['request'])
        raw['operations'][0]['request']['actions']['reopen'] = ['G43.1', 'G42.1']
        reverse = deepcopy(raw)
        reverse['operations'][0]['request']['actions']['reopen'].reverse()
        a, _ = contract.normalize(context(), raw)
        b, _ = contract.normalize(context(), reverse)
        self.assertEqual(contract.intent_digest(a), contract.intent_digest(b))

    def test_noop_submission_of_a_pair_validates_but_exact_published_retry_does_not(self):
        row = next(r for r in CORPUS['cases'] if r['id'] == 'model_required_missing_refused')
        facts = context(row)
        facts['changed'] = False
        self.refuse(row['request'], 'model_validation_failed', facts=facts)
        facts.update(receipt=dict(request_id=row['request']['request_id'], request=row['request']))
        result = contract.review(facts, row['request'], expected_revision='b' * 64, dry_run=False)
        self.assertEqual(result['route'], 'retry')
        self.assertFalse(result['provider_work'])

    def test_creation_retry_uses_retained_allocation_not_next_available_candidate(self):
        raw = request()
        raw['operations'] = [dict(kind='create', ref='parser', title='Retained identity')]
        facts = context()
        facts['allocations']['parser'] = '01.99'
        facts['tasks'].append('01.03')
        facts['receipt'] = dict(request_id='bulk:base', request=deepcopy(raw), created_ids={'parser': '01.03'})
        result = contract.review(facts, raw, expected_revision='b' * 64, dry_run=False)
        self.assertEqual(result['route'], 'retry')
        self.assertEqual(result['created_ids'], {'parser': '01.03'})

    def test_request_key_and_revision_boundaries(self):
        raw = request()
        raw['request_id'] = 'a' * 128
        self.assertTrue(contract.review(context(), raw, expected_revision='a' * 64)['can_apply'])
        for key in ('', 'a' * 129, 'space in key'):
            raw['request_id'] = key
            self.refuse(raw, 'invalid_request')
        for revision in ('a' * 63, 'A' * 64, None):
            with self.assertRaises(contract.ContractViolation):
                contract.review(context(), request(), expected_revision=revision)

    def test_preview_exact_missing_and_extra_decisions_remain_detached(self):
        row = next(r for r in CORPUS['cases'] if r['id'] == 'missing_consent_preview')
        facts = context(row)
        result = contract.review(facts, row['request'], expected_revision=CORPUS['default_revision'])
        self.assertEqual(result['missing_actions']['reopen'], ['G42.1'])
        self.assertEqual(result['missing_actions']['acknowledge_gates'], ['G42.1'])
        self.assertFalse(any(result['unexpected_actions'].values()))
        result['required_actions']['reopen'].clear()
        self.assertEqual(facts['required_actions']['reopen'], ['G42.1'])


if __name__ == '__main__':
    unittest.main()
