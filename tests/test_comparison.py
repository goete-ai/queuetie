"""All authoritative scheduling changes are observable without importing a merge."""
import json
import re
from queuetie.api import Project
from queuetie.comparison import compare_catalogues
from queuetie.operations import add_task, change_state, edit_task, initialize
from queuetie.sequence_ops import change_sequence
from queuetie.tracker import Tracker
from test_product import ProductCase
from test_release_order import world as release_world


def swap_blocks(text, first, second):
    """Swap two `## ` declaration blocks, as a hand reorder of TASKS.md would."""
    blocks = re.split(r'(?m)^(?=## )', text)
    i, j = (next(n for n, block in enumerate(blocks) if block.startswith(prefix)) for prefix in (first, second))
    blocks[i], blocks[j] = blocks[j], blocks[i]
    return ''.join(blocks)


def changed_keys(result):
    return [key for key, value in result.items() if value]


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
            self.assertEqual(result['sequence_order_changes'],[])  # presence is a definition change, not an order change
            self.assertEqual(before,self.files())

    def test_sequence_declaration_order_is_meaningful_for_strict_next(self):
        # 47.01 reproduction: swapping only two sequence blocks changes `next`.
        initialize(self.root)
        add_task(self.root,'01.01',title='Second release work');add_task(self.root,'02.01',title='First release work')
        change_sequence(self.root,'add','release-v2',title='Release v2',items=['01.01'])
        change_sequence(self.root,'add','release-v1',title='Release v1',items=['02.01'])
        self.assertEqual(json.loads(self.cli('next','--json').stdout)['data']['task'],'01.01')
        swapped=swap_blocks(Tracker(self.root).catalogue_text,'## Sequence release-v2 ','## Sequence release-v1 ')
        path=self.incoming(swapped);before=self.files()
        result=json.loads(self.cli('compare',str(path),expected=1).stdout)
        self.assertEqual(result['sequence_order_changes'],
                         [{'local':['release-v2','release-v1'],'incoming':['release-v1','release-v2']}])
        self.assertEqual(changed_keys(result),['sequence_order_changes'])
        self.assertEqual(before,self.files())
        envelope=json.loads(self.cli('--json','compare',str(path),expected=1).stdout)
        self.assertEqual((envelope['ok'],envelope['data']),(True,result))
        captured=Project(self.root).capture()
        (self.root/'TASKS.md').write_text(swapped);change_state(self.root,'sync')
        self.assertEqual(json.loads(self.cli('next','--json').stdout)['data']['task'],'02.01')
        self.assertEqual(captured.compare(Project(self.root).capture()).data,result)  # Python API parity
        self.cli('compare',str(self.incoming()))  # an identical catalogue stays equivalent

    def test_container_start_barriers_are_reported_but_reference_order_is_cosmetic(self):
        # A start barrier gates every member, so it changes selection like a requires edge.
        release_world(self.root);change_sequence(self.root,'add','build',title='Build',items=['03.01'])
        plain=Tracker(self.root).catalogue_text
        self.assertEqual(json.loads(self.cli('next','--json').stdout)['data']['task'],'03.01')
        self.cli('edit','build','--sequence','--start-after','04.01')
        self.cli('edit','second','--milestone','--start-after','04.01')
        self.cli('edit','r2','--release','--start-after','04.01','01.01')
        refusal=json.loads(self.cli('next','--json',expected=2).stderr)['error']['details']
        self.assertEqual((refusal['task'],refusal['selection_status']),('03.01','blocked'))  # was selectable
        result=json.loads(self.cli('compare',str(self.incoming(plain)),expected=1).stdout)
        self.assertLessEqual({'sequence_changes','milestone_changes','release_changes'},set(changed_keys(result)))
        sequence,=result['sequence_changes'];milestone,=result['milestone_changes'];release,=result['release_changes']
        self.assertEqual((sequence['sequence'],sequence['local']['start']),('build',{'after':['04.01']}))
        self.assertEqual((milestone['milestone'],milestone['local']['start']),('second',{'after':['04.01']}))
        self.assertEqual((release['release'],release['local']['start']),('r2',{'after':['01.01','04.01']}))
        self.assertTrue(all('start' not in row['incoming'] for row in (sequence,milestone,release)))
        text=Tracker(self.root).catalogue_text
        reordered=text.replace('"after": ["04.01", "01.01"]','"after": ["01.01", "04.01"]')
        self.assertNotEqual(reordered,text)
        self.cli('compare',str(self.incoming(reordered)))  # barrier reference order is cosmetic

    def test_release_declaration_order_is_meaningful_for_release_ranking(self):
        release_world(self.root)
        config=self.root/'queuetie.toml';config.write_text(config.read_text()+'\n[planning]\norder = "release"\n')
        forecast=lambda: [row['unit'] for row in Tracker(self.root).plan(20)['forecast']]
        ranked=forecast()
        swapped=swap_blocks(Tracker(self.root).catalogue_text,'## Release r1 ','## Release r2 ')
        result=json.loads(self.cli('compare',str(self.incoming(swapped)),expected=1).stdout)
        self.assertEqual(result['release_order_changes'],[{'local':['r1','r2'],'incoming':['r2','r1']}])
        self.assertEqual(changed_keys(result),['release_order_changes'])
        (self.root/'TASKS.md').write_text(swapped);change_state(self.root,'sync')
        self.assertNotEqual(forecast(),ranked)
        self.assertEqual(json.loads(self.cli('compare',str(self.incoming()),expected=0).stdout)['release_order_changes'],[])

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
