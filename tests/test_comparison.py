"""All authoritative scheduling changes are observable without importing a merge."""
import json
from queuetie.comparison import compare_catalogues
from queuetie.operations import add_task, edit_task, initialize
from queuetie.sequence_ops import change_sequence
from queuetie.tracker import Tracker
from test_product import ProductCase


class ComparisonTests(ProductCase):
    def incoming(self,text=None):
        path=self.root/'incoming.md'
        path.write_bytes((self.root/'TASKS.md').read_bytes() if text is None else text.encode('utf-8'))
        return path

    def test_priority_requires_after_and_unit_only_changes_are_reported(self):
        self.setup_tasks()
        original=(self.root/'TASKS.md').read_text()
        tracker=Tracker(self.root);t=tracker.tasks['01.02']
        for field,value in [('priority',5),('requires',['01.01']),('after',['01.01']),('unit','joint')]:
            metadata={**t.metadata,field:value}
            path=self.incoming(original[:t.metadata_start]+json.dumps(metadata)+original[t.metadata_end:])
            before=self.files()
            result=json.loads(self.cli('compare',str(path),expected=1).stdout)
            self.assertEqual(result['metadata_changes'][0]['task'],'01.02')
            self.assertEqual(result['metadata_changes'][0]['fields'][field]['incoming'],value)
            self.assertEqual(result['definition_changes'],[])
            self.assertEqual(before,self.files())

    def test_dependency_and_key_order_are_cosmetic_but_edge_removal_is_not(self):
        self.setup_tasks();add_task(self.root,'01.03',title='Third',requires=['01.01','01.02'])
        local=Tracker(self.root);t=local.tasks['01.03'];metadata={**t.metadata,'requires':['01.02','01.01']}
        text=local.catalogue_text[:t.metadata_start]+json.dumps(metadata,sort_keys=True)+local.catalogue_text[t.metadata_end:]
        path=self.incoming(text);self.cli('compare',str(path))
        path.write_text(text.replace('["01.02", "01.01"]','["01.02"]'))
        self.cli('compare',str(path),expected=1)

    def test_sequence_member_order_title_description_presence(self):
        self.setup_tasks();change_sequence(self.root,'add','delivery',title='Delivery',description='Real work',items=['01.01','01.02'])
        original=(self.root/'TASKS.md').read_text()
        for text in [original.replace('["01.01", "01.02"]','["01.02", "01.01"]'),
                     original.replace('Sequence delivery — Delivery','Sequence delivery — Renamed'),
                     original.replace('Real work','Different work'),
                     original[:original.index('## Sequence')]]:
            path=self.incoming(text);before=self.files()
            result=json.loads(self.cli('compare',str(path),expected=1).stdout)
            self.assertEqual(result['sequence_changes'][0]['sequence'],'delivery')
            self.assertEqual(before,self.files())

    def test_crlf_is_equivalent_but_prose_filenames_and_internal_spacing_are_not(self):
        self.setup_tasks();edit_task(self.root,'01.01',changes={'description':'Read TODO.md.\n\nKeep  two spaces. café'})
        text=(self.root/'TASKS.md').read_text()
        self.cli('compare',str(self.incoming(text.replace('\n','\r\n'))))
        for revised in [text.replace('TODO.md','TASKS.md'),text.replace('Keep  two','Keep two')]:
            result=json.loads(self.cli('compare',str(self.incoming(revised)),expected=1).stdout)
            self.assertIn('01.01',result['definition_changes'])

    def test_invalid_metadata_unknown_edges_and_cycles_are_errors_not_differences(self):
        self.setup_tasks();text=(self.root/'TASKS.md').read_text()
        for revised in [text.replace('"priority": 100','"priority": true',1),
                        text.replace('"requires": []','"requires": ["99.99"]',1),
                        text.replace('"priority": 100, ', '',1),
                        text.replace('"requires": []','"requires": ["01.01"]',1)]:
            path=self.incoming(revised);before=self.files()
            self.cli('compare',str(path),expected=2);self.assertEqual(before,self.files())

    def test_presence_completion_and_empty_catalogues(self):
        initialize(self.root);path=self.incoming();self.cli('compare',str(path))
        add_task(self.root,'01.01',title='Added')
        result=json.loads(self.cli('compare',str(path),expected=1).stdout)
        self.assertEqual(result['only_local'],['01.01'])
        path=self.incoming((self.root/'TASKS.md').read_text().replace('- [ ]','- [x]'))
        result=json.loads(self.cli('compare',str(path),expected=1).stdout)
        self.assertEqual(result['state_changes'][0]['incoming_complete'],True)

    def test_task_document_order_is_meaningful_for_advisory_ties(self):
        self.setup_tasks();local=Tracker(self.root);text=local.catalogue_text
        anchor='<a id="todo-01-01"></a>';second='<a id="todo-01-02"></a>'
        before,first=text.split(anchor,1);left,right=first.split(second,1)
        path=self.incoming(before+second+right+anchor+left)
        result=json.loads(self.cli('compare',str(path),expected=1).stdout)
        self.assertEqual(result['task_order_changes'][0]['incoming'],['01.02','01.01'])
        self.assertEqual(result['definition_changes'],[])

    def test_output_is_deterministic_and_self_comparison_uses_captured_text(self):
        self.setup_tasks();local=Tracker(self.root);path=self.incoming()
        first=self.cli('compare',str(path)).stdout;second=self.cli('compare',str(path)).stdout
        self.assertEqual(first,second)
        (self.root/'TASKS.md').write_text('An external change after capture')
        self.assertFalse(any(compare_catalogues(local,self.root/'TASKS.md').values()))

    def test_another_initialized_project_is_compared_using_its_snapshot(self):
        self.setup_tasks();root=self.root/'other';initialize(root);add_task(root,'01.01',title='Other')
        before=self.files()
        result=json.loads(self.cli('compare',str(root/'TASKS.md'),expected=1).stdout)
        self.assertEqual(result['only_local'],['01.02']);self.assertEqual(result['definition_changes'],['01.01'])
        self.assertEqual(before,self.files())
