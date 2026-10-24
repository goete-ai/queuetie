"""Compact previews by default, with detail on request (46.01)."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

from queuetie.api import ApiError, Project
from queuetie.acceptance import fingerprint, scope, shared
from queuetie.bulk import COMPACT_OMISSIONS
from queuetie.milestone_reorganization import closure, review_contexts
from queuetie import references

SOURCE = Path(__file__).resolve().parents[1]
ENV = dict(os.environ, PYTHONPATH=str(SOURCE / 'src'), PYTHONDONTWRITEBYTECODE='1')


def request(*operations, key='compact:test'):
    return dict(schema_version=1, request_id=key, operations=list(operations))


def edit(target, **changes):
    return dict(kind='edit', target=target, changes=changes)


def files(root):
    return {str(p.relative_to(root)): (p.read_bytes(), p.stat().st_mtime_ns) for p in root.rglob('*') if p.is_file()}


def original_scope_revisions(tracker, gates):
    """The pre-46.01 scope_revision formula, kept here as the reference."""
    common = shared(tracker)
    result = {}
    for gate in gates:
        reached = {gate, *closure(tracker, gate)}
        value = fingerprint(dict(
            edges={i: tracker.edges[i] for i in sorted(reached)},
            units={i: sorted(tracker.units[tracker.tasks[i].key]) for i in sorted(reached)},
            contracts={i: tracker.tasks[i].description for i in sorted(reached) if tracker.tasks[i].gate},
            milestones={name: dict(gate=m.gate, items=sorted(m.items), description=m.description)
                        for name, m in tracker.milestones.items() if m.gate in reached}))
        if reached.intersection(tracker.release_gates):
            value = fingerprint(dict(base=value, releases={g: scope(tracker, g, **common)['release']
                                                           for g in sorted(reached.intersection(tracker.release_gates))}))
        typed = {i: rows for i, rows in common['typed'].items() if i in reached}
        if typed:
            value = fingerprint(dict(base=value, references=typed))
        result[gate] = value
    return result


class CompactPreviewTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory(prefix='qt 46.01 ')
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name).resolve() / 'tasks'
        self.project = Project(self.root)
        command = self.project.command
        command('initialize')
        for ident in ('01.01', '01.02', '02.01', '03.01', '03.02', 'G42.1', 'G43.1', 'G44.1'):
            command('add_task', dict(ident=ident, title='Task ' + ident, description='About ' + ident))
        for name, ident, gate in (('red', '01.01', 'G42.1'), ('blue', '02.01', 'G43.1')):
            command('change_milestone', dict(operation='add', ident=name, title=name, items=[ident],
                                             gate=gate, convert_gate=True))
        command('change_release', dict(operation='add', ident='v1', title='Release', gate='G44.1', convert_gate=True,
                                       commitments=[dict(milestone='red')], requires=['milestone:red:acceptance']))
        # Typed references on two owners; only one is touched by the edits below.
        command('edit_task', dict(ident='03.01', changes=dict(requires=['milestone:red:acceptance'])))
        command('edit_task', dict(ident='03.02', changes=dict(requires=['milestone:blue:acceptance'])))

    def cli(self, *args, code=0):
        result = subprocess.run([sys.executable, '-m', 'queuetie', '--root', str(self.root), *args, '--json'],
                                capture_output=True, text=True, env=ENV, timeout=60)
        self.assertEqual(result.returncode, code, result.stdout + result.stderr)
        return json.loads(result.stdout if code == 0 else result.stderr)

    def test_bulk_preview_is_compact_complete_and_expandable(self):
        raw = request(edit('01.02', description='A longer explanation'), edit('03.01', priority=7))
        before = files(self.root)
        compact = self.project.preview(raw)
        full = self.project.preview(raw, detail=True)
        self.assertEqual(files(self.root), before)
        self.assertEqual((compact.data['detail'], compact.data['omitted']), ('compact', COMPACT_OMISSIONS))
        self.assertEqual((full.data['detail'], full.data['omitted']), ('full', []))
        self.assertNotIn('catalogue', compact.data)
        self.assertIn('**01.02', full.data['catalogue'])
        self.assertEqual(compact.revision, full.revision)
        self.assertEqual(compact.can_apply, full.can_apply)
        # Every change in the full report is in the compact one; only explanations are omitted.
        omitted = {'catalogue', 'references', 'references_scope', 'effects', 'detail', 'omitted'}
        self.assertEqual({k: v for k, v in compact.data.items() if k not in omitted},
                         {k: v for k, v in full.data.items() if k not in omitted})
        for key in ('reference_changes', 'catalogue_diff', 'fields', 'eligibility_changes', 'dependencies'):
            self.assertIn(key, compact.data)
        self.assertEqual(sorted(compact.data['references']), ['03.01'])           # the touched owner only
        self.assertEqual(sorted(full.data['references']), ['03.01', '03.02', 'G44.1'])
        self.assertEqual(compact.data['references']['03.01'], full.data['references']['03.01'])
        # Effects keep every decision and change; unchanged contexts are left out.
        compact_effects, full_effects = compact.data['effects'], full.data['effects']
        for key in set(full_effects) - {'target_contexts', 'gate_effects'}:
            self.assertEqual(compact_effects[key], full_effects[key], key)
        self.assertLess(set(compact_effects['target_contexts']), set(full_effects['target_contexts']))
        self.assertIn('01.02', compact_effects['target_contexts'])
        for name in ('target_contexts', 'gate_effects'):
            for ident, row in compact_effects[name].items():
                self.assertEqual(row, full_effects[name][ident])
        self.assertNotIn('effects', compact.to_dict())                              # only once, in data
        self.assertEqual(compact.to_dict()['data']['effects'], compact.effects)
        self.assertLess(len(json.dumps(compact.to_dict())), len(json.dumps(full.to_dict())) / 2)
        with self.assertRaises(ApiError):
            self.project.preview(raw, detail='yes')

    def test_dependency_changes_keep_their_contexts_in_compact_effects(self):
        compact = self.project.preview(request(edit('01.02', requires=['01.01'])))
        self.assertEqual(compact.data['dependencies']['added'],
                         [dict(task='01.02', prerequisite='01.01', kind='requires')])
        self.assertIn('01.02', compact.data['effects']['target_contexts'])

    def test_apply_and_recovery_build_no_explanation(self):
        raw = request(edit('01.02', description='Applied explanation'))
        preview = self.project.preview(raw)
        with mock.patch('queuetie.preview.describe', side_effect=AssertionError('explanation rebuilt')):
            result = self.project.apply(raw, expected_revision=preview.revision)
        self.assertTrue(result.changed)
        self.assertEqual(result.publication, 'complete')
        self.assertEqual(self.project.capture().status('01.02').data['description'], 'Applied explanation')
        retried = self.project.apply(raw, expected_revision=preview.revision)
        self.assertTrue(retried.already_applied)

    def test_native_previews_expand_references_only_on_request(self):
        compact = self.project.command('edit_task', dict(ident='01.02', changes=dict(priority=3)), dry_run=True)
        full = self.project.command('edit_task', dict(ident='01.02', changes=dict(priority=3)), dry_run=True, detail=True)
        self.assertEqual((compact.data['references'], compact.data['references_scope']), ({}, 'changed'))
        self.assertEqual(sorted(full.data['references']), ['03.01', '03.02', 'G44.1'])
        self.assertNotIn('references_scope', full.data)
        self.assertEqual(compact.revision, full.revision)
        owner = self.project.command('edit_task', dict(ident='03.02', changes=dict(requires=[])), dry_run=True)
        self.assertEqual(sorted(owner.data['references']), [])                   # 03.02 no longer has references
        self.assertEqual(sorted(owner.data['reference_changes']), ['03.02'])
        cli = self.cli('edit', '01.02', '--priority', '3', '--dry-run')['data']
        self.assertEqual(cli['references'], {})
        detailed = self.cli('edit', '01.02', '--priority', '3', '--dry-run', '--detail')['data']
        self.assertEqual(sorted(detailed['references']), ['03.01', '03.02', 'G44.1'])
        self.assertEqual(self.cli('edit', '01.02', '--priority', '3', '--detail', code=2)['error']['code'],
                         'invalid_arguments')
        with self.assertRaises(ApiError):
            self.project.command('edit_task', dict(ident='01.02', changes=dict(priority=3)), detail=True)

    def test_detail_is_computed_only_when_requested(self):
        real = references.inspect
        calls = []

        def counted(tracker, reference):
            calls.append(reference)
            return real(tracker, reference)
        rows = sum(len(v) for v in references.bindings(self.project.capture()._tracker).values())
        with mock.patch('queuetie.references.inspect', side_effect=counted):
            self.project.preview(request(edit('01.02', description='Unrelated')))
            compact_bulk = len(calls)
            self.project.command('edit_task', dict(ident='01.02', changes=dict(priority=3)), dry_run=True)
            compact_native = len(calls) - compact_bulk
            calls.clear()
            self.project.preview(request(edit('01.02', description='Unrelated')), detail=True)
            full_bulk = len(calls)
            self.project.command('edit_task', dict(ident='01.02', changes=dict(priority=3)), dry_run=True, detail=True)
            full_native = len(calls) - full_bulk
        self.assertEqual((compact_bulk, compact_native), (0, 0))        # no unchanged owner is expanded
        self.assertEqual((full_bulk, full_native), (rows, rows))        # every owner's rows, once each

    def test_scope_revisions_and_bindings_are_unchanged(self):
        tracker = self.project.capture()._tracker
        gates = sorted(i for i, task in tracker.tasks.items() if task.gate)
        assembled = {g: c['scope_revision'] for g, c in review_contexts(tracker, {g: {} for g in gates}).items()}
        self.assertEqual(assembled, original_scope_revisions(tracker, gates))
        rows = references.bindings(tracker)
        for owner in rows:
            for row in rows[owner]:
                expected = {i: {t: sorted(k) for t, k in sorted(tracker.edges[i].items())}
                            for i in references.closure(tracker, row['targets'])}
                self.assertEqual(row['prerequisites'], expected)
        first, second = rows['03.01'][0], rows['G44.1'][0]
        self.assertIsNot(first['prerequisites'], second['prerequisites'])        # detached per row


if __name__ == '__main__':
    unittest.main()
