"""41.01: compact impact summaries in milestone reorganization previews.

The summary restates the preview: it must agree with the preview's delivery,
selection and action fields, keep previews read-only, and leave applying with
the same revision unchanged. It adds no validation.
"""
from copy import deepcopy
import json
from pathlib import Path
import subprocess
import sys
import time

from disposition_storage_support import forbid_providers, managed
from queuetie.api import Project
from queuetie.milestone_ops import change_milestone
from queuetie.milestone_reorganization import reorganize_milestones, summary_lines
from queuetie.operations import add_task, change_state, done_task, initialize
from queuetie.sequence_ops import change_sequence
from queuetie.tracker import Tracker
import test_milestone_reorganization as reorganization
from test_milestone_reorganization import decision, request
from test_product import ProductCase

SOURCE = Path(__file__).resolve().parents[1] / 'src'


def cli(root, *words):
    result = subprocess.run([sys.executable, '-B', '-m', 'queuetie', '--root', str(root), *words],
                            env={'PYTHONPATH': str(SOURCE), 'PATH': '/usr/bin:/bin'}, text=True,
                            capture_output=True, timeout=300)
    return result.returncode, result.stdout, result.stderr


class SummaryCase(ProductCase):
    # Borrow the reorganization world and helpers without inheriting (and rerunning) its tests.
    world = reorganization.MilestoneReorganizationTests.world
    transfer = reorganization.MilestoneReorganizationTests.transfer
    approve = reorganization.MilestoneReorganizationTests.approve


class ReorganizationSummaryTests(SummaryCase):

    def preview(self, raw):
        _, report = reorganize_milestones(self.root, deepcopy(raw), dry_run=True)
        return report

    def assert_agrees(self, report):
        summary = report['summary']
        delivery = report['delivery']
        self.assertEqual({r['task']: (r['before'], r['after']) for r in summary['ownership_changes']},
                         {t: (v['before'], v['after']) for t, v in delivery['ownership'].items()})
        closure = {g: (sorted(set(v['after']) - set(v['before'])), sorted(set(v['before']) - set(v['after'])))
                   for g, v in delivery['acceptance_closure'].items() if set(v['before']) != set(v['after'])}
        self.assertEqual({r['gate']: (r['added'], r['removed']) for r in summary['gate_obligations']}, closure)
        selection = report['current_selection']
        active = summary['active_task']
        self.assertEqual(active['task'], selection['before']['task'] if selection['before'] else None)
        self.assertEqual((active['kept'], active['clear_required']),
                         (selection['after'] is not None, selection['requires_clear']))
        self.assertEqual(summary['reopened'], report['required_actions']['reopen'])
        self.assertEqual(summary['can_apply'], report['can_apply'])
        return summary

    def test_ownership_transfer_summary_agrees_and_preview_stays_read_only(self):
        self.world()
        before = managed(self.root)
        with forbid_providers():
            report = self.preview(self.transfer())
        self.assertEqual(managed(self.root), before)
        summary = self.assert_agrees(report)
        self.assertEqual(summary['ownership_changes'], [dict(task='01.02', before=['red'], after=['blue'])])
        self.assertIn(dict(gate='G42.1', added=[], removed=['01.02']), summary['gate_obligations'])
        self.assertEqual(len(summary['forecast']['before']), len(summary['forecast']['after']))
        self.assertIn('Ownership changes: 1', summary_lines(summary))
        api = Project(self.root).command('move_tasks', dict(request=self.transfer()), dry_run=True)
        self.assertEqual(api.data['summary'], summary)  # the Python API exposes the same summary
        # Applying with the reviewed revision is unchanged, and nothing of the
        # summary reaches the stored event or receipt.
        raw = self.approve(self.transfer())
        reviewed = self.preview(raw)
        after, applied = reorganize_milestones(self.root, raw, expected_revision=reviewed['revision'])
        self.assertTrue(applied['changed'])
        self.assertEqual(after.milestone_membership['01.02'], ['blue'])
        self.assertNotIn('summary', json.dumps(after.state['sequence_transfers']))

    def test_legacy_gate_conversion(self):
        initialize(self.root)
        for ident in ('12.01', '12.02', 'G12.1', 'G12.2', 'G13.1'):
            add_task(self.root, ident, title=ident, requires=['G12.2'] if ident == 'G13.1' else [])
        raw = request(dict(milestones={
            'first': {'title': 'First', 'items': ['12.01'], 'gate': 'G12.1'},
            'second': {'title': 'Second', 'items': ['12.02'], 'gate': 'G12.2'}},
            convert_gates=['G12.1', 'G12.2'], gates={'G12.2': {'requires': ['G12.1']}},
            obligations=[decision('G12.1', '12.02', 'second'), decision('G12.2', '12.01', 'first')]))
        summary = self.assert_agrees(self.preview(raw))
        self.assertEqual({r['task'] for r in summary['ownership_changes']}, {'12.01', '12.02'})
        self.assertIn(dict(gate='G12.1', added=[], removed=['12.02']), summary['gate_obligations'])

    def test_sequence_move_unblocks_and_blocks_work(self):
        self.world()
        change_sequence(self.root, 'add', 'first-order', title='First', items=['01.01', '01.02'])
        change_sequence(self.root, 'add', 'second-order', title='Second', items=['02.01'])
        raw = self.transfer()
        # 01.02 leaves first-order (after 01.01) for the start of second-order (before 02.01).
        raw.update(targets=['01.02'], source={'01.02': {'sequence': 'first-order', 'position': 1}},
                   destination='second-order', position=0)
        summary = self.assert_agrees(self.preview(raw))
        self.assertEqual((summary['newly_unblocked'], summary['newly_blocked']), (['01.02'], ['02.01']))
        tracker = Tracker(self.root)
        self.assertTrue(tracker.blockers(tracker.tasks['01.02'].key))
        self.assertFalse(tracker.blockers(tracker.tasks['02.01'].key))
        forecast = summary['forecast']
        self.assertEqual(sorted(forecast['before']), sorted(forecast['after']))  # same work, maybe reordered
        self.assertEqual(forecast['added'] + forecast['removed'], [])

    def test_active_task_change_is_reported(self):
        self.world()
        for ident in ('01.01', '01.02'):
            done_task(self.root, ident, message='Implementation verified')
        change_state(self.root, 'select', ident='G42.1', reason='Review this ready acceptance gate')
        summary = self.assert_agrees(self.preview(request(dict(gates={'G42.1': {'requires': ['G43.1']}}))))
        self.assertEqual(summary['active_task'], dict(task='G42.1', kept=False, clear_required=True,
                                                      blocked_before=False, blocked_after=True,
                                                      new_blockers=['G43.1']))
        self.assertIn('G42.1', summary['newly_blocked'])
        self.assertFalse(summary['can_apply'])  # the clear still needs explicit consent
        self.assertIn('Active task: G42.1 — cleared (required); blocked after; new blockers: G43.1',
                      summary_lines(summary))

    def test_cli_summary_rendering_and_validation(self):
        self.world()
        path = self.root.parent / 'proposal.json'
        path.write_text(json.dumps(self.transfer()))
        before = managed(self.root)
        code, out, err = cli(self.root, 'move', '--request-file', str(path), '--dry-run', '--summary')
        self.assertEqual(code, 0, err)
        self.assertTrue(out.startswith('Reorganization impact summary (preview; nothing published):'))
        self.assertIn('  01.02: red -> blue', out)
        code, out, err = cli(self.root, 'move', '--request-file', str(path), '--dry-run', '--json')
        self.assertEqual(code, 0, err)
        self.assertIn('summary', json.loads(out)['data'])
        code, _, err = cli(self.root, 'move', '--request-file', str(path), '--summary')
        self.assertEqual(code, 2, err)  # --summary requires --dry-run
        self.assertEqual(managed(self.root), before)


