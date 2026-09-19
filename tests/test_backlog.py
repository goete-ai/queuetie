"""Frozen self-tracking inputs are complete, non-circular and applied only via CLI."""
from __future__ import annotations
import json
from pathlib import Path
import subprocess
import sys
from unittest import mock
from queuetie.tracker import Tracker
from test_product import ProductCase, ROOT

SEED = ROOT / 'scripts/backlog-seed.json'
SCRIPT = ROOT / 'scripts/seed_backlog.py'


class BacklogTests(ProductCase):
    def test_seed_descriptions_coverage_and_scope_are_substantive(self):
        data=json.loads(SEED.read_text())
        sequences={s['id']:s for s in data['sequences']}
        self.assertEqual(len(sequences),len(data['sequences']))
        byid={t['id']:t for t in data['tasks']}
        self.assertEqual(len(byid),len(data['tasks']))
        for task in data['tasks']:
            self.assertIn(task['sequence'], sequences)
            self.assertGreaterEqual(len(task['description'].split()),140,task['id'])
            for label in ['**Outcome:**','**Implementation scope:**','**Acceptance criteria:**',
                          '**Verification and completion evidence:**','**Dependencies and boundaries:**']:
                self.assertIn(label,task['description'])
            self.assertTrue(set(task['requires'])<=byid.keys())
        required={'explicit_sequences','self_tracking','journal_integrity','manual_completion_policy',
                  'completion_cycle_identity','completion_recovery','coherent_reads','metadata_comparison',
                  'reopen','restore','history_inspection','inventory','search','reverse_dependencies',
                  'automatic_ids','simple_onboarding','stdin_descriptions','stdin_messages','editor_workflow',
                  'non_git_deferral','date_deferral','machine_errors','consistent_dry_run','persistent_defaults',
                  'shell_completion','platform_matrix','distribution_verification','scope_boundary',
                  'progress_notes','explicit_batches','demand_led_labels'}
        self.assertTrue(required<=data['coverage'].keys())
        for ids in data['coverage'].values():
            self.assertTrue(set(ids)<=byid.keys())
        self.assertEqual([s['group'] for s in sequences.values() if s['optional']],['90'])
        self.assertGreaterEqual(len(data['exclusions']),5)

    def test_actual_command_seed_and_refusal_to_overwrite(self):
        command=[sys.executable,str(SCRIPT),'--root',str(self.root), '--log',str(self.root/'commands.jsonl')]
        result=subprocess.run(command,text=True,capture_output=True,timeout=600)
        self.assertEqual(result.returncode,0,result.stdout+result.stderr)
        seed=json.loads(SEED.read_text())
        tracker=Tracker(self.root)
        self.assertEqual(set(tracker.tasks),{t['id'] for t in seed['tasks']})
        self.assertFalse(tracker.done)
        self.assertIsNone(tracker.active())
        for task in seed['tasks']:
            actual=tracker.tasks[task['id']]
            self.assertEqual(actual.title,task['title'])
            self.assertEqual(actual.description,task['description'])
            self.assertEqual(actual.metadata['requires'],task['requires'])
            self.assertEqual(tracker.sequence_membership[task['id']],task['sequence'])
        for sequence in seed['sequences']:
            self.assertEqual(tracker.sequences[sequence['id']].items,
                             tuple(t['id'] for t in seed['tasks'] if t['sequence']==sequence['id']))
        forecast=tracker.plan(100)
        self.assertFalse(any(i.startswith('90.') for row in forecast['forecast'] for i in row['tasks']))
        self.assertEqual(len([t for t in seed['tasks'] if t['id'].startswith('90.')]),forecast['optional_excluded_pending'])
        self.assertEqual((self.root/'TODO.md').read_text(),tracker.markdown())
        records=[json.loads(line) for line in (self.root/'commands.jsonl').read_text().splitlines()]
        self.assertTrue(all(row['exit']==0 for row in records))
        self.assertTrue(all('-m' in row['argv'] and 'queuetie' in row['argv'] for row in records))
        self.assertEqual(len(records),len(seed['tasks'])+len(seed['sequences'])+4)
        before=self.files()
        again=subprocess.run(command,text=True,capture_output=True,timeout=30)
        self.assertEqual(again.returncode,2)
        self.assertIn('refusing',again.stderr)
        self.assertEqual(before,self.files())

    def test_seeder_refuses_orphan_data_and_output_path_collision(self):
        command=[sys.executable,str(SCRIPT),'--root',str(self.root)]
        path=self.root/'DONE.md';path.write_text('Handwritten notes.\n')
        before=self.files()
        result=subprocess.run(command,text=True,capture_output=True,timeout=30)
        self.assertEqual(result.returncode,2);self.assertEqual(before,self.files())
        path.unlink()
        result=subprocess.run([*command,'--log',str(self.root/'TASKS.md')],text=True,capture_output=True,timeout=30)
        self.assertEqual(result.returncode,2)
        self.assertEqual(self.files(),{})
