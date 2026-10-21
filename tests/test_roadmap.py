"""40.02: release, milestone, member and gate roadmap reports and generated views.

The roadmap assembles the existing reports, so its counts, acceptance and
coverage must match them. Display order implies no dependency, output stays
bounded on large catalogues, reads write nothing and load no provider.
"""
import json
from pathlib import Path
import subprocess
import sys
import time

from disposition_storage_support import forbid_providers, managed
from queuetie.api import ApiError, Project
from queuetie.errors import TaskError
from queuetie.impact import effective_dependencies
from queuetie.lifecycle import reopen_task
from queuetie.milestone_ops import change_milestone
from queuetie.operations import add_task, change_state, done_task, initialize
from queuetie.release_ops import change_release
from queuetie.sequence_ops import change_sequence
from queuetie.tracker import Tracker
from queuetie.validation import check_project
from queuetie.views import validate_settings
from test_product import ProductCase

SOURCE = Path(__file__).resolve().parents[1] / 'src'
HOSTILE = 'Hostile ``` | <script>x</script> & [link](javascript:x) ‮\x1b[31m café'


def cli(root, *words):
    result = subprocess.run([sys.executable, '-B', '-m', 'queuetie', '--root', str(root), *words],
                            env={'PYTHONPATH': str(SOURCE), 'PATH': '/usr/bin:/bin'}, text=True,
                            capture_output=True, timeout=300)
    return result.returncode, result.stdout, result.stderr


def world(root, *, views=False):
    """Release v1 commits to parser and adapter; extra is in no release."""
    initialize(root)
    if views:
        with (root / 'queuetie.toml').open('a', encoding='utf-8') as stream:
            stream.write('\n[views]\nroadmap = "views/Roadmap.md"\n')
    for ident in ('01.01', '01.02', '02.01', '03.01', 'G42.1', 'G43.1', 'G44.1', 'G50.1'):
        add_task(root, ident, title='Work ' + ident, labels=['core'] if ident.startswith('01') else [])
    add_task(root, '06.01', title=HOSTILE)
    add_task(root, '04.01', title='Unowned planned work')
    add_task(root, '05.01', title='Idea', disposition='unplanned', reason='Review later')
    add_task(root, '05.02', title='Declined', disposition='rejected', reason='Out of scope')
    change_milestone(root, 'add', 'parser', title='Parser', items=['01.01', '01.02'], gate='G42.1', convert_gate=True)
    change_milestone(root, 'add', 'adapter', title='Adapter', items=['02.01', '06.01'], gate='G43.1', convert_gate=True)
    change_milestone(root, 'add', 'extra', title='Extra', items=['03.01'], gate='G44.1', convert_gate=True)
    change_release(root, 'add', 'v1', title='Version one', gate='G50.1', convert_gate=True,
                   commitments=[{'milestone': 'parser'}, {'milestone': 'adapter'}], requires=['G42.1', 'G43.1'])
    change_sequence(root, 'add', 'flow', title='Flow', items=['01.02', '02.01'])
    return Tracker(root)


def entries(report):
    found = {m['milestone']: m for r in report['releases'] for m in r['milestones']}
    found.update({m['milestone']: m for m in report['unreleased_milestones']})
    return found