class ReorganizationSummaryScaleTests(SummaryCase):

    def test_large_catalogue_summary_stays_compact(self):
        """600 tasks in long sequences across 20 milestones; move 10 members between two of them."""
        out = ['# Task catalogue', '']
        ids = []
        for s in range(4):
            group = f'{s + 10:02d}'
            chain = [f'{group}.{i + 1:03d}' for i in range(150)]
            ids += chain
            out += [f'## {group} — Tasks', '']
            for i, ident in enumerate(chain):
                out += [f'<a id="todo-{group}-{i + 1:03d}"></a>', '', f'- [ ] **{ident} — Task {ident}**', '',
                        f'<!-- task: {json.dumps(dict(requires=[], after=[], priority=100, unit=None))} -->', '']
            out += [f'## Sequence chain-{s} — Chain {s}', '', f'<!-- sequence: {json.dumps(dict(items=chain))} -->', '']
        for m in range(20):
            gate = f'G{50 + m}.1'
            out += [f'## {50 + m} — Tasks', '', f'<a id="todo-g{50 + m}-1"></a>', '', f'- [ ] **{gate} — Gate**', '',
                    f'<!-- task: {json.dumps(dict(requires=[], after=[], priority=100, unit=None))} -->', '']
        (self.root / 'TASKS.md').write_text('\n'.join(out), encoding='utf-8')
        initialize(self.root)
        members = {f'm{m:02d}': ids[m::20] for m in range(20)}
        for m in range(20):
            change_milestone(self.root, 'add', f'm{m:02d}', title=f'M{m}', items=members[f'm{m:02d}'],
                             gate=f'G{50 + m}.1', convert_gate=True)
        moving = members['m00'][:10]
        raw = request(dict(milestones={'m00': {'items': members['m00'][10:]},
                                       'm01': {'items': members['m01'] + moving}},
                           obligations=[decision('G50.1', t, 'm01') for t in moving]))
        started = time.monotonic()
        report = self.preview(raw)
        elapsed = time.monotonic() - started
        summary = report['summary']
        self.assertEqual(len(summary['ownership_changes']), 10)
        self.assertEqual(len(summary['forecast']['before']), 25)
        self.assertLess(len(json.dumps(summary)), 20_000)  # compact next to the full preview
        self.assertLess(len(json.dumps(summary)) * 10, len(json.dumps(report)))
        self.assertLess(elapsed, 60)  # generous CI bound
        self.assertLess(len(summary_lines(summary)), 60)

    def preview(self, raw):
        _, report = reorganize_milestones(self.root, deepcopy(raw), dry_run=True)
        return report
