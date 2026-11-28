"""Named order is enforced by the existing graph and never hides data changes."""
from __future__ import annotations
import json
from pathlib import Path
import subprocess
import sys
from unittest import mock
from queuetie.catalogue import read_tasks
from queuetie.errors import TaskError
from queuetie.operations import add_task, done_task, edit_task, initialize, change_state
from queuetie.removal import remove_tasks
from queuetie.sequence_ops import change_sequence
from queuetie.sequences import read_sequences
from queuetie.storage import atomic_write
from queuetie.tracker import Tracker
from test_product import ProductCase, ROOT


class SequenceTests(ProductCase):
    def sequence(self, ident='delivery', items=(), **kwargs):
        return change_sequence(self.root, 'add', ident, title='Delivery sequence', items=list(items), **kwargs)[0]

    def test_empty_sequence_and_read_only_inventory(self):
        initialize(self.root)
        before = self.files()
        self.assertEqual(json.loads(self.cli('status', '--sequence', '--json').stdout)['data'], {'sequences': []})
        self.assertEqual(before, self.files())
        self.sequence(description='Scope and exit criteria.')
        before = self.files()
        status = json.loads(self.cli('status', '--sequence', 'delivery', '--json').stdout)['data']
        self.assertEqual((status['total'], status['status'], status['items']), (0, 'empty', []))
        self.assertEqual(status['description'], 'Scope and exit criteria.')
        self.cli('status', '--sequence')
        self.cli('status', '--sequence', 'unknown', expected=2)
        self.assertEqual(before, self.files())

    def test_append_is_atomic_and_blocks_selection_and_done_out_of_order(self):
        initialize(self.root)
        self.sequence()
        self.cli('add', '01.02', '--title', 'First step', '--in-sequence', 'delivery')
        self.cli('add', '01.01', '--title', 'Second step', '--priority', '0', '--in-sequence', 'delivery')
        tracker = Tracker(self.root)
        self.assertEqual(tracker.sequence_status('delivery')['items'], ['01.02', '01.01'])
        self.assertEqual(tracker.plan(2)['forecast'][0]['tasks'], ['01.02'])
        self.assertEqual(tracker.status('01.01')['sequence'], 'delivery')
        self.assertEqual(tracker.status('01.01')['blockers'], [{'task': '01.02', 'kinds': ['sequence delivery']}])
        before = self.files()
        self.cli('select', '01.01', '--reason', 'Cannot bypass order', expected=2)
        self.cli('done', '01.01', '--no-message', expected=2)
        self.assertEqual(before, self.files())
        self.cli('done', '01.02', '-m', 'First step verified.')
        self.assertTrue(Tracker(self.root).status('01.01')['selectable'])
        self.cli('done', '01.01', '--no-message')
        self.assertEqual(Tracker(self.root).sequence_status('delivery')['status'], 'done')
        self.cli('check', '--generated')

    def test_independent_sequences_interleave_and_respect_explicit_dependencies(self):
        self.setup_tasks()
        add_task(self.root, '02.01', title='Independent')
        add_task(self.root, '02.02', title='Consumer', requires=['01.02'])
        self.sequence(items=['01.01', '01.02'])
        self.sequence('other', ['02.01', '02.02'])
        ready = Tracker(self.root).ready_units()
        self.assertEqual([r['tasks'] for r in ready], [['01.01'], ['02.01']])
        done_task(self.root, '02.01', message='Independent step verified.')
        self.assertIn('01.02', [x['task'] for x in Tracker(self.root).status('02.02')['blockers']])

    def test_sequence_edit_preserves_task_bodies_done_and_state(self):
        self.setup_tasks()
        self.sequence(items=['01.01', '01.02'])
        old = Tracker(self.root)
        journal = (self.root/'DONE.md').read_bytes()
        state = (self.root/'task-state.json').read_bytes()
        self.cli('edit', '--sequence', 'delivery', '--title', 'Renamed', '--description', 'Updated scope.',
                 '--items', '01.02', '01.01')
        tracker = Tracker(self.root)
        self.assertEqual([t.body for t in tracker.tasks.values()], [t.body for t in old.tasks.values()])
        self.assertEqual((self.root/'DONE.md').read_bytes(), journal)
        # Only schema 9+ ABA invalidation counters advance (state is at 11 with scope history).
        unchanged = lambda raw: {k: v for k, v in json.loads(raw).items() if k != 'sequence_epochs'}
        self.assertEqual(unchanged((self.root/'task-state.json').read_bytes()), unchanged(state))
        self.assertEqual(tracker.plan(1)['forecast'][0]['tasks'], ['01.02'])
        self.assertEqual(tracker.sequences['delivery'].title, 'Renamed')
        before = self.files()
        self.cli('edit', '--sequence', 'delivery', '--title', 'Renamed', '--description', 'Updated scope.',
                 '--items', '01.02', '01.01')
        self.assertEqual(before, self.files())

    def test_remove_sequence_keeps_members_journal_and_explicit_edges(self):
        self.setup_tasks()
        edit_task(self.root, '01.02', changes={'requires': ['01.01']})
        self.sequence(items=['01.01', '01.02'])
        before = self.files()
        preview = json.loads(self.cli('remove', '--sequence', 'delivery', '--dry-run', '--json').stdout)['data']
        self.assertTrue(preview['tasks_preserved'])
        self.assertEqual(before, self.files())
        self.cli('remove', '--sequence', 'delivery')
        tracker = Tracker(self.root)
        self.assertEqual(tracker.sequences, {})
        self.assertEqual(tracker.tasks['01.02'].metadata['requires'], ['01.01'])
        self.assertEqual(tracker.status('01.02')['blockers'], [{'task': '01.01', 'kinds': ['requires']}])
        self.assertEqual((self.root/'DONE.md').read_bytes(), before['DONE.md'][0])

    def test_task_removal_requires_explicit_membership_edit(self):
        self.setup_tasks()
        self.sequence(items=['01.01', '01.02'])
        for args in [('01.01',), ('01.01', '01.02'), ('01.01', '--dry-run')]:
            before = self.files()
            self.cli('remove', *args, expected=2)
            self.assertEqual(before, self.files())
        self.cli('edit', '--sequence', 'delivery', '--items', '01.02')
        self.cli('remove', '01.01')
        self.cli('check', '--generated')
        self.assertEqual(Tracker(self.root).sequence_status('delivery')['items'], ['01.02'])

    def test_graph_cycle_reports_sequence_edge_and_never_publishes(self):
        self.setup_tasks()
        edit_task(self.root, '01.01', changes={'requires': ['01.02']})
        before = self.files()
        result = self.cli('add', '--sequence', 'delivery', '--title', 'Loop', '--items', '01.01', '01.02', expected=2)
        self.assertIn('sequence delivery', result.stderr)
        self.assertIn('dependency cycle', result.stderr)
        self.assertEqual(before, self.files())

    def test_cycle_message_leads_with_explicit_edges_and_condenses_sequence_runs(self):
        # 47.02 reproduction: one explicit edge closes a loop through a seven-task sequence.
        initialize(self.root)
        members = [f'01.{n:02d}' for n in range(4, 11)]
        for ident in members:
            add_task(self.root, ident, title='Step ' + ident)
        change_sequence(self.root, 'add', 'long', title='Long', items=members)
        before = self.files()
        result = self.cli('edit', '01.04', '--after', '01.10', expected=2)
        self.assertEqual(result.stderr.strip(), 'queuetie: dependency cycle: explicit edge 01.04 --after--> 01.10; '
                         'full loop of 7 edges: 01.04 --after--> 01.10 ; 01.10 to 01.04 by sequence long order (6 edges)')
        error = json.loads(self.cli('--json', 'edit', '01.04', '--after', '01.10', expected=2).stderr)['error']
        self.assertEqual((error['code'], error['details']['reason']), ('invalid_data', 'dependency_cycle'))
        # The complete loop stays in details, in loop order; explicit_edges is the explicit subset.
        self.assertEqual(error['details']['cycle'],
                         [dict(task='01.04', prerequisite='01.10', kinds=['after'])] +
                         [dict(task=later, prerequisite=earlier, kinds=['sequence long'])
                          for earlier, later in reversed(list(zip(members, members[1:])))])
        self.assertEqual(error['details']['explicit_edges'], [dict(task='01.04', prerequisite='01.10', kinds=['after'])])
        self.assertEqual(before, self.files())
        # Two explicit edges are both named first; each sequence run is one clause.
        for ident in ('02.01', '02.02', '02.03'):
            add_task(self.root, ident, title='Other ' + ident)
        change_sequence(self.root, 'add', 'other', title='Other', items=['02.01', '02.02', '02.03'])
        edit_task(self.root, '01.05', changes={'requires': ['02.03']})
        result = self.cli('edit', '02.01', '--after', '01.08', expected=2)
        self.assertEqual(result.stderr.strip(), 'queuetie: dependency cycle: explicit edges 01.05 --requires--> 02.03 ; '
                         '02.01 --after--> 01.08; full loop of 7 edges: 01.05 --requires--> 02.03 ; 02.03 to 02.01 by '
                         'sequence other order (2 edges) ; 02.01 --after--> 01.08 ; 01.08 to 01.05 by sequence long order (3 edges)')

    def test_cycle_of_only_implicit_edges_says_so(self):
        initialize(self.root)
        for ident in ('01.01', '01.02', 'G01.1'):
            add_task(self.root, ident, title='Work ' + ident)
        before = self.files()
        result = self.cli('add', 'gate-first', '--sequence', '--title', 'Gate first', '--items', 'G01.1', '01.01', '01.02',
                          expected=2)
        self.assertEqual(result.stderr.strip(), 'queuetie: dependency cycle: no explicit edge; full loop of 2 edges: '
                         '01.01 --sequence gate-first--> G01.1 ; G01.1 --group implementation--> 01.01')
        error = json.loads(self.cli('--json', 'add', 'gate-first', '--sequence', '--title', 'Gate first', '--items',
                                    'G01.1', '01.01', '01.02', expected=2).stderr)['error']
        self.assertEqual((error['code'], error['details']['explicit_edges'], len(error['details']['cycle'])),
                         ('invalid_data', [], 2))
        self.assertEqual(before, self.files())

    def test_joint_members_cannot_be_separate_steps(self):
        self.setup_tasks()
        edit_task(self.root, '01.01', changes={'unit': 'pair'})
        edit_task(self.root, '01.02', changes={'unit': 'pair'})
        before = self.files()
        with self.assertRaisesRegex(TaskError, 'joint work-unit'):
            self.sequence(items=['01.01', '01.02'])
        self.assertEqual(before, self.files())

    def test_optional_to_required_order_is_rejected(self):
        initialize(self.root, optional_groups=['90'])
        add_task(self.root, '90.01', title='Optional')
        add_task(self.root, '01.01', title='Required')
        before = self.files()
        with self.assertRaisesRegex(TaskError, 'required work cannot depend on optional'):
            self.sequence(items=['90.01', '01.01'])
        self.assertEqual(before, self.files())

    def test_gate_closure_and_sequence_order_both_apply(self):
        self.setup_tasks()
        add_task(self.root, 'G01.1', title='Delivery gate')
        self.sequence(items=['01.01', '01.02', 'G01.1'])
        self.cli('done', 'G01.1', '-m', 'Premature', expected=2)
        for ident in ['01.01', '01.02', 'G01.1']:
            self.cli('done', ident, '-m', 'Verified ' + ident)
        before = self.files()
        self.cli('add', '01.03', '--title', 'Invalidates completed gate', '--in-sequence', 'delivery', expected=2)
        self.assertEqual(before, self.files())

    def test_sequence_completion_must_be_a_prefix(self):
        self.setup_tasks()
        done_task(self.root, '01.02', message='Finished independently.')
        before = self.files()
        with self.assertRaisesRegex(TaskError, 'completed task'):
            self.sequence(items=['01.01', '01.02'])
        self.assertEqual(before, self.files())
        self.sequence(items=['01.02', '01.01'])
        path = self.root/'TASKS.md'
        path.write_text(path.read_text().replace('- [x] **01.02', '- [ ] **01.02').replace('- [ ] **01.01', '- [x] **01.01'))
        self.cli('check', expected=2)

    def test_sequence_edits_cannot_block_active_work(self):
        self.setup_tasks()
        self.sequence(items=['01.01', '01.02'])
        change_state(self.root, 'select', ident='01.01')
        before = self.files()
        self.cli('edit', '--sequence', 'delivery', '--items', '01.02', '01.01', expected=2)
        self.assertEqual(before, self.files())
        self.cli('select', '--clear')
        self.cli('edit', '--sequence', 'delivery', '--items', '01.02', '01.01')

    def test_duplicate_ids_membership_unknown_and_retired_rejected_without_writes(self):
        self.setup_tasks()
        self.sequence(items=['01.01'])
        for ident, items in [('delivery', []), ('other', ['01.01']), ('other', ['01.02', '01.02']),
                             ('other', ['99.99']), ('Upper', []), ('bad--slug', []), ('other', [None])]:
            before = self.files()
            with self.assertRaises(TaskError):
                self.sequence(ident, items)
            self.assertEqual(before, self.files())
        remove_tasks(self.root, ['01.02'])
        with self.assertRaisesRegex(TaskError, 'unknown sequence task'):
            self.sequence('other', ['01.02'])

    def test_append_unknown_sequence_does_not_create_task(self):
        self.setup_tasks()
        before = self.files()
        self.cli('add', '01.03', '--title', 'Not created', '--in-sequence', 'missing', expected=2)
        self.assertEqual(before, self.files())

    def test_unsequenced_and_sequenced_rendering_with_custom_paths(self):
        initialize(self.root, paths={'tasks':'plan/All tasks.md', 'todo':'view/TODO.md'})
        add_task(self.root, '01.01', title='First')
        add_task(self.root, '01.02', title='Independent')
        self.sequence(items=['01.01'])
        todo=(self.root/'view/TODO.md').read_text()
        self.assertIn('## Sequences', todo)
        self.assertIn('### delivery — Delivery sequence', todo)
        self.assertIn('## All remaining unsequenced tasks by group', todo)
        self.assertIn('../plan/All%20tasks.md#todo-01-01', todo)
        self.assertIn('../plan/All%20tasks.md#todo-01-02', todo)
        self.cli('check', '--generated')

    def test_fenced_sequence_examples_are_not_parsed(self):
        self.setup_tasks()
        example='```markdown\n## Sequence fake — Example\n<!-- sequence: {"items": ["99.99"]} -->\n```'
        edit_task(self.root, '01.02', changes={'description': example})
        self.sequence(description=example)
        self.assertEqual(list(Tracker(self.root).sequences), ['delivery'])
        self.assertEqual(Tracker(self.root).tasks['01.02'].description, example)

    def test_orphan_malformed_and_duplicate_metadata_detected(self):
        initialize(self.root)
        self.sequence()
        path = self.root/'TASKS.md'
        original = path.read_text()
        variants=[original+'\n<!-- sequence: {"items": []} -->\n',
                  original+'\n<!-- sequence: invalid -->\n',
                  original.replace('## Sequence delivery', '## Sequence Upper'),
                  original.replace('{"items": []}', '{"items": [], "other": 1}'),
                  original.replace('{"items": []}', '{"items": [], "items": []}'),
                  original.replace('{"items": []}', '{bad json}'),
                  original.replace('{"items": []}', '{"items": "01.01"}'),
                  original.replace('<!-- sequence:', 'text before metadata\n<!-- sequence:')]
        for value in variants:
            path.write_text(value)
            before = self.files()
            self.cli('check', expected=2)
            self.assertEqual(before, self.files())
        path.write_text(original)

    def test_description_cannot_inject_sequence_structure(self):
        self.setup_tasks()
        before=self.files()
        for description in ['## Sequence injected — Title', '<!-- sequence: {"items": []} -->']:
            with self.assertRaises(TaskError):
                edit_task(self.root, '01.01', changes={'description':description})
            with self.assertRaises(TaskError):
                self.sequence(description=description)
        self.assertEqual(before, self.files())

    def test_crlf_local_edits_and_task_insertion_preserve_sequences(self):
        self.setup_tasks()
        self.sequence(items=['01.01'], description='First line.\nSecond line.')
        p=self.root/'TASKS.md';p.write_bytes(p.read_bytes().replace(b'\n', b'\r\n'))
        self.cli('edit', '--sequence', 'delivery', '--title', 'Café')
        self.cli('add', '01.03', '--title', 'Same group', '--in-sequence', 'delivery')
        self.cli('add', '02.01', '--title', 'New group')
        self.cli('edit', '--sequence', 'delivery', '--description', 'Changed.\nStill intact.')
        self.assertNotIn(b'\n', p.read_bytes().replace(b'\r\n', b''))
        t=Tracker(self.root)
        self.assertEqual(t.sequences['delivery'].items, ('01.01','01.03'))
        self.assertEqual(t.tasks['01.02'].description, 'Second acceptance criteria.')
        self.cli('check','--generated')

    def test_invalid_flag_combinations_fail_before_project_access(self):
        from queuetie.cli import main
        cases=[['add','--sequence','s','--title','S','--priority','100'],
               ['edit','--sequence','s','--after','01.01'], ['edit','01.01','--items','01.02'],
               ['status','--sequence','s','--context'], ['remove','--sequence','s','--allow-done'],
               ['remove','--sequence','s','t'], ['status','--sequence','--include-optional']]
        with mock.patch('queuetie.cli.discover_root', side_effect=AssertionError('unexpected read')):
            for argv in cases:
                with self.subTest(argv=argv), mock.patch('sys.stderr'), self.assertRaises(SystemExit) as raised:
                    main(argv)
                self.assertEqual(raised.exception.code,2)

    def test_description_file_and_empty_membership_edit(self):
        self.setup_tasks()
        p=self.root/'scope.md';p.write_text('Scope from file.\n')
        self.cli('add','--sequence','delivery','--title','Delivery','--description-file',str(p),
                 '--items','01.01','01.02')
        self.cli('edit','--sequence','delivery','--items','--description','')
        result=Tracker(self.root).sequence_status('delivery')
        self.assertEqual((result['items'],result['description']),([],''))
        self.cli('edit','--sequence','delivery',expected=2)

    def test_interrupted_sequence_changes_recover_with_sync(self):
        self.setup_tasks()
        for boundary in ['TASKS.md','TODO.md']:
            with self.subTest(boundary=boundary):
                name='case-'+boundary.split('.')[0].lower()
                before=(self.root/'TASKS.md').read_bytes()
                def write(path,text):
                    if path.name==boundary:
                        raise OSError('injected sequence write failure')
                    atomic_write(path,text)
                with mock.patch('queuetie.operations.atomic_write',side_effect=write), self.assertRaises(OSError):
                    self.sequence(name)
                if boundary=='TASKS.md':
                    self.assertEqual(before,(self.root/'TASKS.md').read_bytes())
                    self.sequence(name)
                self.cli('sync')
                self.cli('check','--generated')
                self.assertIn(name,Tracker(self.root).sequences)

    def test_sequence_publication_detects_noncooperating_editor_change(self):
        self.setup_tasks()
        original=atomic_write
        def write(path,text):
            original(path,text)
            if path.name=='TASKS.md':
                with (self.root/'DONE.md').open('a') as stream:
                    stream.write('External note.\n')
        with mock.patch('queuetie.operations.atomic_write',side_effect=write), self.assertRaises(TaskError):
            self.sequence()
        self.assertIn('External note.',(self.root/'DONE.md').read_text())
        self.cli('sync'); self.cli('check','--generated')

    def test_concurrent_appends_preserve_every_member_and_order(self):
        import os
        initialize(self.root); self.sequence()
        env=dict(os.environ,PYTHONPATH=str(ROOT/'src'))
        processes=[subprocess.Popen([sys.executable,'-m','queuetie','--root',str(self.root),'add',f'01.{i:02}',
                                     '--title',f'Concurrent {i}','--in-sequence','delivery'],
                                    env=env,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
                   for i in range(1,5)]
        def cleanup():
            for proc in processes:
                if proc.poll() is None: proc.kill()
                proc.communicate()
        self.addCleanup(cleanup)
        for proc in processes:
            out,err=proc.communicate(timeout=60);self.assertEqual(proc.returncode,0,out+err)
        t=Tracker(self.root)
        items=t.sequences['delivery'].items
        self.assertEqual(set(items),{f'01.{i:02}' for i in range(1,5)})
        self.assertEqual([r['tasks'][0] for r in t.plan(4)['forecast']],list(items))
        self.cli('check','--generated')