class RoadmapReportTests(ProductCase):
    def test_structure_and_counts_match_the_existing_reports(self):
        tracker = world(self.root)
        done_task(self.root, '01.01', message='Parser part one verified.')
        tracker = Tracker(self.root)
        report = tracker.roadmap_status()
        self.assertEqual([r['release'] for r in report['releases']], ['v1'])
        release = report['releases'][0]
        self.assertEqual([m['milestone'] for m in release['milestones']], ['parser', 'adapter'])  # catalogue order
        self.assertEqual([m['milestone'] for m in report['unreleased_milestones']], ['extra'])
        source = tracker.release_status('v1')
        self.assertEqual(release['implementation'], source['counts']['implementation'])
        self.assertEqual(release['acceptance']['state'], source['acceptance']['state'])
        self.assertEqual(release['coverage']['valid'], source['coverage']['valid'])
        for name, entry in entries(report).items():
            with self.subTest(milestone=name):
                milestone = tracker.milestone_status(name)
                self.assertEqual(entry['implementation'], milestone['counts']['implementation'])
                self.assertEqual(entry['acceptance']['state'], milestone['acceptance']['state'])
                self.assertEqual(entry['gate']['prerequisite_ready'], milestone['gate']['prerequisite_ready'])
                self.assertEqual([m['task'] for m in entry['members']], [r['task'] for r in milestone['members']])
        self.assertEqual(report['unowned']['count'], len(tracker.delivery_status()['ownership']['unowned']))
        self.assertEqual([r['task'] for r in report['unowned']['items']], ['04.01'])
        self.assertEqual(([r['task'] for r in report['unplanned']['items']], [r['task'] for r in report['rejected']['items']]),
                         (['05.01'], ['05.02']))
        delivery_ids = {m['task'] for e in entries(report).values() for m in e['members']} | {'04.01'}
        self.assertFalse({'05.01', '05.02'} & delivery_ids)

    def test_display_order_implies_no_dependency_and_real_order_has_provenance(self):
        tracker = world(self.root)
        report = tracker.roadmap_status()
        constraints = {m['task']: m['constraints'] for e in entries(report).values() for m in e['members']}
        self.assertEqual(constraints['02.01'], [dict(task='01.02', title='Work 01.02', kinds=['sequence flow'], via=[])])
        self.assertTrue(all(not constraints[t] for t in ('01.01', '01.02', '03.01', '06.01')))
        for gate, other in (('G42.1', 'G43.1'), ('G43.1', 'G42.1'), ('G42.1', 'G44.1')):
            self.assertNotIn(other, {e['prerequisite'] for e in effective_dependencies(tracker, gate)})
        # Reversing milestone member order changes nothing but the display.
        change_milestone(self.root, 'edit', 'parser', items=['01.02', '01.01'])
        after = entries(Tracker(self.root).roadmap_status())
        self.assertEqual({m['task']: m['constraints'] for e in after.values() for m in e['members']}, constraints)

    def test_overlap_and_changed_accepted_scope(self):
        world(self.root)
        done_task(self.root, '03.01', message='Extra verified.')
        change_milestone(self.root, 'edit', 'parser', items=['01.01', '01.02', '03.01'])  # completed work may overlap
        done_task(self.root, 'G44.1', message='Extra accepted.')
        report = Tracker(self.root).roadmap_status()
        shared = {e['milestone']: m for e in entries(report).values() for m in e['members'] if m['task'] == '03.01'}
        self.assertEqual({k: v['also_in'] for k, v in shared.items()}, {'parser': ['extra'], 'extra': ['parser']})
        # 01.01, 01.02, 02.01, 03.01 and 06.01, each once although 03.01 is also in extra.
        self.assertEqual(report['releases'][0]['implementation']['total'], 5)
        self.assertEqual(entries(report)['extra']['acceptance']['state'], 'accepted')
        add_task(self.root, '03.02', title='Late extra work')
        reopen_task(self.root, 'G44.1', reason='Extra scope grows')
        change_milestone(self.root, 'edit', 'extra', items=['03.01', '03.02'])
        extra = entries(Tracker(self.root).roadmap_status())['extra']
        self.assertEqual(extra['acceptance']['state'], 'pending')
        self.assertEqual((extra['last_accepted']['members'], extra['last_accepted']['added'], extra['last_accepted']['removed']),
                         (['03.01'], ['03.02'], []))

    def test_filters_paging_and_bounds(self):
        tracker = world(self.root)
        only = tracker.roadmap_status(milestones=['adapter'])
        self.assertEqual([m['milestone'] for r in only['releases'] for m in r['milestones']], ['adapter'])
        self.assertEqual(only['unreleased_milestones'], [])
        self.assertEqual(only['unowned']['count'], 1)  # other sections keep their counts
        labelled = entries(tracker.roadmap_status(labels=['core']))
        self.assertEqual([m['task'] for m in labelled['parser']['members']], ['01.01', '01.02'])
        self.assertEqual((labelled['adapter']['members'], labelled['adapter']['members_total']), ([], 2))
        self.assertEqual(labelled['adapter']['implementation'], entries(tracker.roadmap_status())['adapter']['implementation'])
        bounded = entries(tracker.roadmap_status(member_limit=1))['parser']
        self.assertEqual((len(bounded['members']), bounded['members_matched'], bounded['members_truncated']), (1, 2, True))
        by_title = entries(tracker.roadmap_status(sort='title'))['adapter']
        self.assertEqual([m['task'] for m in by_title['members']], ['06.01', '02.01'])  # 'Hostile' < 'Work'
        paged = tracker.roadmap_status(limit=1, offset=1)
        self.assertEqual((paged['releases'], paged['release_pagination']['matched']), ([], 1))
        self.assertEqual(tracker.roadmap_status(releases=['v1'])['releases'][0]['release'], 'v1')
        for call in (lambda: tracker.roadmap_status(releases=['nope']), lambda: tracker.roadmap_status(milestones=['nope']),
                     lambda: tracker.roadmap_status(member_limit=0), lambda: tracker.roadmap_status(states=['removed']),
                     lambda: tracker.roadmap_status(sort='priority'), lambda: tracker.roadmap_status(limit=0)):
            with self.assertRaises(TaskError):
                call()
        snapshot = Project(self.root).capture()
        self.assertEqual(snapshot.roadmap_status(member_limit=1).data['view'], 'roadmap')
        with self.assertRaises(ApiError):
            snapshot.roadmap_status(releases=['nope'])

    def test_reads_are_read_only_and_provider_free(self):
        world(self.root, views=True)
        before = managed(self.root)
        with forbid_providers():
            Tracker(self.root).roadmap_status()
            Project(self.root).capture().roadmap_status()
        self.assertEqual(managed(self.root), before)


