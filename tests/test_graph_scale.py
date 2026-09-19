"""Deep finite catalogues must not depend on the Python recursion limit."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from queuetie.errors import TaskError
from queuetie.operations import initialize
from hardening_support import definition, staged


class GraphScaleTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix='queuetie graph ')
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)

    def chain(self, count, *, cycle=False, reverse=False):
        rows = [definition(f'01.{i}', requires=[f'01.{i+1}'] if i < count else ['01.1000'] if cycle else [])
                for i in range(1, count+1)]
        return ''.join(reversed(rows) if reverse else rows)

    def test_forward_dependency_chain_exceeds_default_stack_depth(self):
        limit = sys.getrecursionlimit()
        tracker = staged(self.root, self.chain(2500))
        self.assertEqual(len(tracker.tasks), 2500)
        self.assertEqual(tracker.plan(1)['forecast'][0]['tasks'], ['01.2500'])
        self.assertEqual(sys.getrecursionlimit(), limit)

    def test_same_deep_chain_in_reverse_document_order_is_valid(self):
        tracker = staged(self.root, self.chain(2500, reverse=True))
        self.assertEqual(tracker.plan(2)['forecast'][1]['tasks'], ['01.2499'])

    def test_deep_cycle_is_a_typed_validation_error_with_actual_edges(self):
        with self.assertRaises(TaskError) as raised:
            staged(self.root, self.chain(1600, cycle=True))
        self.assertEqual(raised.exception.code, 'invalid_data')
        self.assertIn('dependency cycle:', str(raised.exception))
        self.assertIn('01.1600 --requires--> 01.1000', str(raised.exception))
        self.assertNotIn('recursion', str(raised.exception))

    def test_shared_dag_branches_and_disconnected_cycle_remain_deterministic(self):
        valid = (definition('01.1', requires=['01.2', '01.3']) +
                 definition('01.2', requires=['01.4']) + definition('01.3', requires=['01.4']) +
                 definition('01.4'))
        self.assertEqual(len(staged(self.root, valid).tasks), 4)
        invalid = valid + definition('02.1', after=['02.2']) + definition('02.2', requires=['02.1'])
        with self.assertRaisesRegex(TaskError, '02.1 --after--> 02.2 ; 02.2 --requires--> 02.1'):
            staged(self.root, invalid)

    def test_deep_graph_keeps_joint_unit_internal_edge_rules(self):
        text = self.chain(1400) + definition('02.1', requires=['02.2', '01.1'], unit='pair') + definition('02.2', requires=['02.1'], unit='pair')
        tracker = staged(self.root, text)
        self.assertEqual(tracker.blockers('unit:pair'), [{'task': '01.1', 'kinds': ['requires']}])
        with self.assertRaisesRegex(TaskError, 'durable ordering inside joint unit'):
            staged(self.root, text.replace('"requires": ["02.1"], "after": []',
                                           '"requires": [], "after": ["02.1"]'))

    def test_public_check_handles_deep_graph_without_mutating_inputs(self):
        (self.root/'TASKS.md').write_text(self.chain(1800), encoding='utf-8')
        initialize(self.root)
        before = {p.name: (p.read_bytes(), p.stat().st_mtime_ns) for p in self.root.iterdir() if p.is_file()}
        result = subprocess.run([sys.executable, '-m', 'queuetie', '--root', str(self.root), 'check', '--generated', '--json'],
                                text=True, capture_output=True, timeout=60,
                                env=dict(os.environ, PYTHONPATH=str(Path(__file__).resolve().parents[1]/'src')))
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout)['data']['tasks'], 1800)
        self.assertEqual(before, {p.name: (p.read_bytes(), p.stat().st_mtime_ns) for p in self.root.iterdir() if p.is_file()})
