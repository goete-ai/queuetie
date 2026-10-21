"""Task-state growth from milestone reorganizations at Plymux scale (43.01).

Plymux's release reflow (2026-10-20) retained twelve reorganizations whose
expanded evidence grew its state from 1.4 MB to 53 MB: every record keeps the
before and after acceptance closure of all 124 gates, and thousands of
obligation rows sharing one decision. This deterministic fixture has the same
shape: about 1,300 tasks, 124 gates with layered closures, and a run of
reorganizations that each change a few closures and withdraw many obligations.
"""
from copy import deepcopy
from functools import cache
import json
import unittest

from queuetie.milestone_reorganization import changed_only
from queuetie.state_storage import decode_state, dumps_state, encode_state

GROUPS = 31
TASKS = 42
GATES = 4
REFLOWS = 8
BUDGET = 10  # stored growth per reflow must be at least this many times smaller
# Version-2 records (43.02) keep only changed gates, so the expanded form is already
# small and absolute bounds replace the ratio. Measured: about 2.7 MB expanded per
# reflow (6.9 MB for version 1); 431 KB stored for the first reflow, which has no
# earlier lists to share, then 220-265 KB.
V2_EXPANDED = 3_000_000
V2_FIRST_STORED = 500_000
V2_STORED = 300_000


@cache
def tasks():
    return tuple(f'{group:02}.{index:03}' for group in range(1, GROUPS + 1) for index in range(1, TASKS + 1))


@cache
def gates():
    return tuple(f'G{group:02}.{index}' for group in range(1, GROUPS + 1) for index in range(1, GATES + 1))


@cache
def closures(step):
    """Layered closures: each gate covers every task of its group and the groups before it.

    Step k moves a few tasks out of k gates' scopes and adds new ones, as a reflow does.
    """
    result = {}
    for position, gate in enumerate(gates()):
        group = position // GATES + 1
        members = list(tasks()[:group * TASKS])
        gate_members = list(gates()[:(group - 1) * GATES])
        for change in range(step):
            if (position + change) % 11 == 0:
                members = [t for i, t in enumerate(members) if i % (7 + change) != 3]
                members.append(f'{group:02}.{900 + change}')
        result[gate] = sorted(members), sorted(gate_members)
    return result


def reflow(step):
    before, after = closures(step), closures(step + 1)
    decision = dict(withdrawal=dict(reason='Acceptance moved to explicit outcome/release scope; work retained.',
                                    commitment=False))
    obligations = [dict(gate=gate, prerequisite=task, **deepcopy(decision))
                   for gate in gates()[step::7] for task in before[gate][0][step::3]]
    milestones = {f'outcome-{index:02}': dict(title=f'Outcome {index}', description='Retained outcome scope. ' * 4,
                                              items=list(tasks()[index * 20:index * 20 + 9 + step]), gate=f'G{index + 1:02}.1')
                  for index in range(60)}
    delivery = dict(
        version=1, milestones=dict(before=milestones, after=deepcopy(milestones)),
        gate_prerequisites={g: dict(before=dict(requires=[], after=[]), after=dict(requires=[], after=[])) for g in gates()},
        ownership={t: dict(before=[f'outcome-{step:02}'], after=[f'outcome-{step + 1:02}']) for t in tasks()[step::90]},
        conversions=[], obligations=obligations, missing_obligations=[], unexpected_obligations=[],
        invalid_obligations=[], decisions_valid=True, explicit_replacements=[],
        acceptance_closure={g: dict(before=before[g][0], after=after[g][0], gates_before=before[g][1],
                                    gates_after=after[g][1]) for g in gates()},
        sequence_order={'reflow': dict(before=list(tasks()[:40]), after=None)}, holds={})
    return dict(operation='sequence_transfer', operation_id=f'reflow-{step}',
                request=dict(reason='Approved release reflow.', delivery=dict(
                    milestones={}, gates=[], convert_gates=[], obligations=deepcopy(obligations))),
                composition=dict(version=2, delivery=delivery))


@cache
def _reflow(step):
    return reflow(step)


@cache
def _changed_reflow(step):
    """The same reflow as new reorganizations retain it: a version-2 record."""
    value = deepcopy(_reflow(step))
    value['composition'] = dict(version=3, delivery=changed_only(value['composition']['delivery'],
                                                                 value['request']['delivery']))
    return value


def state(count, *, changed=False):
    rows = [deepcopy((_changed_reflow if changed else _reflow)(step)) for step in range(count)]
    return dict(schema=12, planning_events=[], pending_planning=None, sequence_transfers=rows, pending_transfer=None)


def expanded_size(value):
    return len((json.dumps(value, indent=2, ensure_ascii=False) + '\n').encode())


class StateStorageScaleTests(unittest.TestCase):
    def test_reorganization_growth_per_reflow_is_bounded(self):
        rows, previous = [], (len(dumps_state(state(0)).encode()), expanded_size(state(0)))
        for count in range(1, REFLOWS + 1):
            value = state(count)
            text = dumps_state(value)
            self.assertEqual(decode_state(text.encode(), 'scale'), value)
            sizes = len(text.encode()), expanded_size(value)
            stored, expanded = sizes[0] - previous[0], sizes[1] - previous[1]
            rows.append((count, stored, expanded))
            self.assertLessEqual(stored * BUDGET, expanded, (count, stored, expanded))
            previous = sizes
        # Unchanged gate prerequisites are implied too (storage schema 3, 43.07).
        self.assertEqual(json.loads(text)['planning_evidence']['schema'], 3)
        print('reorganization-state-growth: ' + ' '.join(
            f'{count}:{stored}/{expanded}' for count, stored, expanded in rows), flush=True)

    def test_version_two_records_grow_with_the_changed_gates_only(self):
        rows, previous = [], (len(dumps_state(state(0)).encode()), expanded_size(state(0)))
        for count in range(1, REFLOWS + 1):
            step = count - 1
            record = _changed_reflow(step)['composition']['delivery']
            before, after = closures(step), closures(step + 1)
            changed = {g for g in gates() if before[g] != after[g]}
            self.assertEqual(set(record['acceptance_closure']), changed)
            self.assertEqual(record['unchanged']['gates'], len(gates()) - len(changed))
            value = state(count, changed=True)
            text = dumps_state(value)
            self.assertEqual(decode_state(text.encode(), 'scale'), value)
            sizes = len(text.encode()), expanded_size(value)
            stored, expanded = sizes[0] - previous[0], sizes[1] - previous[1]
            rows.append((count, len(changed), stored, expanded))
            self.assertLess(expanded, V2_EXPANDED, count)
            self.assertLess(stored, V2_FIRST_STORED if count == 1 else V2_STORED, count)
            previous = sizes
        print('reorganization-state-growth-v2: ' + ' '.join(
            f'{count}:gates={kept}:{stored}/{expanded}' for count, kept, stored, expanded in rows), flush=True)

    def test_existing_expanded_state_reencodes_losslessly_within_budget(self):
        value = state(REFLOWS)
        expanded = (json.dumps(value, indent=2, ensure_ascii=False) + '\n').encode()
        text = dumps_state(decode_state(expanded, 'expanded')).encode()
        self.assertEqual(decode_state(text, 're-encoded'), value)
        self.assertLessEqual(len(text) * BUDGET, len(expanded), (len(text), len(expanded)))
        self.assertEqual(dumps_state(encode_state(value)).encode(), text)
        print(f'reorganization-state-reencode: expanded={len(expanded)} stored={len(text)}', flush=True)


if __name__ == '__main__':
    unittest.main()
