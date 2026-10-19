"""Native CLI/Python/generated grouping parity, safe output and view recovery."""
import json
from unittest import mock

from disposition_storage_support import managed
from queuetie.api import Project
from queuetie.config import Config
from queuetie.errors import TaskError
from queuetie.operations import change_state, edit_task
from queuetie.shell_completion import suggest
from queuetie.storage import atomic_write
from queuetie.tracker import Tracker
from queuetie.validation import check_project
import test_label_reports as support
from test_product import ProductCase


class LabelReportCliTests(ProductCase):
    world = support.LabelReportTests.world

    def configure(self, filters=None):
        filters = filters or {}
        config = Config.load(self.root)
        settings = dict(config.views, labels='views/Labels [all].md', labels_filters=filters)
        changed = Config(self.root, config.names, defaults=config.defaults, views=settings,
                         providers=config.providers, delivery=config.delivery)
        atomic_write(config.config_file, changed.text())
        self.assertEqual(Config.load(self.root).views, settings)
        change_state(self.root, 'sync')
        return self.root/'views/Labels [all].md'

    def test_cli_all_any_discovery_filters_and_supported_python_are_equal(self):
        self.world(); before = managed(self.root); snapshot = Project(self.root).capture()
        cases = [(('--labels',), {}),
                 (('--labels', '--label-scope', 'archived', '--label', 'A', '--label-mode', 'all'),
                  dict(scope='archived', labels=['a'], label_mode='all')),
                 (('--labels', '--label-scope', 'live', '--disposition', 'unplanned', '--state', 'pending',
                   '--label', 'B', '--label', 'Cafe\u0301', '--label-mode', 'all', '--limit', '1', '--offset', '1'),
                  dict(scope='live', dispositions=['unplanned'], states=['pending'], labels=['b', 'café'],
                       label_mode='all', limit=1, offset=1))]
        for operands, filters in cases:
            native = json.loads(self.cli('status', *operands, '--json').stdout)['data']
            self.assertEqual(native, snapshot.label_status(**filters).data)
        for mode in ('any', 'all'):
            native = json.loads(self.cli('status', '--label', 'a', '--label', 'b', '--label-mode', mode, '--json').stdout)['data']
            self.assertEqual(native, snapshot.inventory(labels=['a', 'b'], label_mode=mode).data)
            for kind, ident in (('milestone', 'alpha'), ('release', 'v1'), ('delivery', None)):
                args = ['status', '--'+kind, *([ident] if ident else []), '--label', 'a', '--label', 'b', '--label-mode', mode, '--json']
                called = getattr(snapshot, kind+'_status')(*([ident] if ident else []), labels=['a', 'b'], label_mode=mode).data
                self.assertEqual(json.loads(self.cli(*args).stdout)['data'], called)
        self.assertEqual(before, managed(self.root))

    def test_generated_filtered_report_matches_cli_and_python_and_keeps_safe_links(self):
        self.world()
        edit_task(self.root, '01.01', changes={'title':'Hostile ``` | <script> & [link](x) \u202e\x1b[31m café'})
        filters = dict(scope='live', labels=['a', 'b'], label_mode='all', limit=1, offset=0, sort='id')
        path = self.configure(filters)
        text = path.read_text(encoding='utf-8')
        report = json.loads(text.split('```json\n',1)[1].split('\n```',1)[0])
        self.assertEqual(report, Project(self.root).capture().label_status(**filters).data)
        native = self.cli('status', '--labels', '--label-scope', 'live', '--label', 'a', '--label', 'b',
                          '--label-mode', 'all', '--limit', '1', '--sort', 'id', '--json')
        self.assertEqual(report, json.loads(native.stdout)['data'])
        self.assertIn('../TASKS.md#todo-01-01', text)
        self.assertIn('Match: all. Scope: live.', text)
        self.assertIn('outside-filter blocker paths', text)
        for unsafe in ('<script>', '\u202e', '\x1b'):
            self.assertNotIn(unsafe, text)
        self.assertEqual(text.count('\n```json\n'), 1)
        self.assertEqual(text.count('\n```\n'), 1)
        before = managed(self.root)
        human = self.cli('status', '--labels', '--label-mode', 'all', '--label', 'a', '--label', 'b').stdout
        self.assertIn('implementation', human); self.assertIn('outside filter: True', human)
        self.assertNotIn('\u202e', human); self.assertNotIn('\x1b', human)
        self.cli('check', '--generated', '--strict-evidence')
        self.assertEqual(before, managed(self.root))

    def test_archive_generated_view_contains_history_navigation_without_live_definition_link(self):
        self.world(); path = self.configure(dict(scope='archived'))
        text = path.read_text()
        report = json.loads(text.split('```json\n',1)[1].split('\n```',1)[0])
        self.assertEqual(report, Tracker(self.root).label_status(scope='archived'))
        self.assertIn('status 07.01 --history', text)
        self.assertNotIn('TASKS.md#todo-07-01', text)
        self.assertIn('archived units: 1', text)

    def test_native_mutation_updates_label_groups_and_interrupted_view_repairs_without_new_evidence(self):
        self.world(); path = self.configure(); before = Tracker(self.root)
        journal = before.file_bytes('done'); completions = before.state['completions']
        original = atomic_write
        def write(target, text):
            if target.resolve() == path.resolve(): raise OSError('label view interrupted')
            return original(target, text)
        with mock.patch('queuetie.operations.atomic_write', side_effect=write):
            with self.assertRaisesRegex(OSError, 'label view interrupted'):
                edit_task(self.root, '01.04', changes={'add_labels':['new-label']})
        self.assertEqual(Tracker(self.root).tasks['01.04'].labels, ['new-label'])
        with self.assertRaisesRegex(TaskError, 'stale generated views'):
            check_project(Tracker(self.root), generated=True)
        change_state(self.root, 'sync')
        self.assertIn('## new-label', path.read_text())
        tracker = Tracker(self.root)
        self.assertEqual(tracker.file_bytes('done'), journal)
        self.assertEqual(tracker.state['completions'], completions)
        check_project(tracker, generated=True, strict_evidence=True)

    def test_unowned_output_and_invalid_view_filters_fail_without_publication(self):
        self.world(); config = self.root/'queuetie.toml'; original = config.read_text()
        path = self.root/'Labels.md'; path.write_text('Unrelated authored content\n')
        atomic_write(config, original+'\n[views]\nlabels="Labels.md"\n')
        before = managed(self.root)
        with self.assertRaisesRegex(TaskError, 'unrelated file'):
            edit_task(self.root, '01.04', changes={'add_labels':['new']})
        self.assertEqual(before, managed(self.root))
        for value in ('labels_filters={scope="live"}', 'labels="../escape.md"',
                      'labels="Labels.md"\nlabels_filters="bad"',
                      'labels="Labels.md"\nlabels_filters={unknown=true}',
                      'labels="Labels.md"\nlabels_filters={labels="a"}',
                      'labels="Labels.md"\nlabels_filters={limit=0}'):
            atomic_write(config, original+'\n[views]\n'+value+'\n')
            before = self.files()
            with self.subTest(value=value), self.assertRaises(TaskError): Config.load(self.root)
            self.assertEqual(before, self.files())

    def test_invalid_cli_combinations_refuse_and_completion_exposes_valid_modes(self):
        self.world(); before = managed(self.root)
        for args in (('--labels', '01.01'), ('--labels', '--sequence'), ('--labels', '--release', 'v1'),
                     ('--labels', '--history'), ('--labels', '--all'), ('--labels', '--id'),
                     ('--label-scope', 'archived'), ('--labels', '--label-mode', 'either'),
                     ('--labels', '--limit', '0'), ('--labels', '--label', 'bad label')):
            self.cli('status', *args, expected=2)
        self.assertEqual(before, managed(self.root))
        root = ['--root', str(self.root)]
        self.assertEqual(suggest([*root, 'status', '--label-mode', '']), ['any', 'all'])
        self.assertEqual(suggest([*root, 'status', '--labels', '--label-scope', '']), ['all', 'live', 'archived'])
        flags = suggest([*root, 'status', '--labels', '--'])
        self.assertIn('--label-mode', flags); self.assertIn('--label-scope', flags)
        self.assertNotIn('--review', flags); self.assertNotIn('--release', flags)
        self.assertIn('--label-mode', suggest([*root, 'status', '--release', 'v1', '--']))
        self.assertNotIn('--label-mode', suggest([*root, 'status', '--sequence', '--']))