class RoadmapViewAndCliTests(ProductCase):
    def test_generated_view_links_escapes_and_stays_current(self):
        world(self.root, views=True)
        change_state(self.root, 'sync')
        tracker = Tracker(self.root)
        self.assertEqual(check_project(tracker, generated=True, strict_evidence=True)['warnings'], [])
        text = (self.root / 'views/Roadmap.md').read_text(encoding='utf-8')
        self.assertTrue(text.startswith('<!-- Generated by queuetie; do not edit. -->'))
        self.assertIn('Display order is presentation only and implies no dependency.', text)
        self.assertIn('## Release v1 — <code>Version one</code>', text)
        self.assertIn('[01.01](../TASKS.md#todo-01-01)', text)
        self.assertIn('Waits for [01.02](../TASKS.md#todo-01-02) (sequence flow).', text)
        self.assertIn('## Planned work owned by no milestone', text)
        for raw in ('<script>', '‮', '\x1b', '[link](javascript'):
            self.assertNotIn(raw, text)
        self.assertNotIn('```json', text)  # no embedded raw report
        # Later native changes keep the view current.
        done_task(self.root, '01.01', message='Verified.')
        self.assertIn('Implementation 1/2 done', (self.root / 'views/Roadmap.md').read_text(encoding='utf-8'))
        check_project(Tracker(self.root), generated=True)

    def test_view_configuration_is_validated(self):
        valid = dict(roadmap='views/Roadmap.md', roadmap_filters=dict(
            releases=['v1'], milestones=['parser'], labels=['core'], label_mode='all', states=['pending'],
            sort='id', member_limit=10))
        self.assertEqual(validate_settings(valid), valid)
        # 42.01: split pages are valid; other split modes are not.
        split = dict(roadmap='views/Roadmap.md', roadmap_filters=dict(split='release'))
        self.assertEqual(validate_settings(split), split)
        for bad in (dict(split='milestone'), dict(member_limit=0), dict(states=['removed']), dict(sort='priority'),
                    dict(releases='v1'), dict(label_mode='some')):
            with self.subTest(bad=bad), self.assertRaises(TaskError):
                validate_settings(dict(roadmap='views/Roadmap.md', roadmap_filters=bad))

    def test_cli_json_human_and_argument_validation(self):
        world(self.root)
        code, out, err = cli(self.root, 'status', '--roadmap', '--json', '--only-milestone', 'parser', '--member-limit', '1')
        self.assertEqual(code, 0, err)
        data = json.loads(out)['data']
        self.assertEqual((data['view'], data['filters']['milestones'], data['filters']['member_limit']),
                         ('roadmap', ['parser'], 1))
        code, out, err = cli(self.root, 'status', '--roadmap')
        self.assertEqual(code, 0, err)
        self.assertIn('### Milestone adapter — Adapter', out)
        self.assertNotIn('<code>', out)
        self.assertNotIn('\x1b', out)
        for words in (('--only-release', 'v1'), ('--roadmap', '--search', 'x'), ('--roadmap', '--blocker-paths'),
                      ('--roadmap', '--state', 'removed'), ('--roadmap', '--labels'), ('--roadmap', '01.01')):
            with self.subTest(words=words):
                code, _, err = cli(self.root, 'status', *words)
                self.assertEqual(code, 2, err)
        code, _, err = cli(self.root, 'status', '--roadmap', '--only-release', 'nope')
        self.assertEqual(code, 2, err)
