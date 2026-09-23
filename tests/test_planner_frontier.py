"""Differential semantics and structural work bounds for advisory forecasting."""
from copy import deepcopy
from datetime import date
import json
from pathlib import Path
import random
import tempfile
import unittest
from unittest import mock
from hardening_support import definition, sequence, staged
from planner_reference import reference_plan
from model_units_support import scheduling_projection
from queuetie.tracker import empty_state


def waiting_state():
    return dict(schema=6, current=None, deferrals={}, selections=[], removed={},
                pending_removal=None, completions={}, pending_completion=None,
                lifecycle=[], pending_lifecycle=None, deferral_events=[])


def wait(kind, number=1):
    record = dict(mode=kind, reason='Independent waiting rationale', at_commit=None, history=[])
    if kind == 'commits':
        record.update(at_commit='a'*40, for_commits=number)
    if kind == 'date':
        record.update(until=f'2026-09-{number:02}', timezone='UTC')
    return record


class PlannerFrontierTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory(prefix='queuetie frontier ')
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)

    def parity(self, tracker, counts=(1, 3, 10, 100)):
        before = deepcopy((tracker.state, tracker.tasks, tracker.edges, tracker.units, tracker.done))
        for count in counts:
            with self.subTest(count=count):
                # The frozen scheduling oracle deliberately has no model annotations.
                self.assertEqual(scheduling_projection(tracker.plan(count)),
                                 scheduling_projection(reference_plan(tracker, count)))
        self.assertEqual(before, (tracker.state, tracker.tasks, tracker.edges, tracker.units, tracker.done))

    def test_seeded_dags_joint_units_partial_completion_policy_and_all_wait_modes(self):
        for seed in range(45):
            rng = random.Random(seed)
            rows, groups, finished = [], [], set()
            for index in range(14):
                group = '01' if index < 10 else '90'
                members = [f'{group}.{index+1}.{j+1}' for j in range(rng.randint(1,3))]
                unit = f'work-{index}' if len(members)>1 else None
                for ident in members:
                    dependencies = rng.sample([t for g in groups for t in g], k=min(rng.randrange(4), sum(map(len, groups))))
                    if unit and rng.randrange(2):
                        dependencies += [t for t in members if t != ident]
                    done = rng.randrange(4) == 0
                    if done: finished.add(ident)
                    rows.append(definition(ident, requires=dependencies, priority=rng.randrange(5), unit=unit, done=done))
                groups.append(members)
            rng.shuffle(rows)
            state=waiting_state()
            for ident in (i for members in groups for i in members):
                roll=rng.randrange(6)
                if roll<3:
                    state['deferrals'][ident] = wait(('indefinite','date','commits')[roll], rng.choice((5,16,25)))
            for optional in (False, True):
                with self.subTest(seed=seed, include_optional=optional):
                    tracker=staged(self.root, ''.join(rows),state=deepcopy(state),optional_groups=['90'],include_optional=optional)
                    tracker.head='b'*40; tracker.commit_distances={'a'*40:10}
                    # An old active selection can coexist with a later explicit
                    # wait or excluded policy; forecasting must retain that fact.
                    candidates=[i for i in tracker.tasks if i not in tracker.done]
                    chosen=rng.choice(candidates)
                    tracker.state['current']=dict(task=chosen,reason='Retained selection',at_commit=None)
                    self.parity(tracker)

    def test_sequences_gates_gate_groups_and_optional_branch(self):
        text=(definition('01.3')+definition('01.1')+definition('01.2')+
              definition('G01.1')+definition('G01.2')+definition('02.1',requires=['G01'])+
              definition('90.1')+definition('90.2')+
              sequence('required',['01.3','01.1','01.2'])+sequence('optional',['90.2','90.1']))
        self.parity(staged(self.root,text,optional_groups=['90']))
        self.parity(staged(self.root,text,optional_groups=['90'],include_optional=True))

    def test_joint_prerequisite_referenced_by_two_members_unlocks_once(self):
        text=(definition('01.1')+definition('02.1',unit='pair',requires=['01.1'])+
              definition('02.2',unit='pair',requires=['01.1'])+definition('G02.1'))
        tracker=staged(self.root,text)
        self.parity(tracker)
        self.assertEqual([r['tasks'] for r in tracker.plan()['forecast']], [['01.1'],['02.1','02.2'],['G02.1']])

    def test_completed_joint_member_does_not_keep_an_obsolete_blocker(self):
        text=(definition('01.1',done=True,unit='pair',requires=['02.1'])+
              definition('01.2',unit='pair')+definition('02.1',priority=1000))
        tracker=staged(self.root,text)
        self.parity(tracker)
        self.assertEqual(tracker.plan(1)['forecast'][0]['tasks'],['01.2'])

    def test_fallbacks_never_unlock_dependants_or_change_original_blockers(self):
        state=waiting_state()
        state['deferrals']={'01.1':wait('indefinite'), '02.1':wait('date',25), '02.2':wait('commits',5)}
        text=(definition('01.1')+definition('01.2',requires=['01.1'])+
              definition('02.1',unit='pair')+definition('02.2',unit='pair')+
              definition('03.1')+definition('03.2',requires=['03.1','01.2']))
        tracker=staged(self.root,text,state=state)
        tracker.commit_distances={'a'*40:2}
        self.parity(tracker)
        forecast=tracker.plan(20)['forecast']
        self.assertEqual({t for r in forecast for t in r['tasks']},{'01.1','02.1','02.2','03.1'})

    def test_exact_count_boundary_reports_more_work_not_a_premature_stop(self):
        state=waiting_state();state['deferrals']={'01.2':wait('indefinite')}
        tracker=staged(self.root,definition('01.1')+definition('01.2'),state=state)
        self.parity(tracker,counts=(1,2,3))
        self.assertEqual(tracker.plan(1)['after_forecast'],'more work')
        self.assertEqual(tracker.plan(2)['after_forecast'],'all ready work deferred')

    def test_no_pending_tasks_and_only_excluded_work(self):
        for text in ('',definition('01.1',done=True),definition('90.1')):
            self.parity(staged(self.root,text,optional_groups=['90']))

    def test_active_work_priority_and_expired_deferrals_preserve_ranking(self):
        text=''.join(definition(f'01.{i}',priority=i%3) for i in range(1,8))
        state=waiting_state();state['deferrals']={'01.2':wait('date',5),'01.3':wait('indefinite')}
        state['current']=dict(task='01.3',reason='Keep active work',at_commit=None)
        tracker=staged(self.root,text,state=state)
        self.parity(tracker)
        self.assertEqual([r['tasks'] for r in tracker.plan(2)['forecast']],[['01.3'],['01.2']])

    def test_full_forecast_has_linear_preparation_not_quadratic_blocker_scans(self):
        n=700
        tracker=staged(self.root,''.join(definition(f'01.{i}') for i in range(1,n+1)))
        with mock.patch.object(tracker,'pending_units',wraps=tracker.pending_units) as pending, \
             mock.patch.object(tracker,'blockers',wraps=tracker.blockers) as blockers:
            report=tracker.plan(n)
        self.assertEqual(len(report['forecast']),n)
        self.assertLessEqual(pending.call_count,2)
        self.assertLessEqual(blockers.call_count,2*n)

    def test_date_wait_evaluation_is_not_repeated_per_forecast_step(self):
        n=200;state=waiting_state()
        state['deferrals']={f'01.{i}':wait('date',5) for i in range(1,n+1)}
        tracker=staged(self.root,''.join(definition(f'01.{i}') for i in range(1,n+1)),state=state)
        with mock.patch.object(tracker,'deferral',wraps=tracker.deferral) as evaluated:
            tracker.plan(n)
        self.assertLessEqual(evaluated.call_count,2*n)

    def test_repeated_calls_rebuild_frontier_for_policy_and_state_changes(self):
        tracker=staged(self.root,definition('01.1')+definition('90.1'),optional_groups=['90'])
        first=deepcopy(tracker.plan())
        tracker.include_optional=True
        self.parity(tracker)
        self.assertEqual(len(tracker.plan()['forecast']),2)
        tracker.include_optional=False
        self.assertEqual(tracker.plan(),first)
        tracker.state['deferrals']['01.1']=wait('indefinite')
        self.parity(tracker)

    def test_plymux_complete_response_matches_scan_reference(self):
        fixture=Path(__file__).with_name('fixtures')/'plymux'
        tracker=staged(self.root,(fixture/'TASKS.md').read_text(encoding='utf-8'),
                       state=json.loads((fixture/'task-state.json').read_text()), optional_groups=['13'])
        self.parity(tracker,counts=(1,10,500))
