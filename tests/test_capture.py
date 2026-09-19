"""Small-project capture and deliberately explicit identity organization."""
import json
from queuetie.operations import initialize, add_task, done_task
from queuetie.removal import remove_tasks
from queuetie.errors import TaskError
from queuetie.tracker import Tracker
from test_product import ProductCase


class CaptureTests(ProductCase):
    def test_minimal_three_task_workflow_needs_no_git_or_metadata(self):
        self.cli('init')
        for title, ident in zip(('Draft', 'Examples', 'Publish'), ('01.01', '01.02', '01.03')):
            data=json.loads(self.cli('add', '--title', title, '--json').stdout)['data']
            self.assertEqual(data['task'], ident)
            self.assertEqual(data['priority'], 100)
            self.assertFalse(data['dependencies'])
        self.cli('status', '--all')
        self.cli('done', '01.01', '--message', 'Draft proofread.')
        self.cli('check', '--generated', '--strict-evidence')
        self.assertEqual(len(Tracker(self.root).tasks), 3)
        self.assertFalse((self.root/'.git').exists())

    def test_group_choice_creates_section_and_does_not_change_default(self):
        self.cli('init')
        for group in ('00', '04', '99'):
            data=json.loads(self.cli('add', '--group', group, '--title', 'Grouped', '--json').stdout)['data']
            self.assertEqual(data['task'], group+'.01')
        self.assertEqual(json.loads(self.cli('add','--title','Default','--json').stdout)['data']['task'],'01.01')

    def test_child_identity_is_not_a_dependency_or_inherited_completion(self):
        initialize(self.root)
        add_task(self.root, '02.04', title='Parent')
        done_task(self.root, '02.04', message='Parent complete.')
        child=json.loads(self.cli('add', '--parent', '02.04', '--title', 'Child', '--json').stdout)['data']
        self.assertEqual(child['task'], '02.04.01')
        self.assertEqual(child['state'], 'pending')
        self.assertTrue(child['selectable'])
        self.assertFalse(child['dependencies'])
        self.assertTrue(Tracker(self.root).tasks['02.04'].done)

    def test_child_gaps_descendants_archives_and_multilevel_parents(self):
        initialize(self.root)
        for ident in ('01.20', '01.20.06.03', '01.20.08'):
            add_task(self.root, ident, title=ident)
        remove_tasks(self.root, ['01.20.08'])
        self.assertEqual(add_task(self.root,parent='01.20',title='New child').added_task,'01.20.09')
        self.assertEqual(add_task(self.root,parent='01.20.06.03',title='Nested').added_task,'01.20.06.03.01')

    def test_retired_parent_and_gate_parent_are_rejected(self):
        initialize(self.root)
        add_task(self.root, '01.01', title='Retire')
        add_task(self.root, 'G01.1', title='Gate')
        remove_tasks(self.root, ['01.01'])
        for parent in ('01.01', 'G01.1', '01.99', 'bogus'):
            before=self.files()
            self.cli('add','--parent',parent,'--title','Invalid',expected=2)
            self.assertEqual(before,self.files())

    def test_conflicting_and_invalid_id_selectors_never_write(self):
        initialize(self.root)
        cases=[['01.10','--group','01'], ['01.10','--parent','01.01'],
               ['--parent','01.01','--group','01'], ['--sequence','named','--group','02'],
               ['--sequence','named','--parent','01.01']]
        cases += [['--group',g] for g in ('1','001','AA','０１','-1','', '100')]
        for args in cases:
            with self.subTest(args=args):
                before=self.files()
                self.cli('add',*args,'--title','Invalid',expected=2)
                self.assertEqual(before,self.files())
        with self.assertRaises(TaskError):
            add_task(self.root,'01.01',group='01',title='Redundant')

    def test_optional_group_capture_remains_excluded(self):
        self.cli('init','--optional-group','90')
        row=json.loads(self.cli('add','--group','90','--title','Later','--json').stdout)['data']
        self.assertEqual(row['task'],'90.01')
        self.assertFalse(row['enabled'])
        self.assertEqual(self.cli('plan','--id').stdout.strip(),'no_task')
        self.cli('done','90.01','--no-message',expected=2)
        self.cli('done','90.01','--no-message','--include-optional')

    def test_auto_child_and_group_append_report_sequence_and_order(self):
        self.cli('init')
        self.cli('add','--sequence','work','--title','Work')
        row=json.loads(self.cli('add','--group','04','--title','Parent',
                                '--in-sequence','work','--json').stdout)['data']
        self.assertEqual((row['task'],row['sequence']),('04.01','work'))
        row=json.loads(self.cli('add','--parent','04.01','--title','Child',
                                '--in-sequence','work','--json').stdout)['data']
        self.assertEqual(row['task'],'04.01.01')
        self.assertEqual(row['blockers'][0]['task'],'04.01')
        self.assertEqual(Tracker(self.root).sequences['work'].items,('04.01','04.01.01'))
        self.cli('check','--generated')

    def test_invalid_sequence_does_not_consume_candidate_id(self):
        self.cli('init')
        before=self.files()
        self.cli('add','--title','Invalid','--in-sequence','absent',expected=2)
        self.assertEqual(before,self.files())
        self.assertEqual(add_task(self.root,title='Actual').added_task,'01.01')
