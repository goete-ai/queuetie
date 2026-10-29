"""24.06: one native mixed fixture across source, wrapper and installed APIs.

The driver and fixture are copied outside the importing source tree. Existing
granular corruption/publication/barrier tests remain the regression witnesses
for those contracts; this scenario qualifies interactions between foundations.
"""
from __future__ import annotations

import json
import os
from pathlib import Path
import subprocess


PROVIDER_GUARD = r'''
import builtins
import importlib
import importlib.metadata
import sys

def forbidden(name):
    return name.startswith(('queuetie.provider', 'queuetie.plugins'))

class NoProviderFinder:
    def find_spec(self, fullname, path=None, target=None):
        if forbidden(fullname):
            raise AssertionError('provider import forbidden: ' + fullname)

sys.meta_path.insert(0, NoProviderFinder())
original_import = builtins.__import__
def guarded_import(name, globals=None, locals=None, fromlist=(), level=0):
    if forbidden(name) or level and name.startswith(('provider', 'plugins')):
        raise AssertionError('provider import forbidden: ' + name)
    return original_import(name, globals, locals, fromlist, level)
builtins.__import__ = guarded_import

def no_discovery(*args, **kwargs):
    raise AssertionError('provider entry-point discovery forbidden')
importlib.metadata.entry_points = no_discovery

# Positive controls run in the driver and in every individual CLI subprocess.
for control in (lambda: __import__('queuetie.provider_worker'),
                lambda: importlib.import_module('queuetie.provider_worker'),
                lambda: importlib.metadata.entry_points(group='queuetie.providers')):
    try:
        control()
    except AssertionError:
        pass
    else:
        raise AssertionError('provider guard did not intercept its positive control')
'''


DRIVER = r'''
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import stat
import subprocess
import sys
from unittest import mock

base = Path(__file__).parent
exec(compile((base / 'provider_guard.py').read_text(), 'provider_guard.py', 'exec'))

from queuetie import cli, disposition_operations, disposition_state, inventory, planning, storage, tracker as tracker_module
from queuetie.disposition_operations import DispositionRevision, transition_tasks
from queuetie.errors import TaskError
from queuetie.notes import note_task
from queuetie.operations import add_task, change_state, done_task, edit_task, initialize
from queuetie.sequence_ops import change_sequence
from queuetie.snapshots import capture_project
from queuetie.storage import decode_json
from queuetie.tracker import Tracker
from queuetie.validation import check_project

fixture_bytes = (base / 'mixed.json').read_bytes()
fixture = json.loads(fixture_bytes)
assert fixture['id'] == 'planning-foundations-mixed-v1'
api_origins = {module.__name__: module.__file__ for module in
               (cli, disposition_operations, disposition_state, inventory, planning, storage, tracker_module)}
(base / 'expected-api.json').write_text(json.dumps(dict(api_origins=api_origins, interpreter=sys.executable)))

root = base / 'mixed foundation project'
root.mkdir()
initialize(root, paths=dict(tasks='planning/All Tasks.md', todo='views/Next.md',
                           done='history/Done.md', state='state/Decisions.json',
                           policy='state/Policy.json'))
for row in fixture['tasks']:
    arguments = deepcopy(row)
    add_task(root, arguments.pop('id'), **arguments)
sequence = fixture['sequence']
change_sequence(root, 'add', sequence['name'], title=sequence['title'], items=sequence['items'])
note_task(root, 'delivered', message='An earlier observation is not an implementation result.')
done_task(root, 'delivered', message='Original successful feature cycle, retained as its own evidence.')
done_task(root, 'G01.1', message='Original acceptance of the then-planned feature delivery.')
for decision in fixture['seed_decisions']:
    transition_tasks(root, **decision)
initial = Tracker(root)
initial.config.tasks.write_bytes(initial.config.tasks.read_bytes().replace(b'\n', b'\r\n'))
initial.config.tasks.chmod(0o640)
initial.config.done.chmod(0o600)
change_state(root, 'sync')

commands = []
phases = []
refusals = []
def run(*args, expected=0, json_output=True):
    argv = [sys.executable, '-B', str(base / 'foundation_cli.py'), '--root', str(root), *args]
    if json_output:
        argv.append('--json')
    result = subprocess.run(argv, text=True, encoding='utf-8', capture_output=True, timeout=30)
    commands.append(dict(args=list(args), exit_code=result.returncode, expected=expected))
    assert result.returncode == expected, (args, result.stdout, result.stderr)
    if not json_output:
        assert result.stderr == '', (args, result.stderr)
        return result.stdout
    envelope = json.loads(result.stderr if expected == 2 else result.stdout)
    assert envelope['schema_version'] == 1 and envelope['command'] == args[0]
    assert envelope['ok'] == (expected != 2) and envelope['exit_code'] == expected
    assert (result.stdout if expected == 2 else result.stderr) == ''
    return envelope['error' if expected == 2 else 'data']

def files():
    return {str(path.relative_to(initial.config.root)): (path.read_bytes(), path.stat().st_mtime_ns,
                                        stat.S_IMODE(path.stat().st_mode))
            for path in initial.config.managed_paths() if path.exists()}

def refused(label, call, *, code=None, reason=None):
    before = files()
    try:
        call()
    except TaskError as error:
        if code is not None:
            assert error.code == code, (label, error.code, str(error))
        if reason is not None:
            assert error.details['reason'] == reason, (label, error.details)
        refusals.append(dict(id=label, code=error.code, reason=error.details.get('reason')))
    else:
        raise AssertionError('invalid foundation operation accepted: ' + label)
    assert files() == before, label

def canonical_actions(actions):
    return {key: list(actions.get(key, [])) for key in disposition_operations.ACTION_NAMES}

def preview(request, *, can_apply=True):
    before = files()
    _, value = transition_tasks(root, **request, dry_run=True)
    assert value['can_apply'] is can_apply, value
    assert value.get('operation_id') is None and value.get('recorded_at') is None
    assert files() == before
    return value

def ids(report):
    return [row['task'] for row in report['items']]

def forecast_ids(report):
    return [ident for row in report['forecast'] for ident in row['tasks']]

# Phase 1: capture actual mixed storage, successful cycles and independent axes.
captured = Tracker(root)
snapshot = capture_project(root)
snapshot_files = deepcopy(snapshot.files)
old_inventory = captured.inventory(sort='id')
old_history = captured.status('delivered', history=True)
old_gate = captured.sequence_status('accepted')
old_journal = captured.file_bytes('done')
old_completions = deepcopy(captured.state['completions'])
before = files()
assert captured.state['schema'] >= 8 and captured.state['pending_planning'] is None  # 11 with scope history (38.02)
assert old_inventory['disposition_counts'] == fixture['initial_disposition_counts']
assert len(captured.tasks) == 10 and old_gate['closure']['closed']
assert captured.tasks['01.01'].done and captured.tasks['G01.1'].done
review = captured.status('review')
assert review['parent'] == '03.01' and review['disposition'] == 'unplanned'
assert review['model_override'] == fixture['tasks'][-2]['model_override']
assert review['delivery_membership'] == dict(group_gates=[], sequence=None)
assert captured.tasks['03.01'].disposition == 'planned'
assert all(captured.tasks[ident].disposition == 'planned' for ident in forecast_ids(captured.plan(100)))
assert run('status')['disposition_counts'] == fixture['initial_disposition_counts']
assert run('status', '--sequence', 'accepted')['closure']['closed']
assert files() == before
phases.append('mixed-native-capture')

# Phase 2: removal of old graph edges cannot erase successful gate obligations.
withdraw = deepcopy(fixture['closed_withdrawal'])
missing = deepcopy(withdraw)
missing['actions']['reopen'] = ['01.01']
proposal = preview(missing, can_apply=False)
assert proposal['required_actions'] == canonical_actions(withdraw['actions'])
assert proposal['missing_actions']['reopen'] == ['G01.1']
refused('closed-gate-missing-reopen', lambda: transition_tasks(root, **missing))
proposal = preview(withdraw)
assert proposal['required_actions'] == canonical_actions(withdraw['actions'])
withdrawn, withdrawal = transition_tasks(root, **withdraw, request_id='foundation.closed.withdraw')
assert not withdrawn.tasks['01.01'].done and not withdrawn.tasks['G01.1'].done
assert withdrawn.tasks['01.01'].disposition == 'unplanned'
assert withdrawn.tasks['G01.1'].disposition == 'planned'
assert withdrawn.sequences['accepted'].items == ('G01.1',)
assert not withdrawn.sequence_status('accepted')['closure']['closed']
assert withdrawn.file_bytes('done') == old_journal and withdrawn.state['completions'] == old_completions
assert withdrawal['completion_evidence'] is False and withdrawal['event']['completion_evidence'] is False
assert withdrawal['event']['actions']['requested']['reopen'] == ['01.01', 'G01.1']
assert withdrawn.status('delivered', history=True)['planning_decision']['operation_id'] == withdrawal['operation_id']
before = files()
_, replay = transition_tasks(root, **withdraw, request_id='foundation.closed.withdraw')
assert replay['already_applied'] and replay['event'] == withdrawal['event'] and files() == before

# Explicitly accepting the smaller scope writes new gate evidence only. That
# evidence cannot certify a retained feature when it is later planned again.
done_task(root, 'G01.1', message='Explicit acceptance of the reduced scope; the withdrawn feature remains unimplemented in its new cycle.')
reduced = Tracker(root)
assert reduced.sequence_status('accepted')['closure']['closed']
assert not reduced.tasks['01.01'].done and reduced.tasks['01.01'].disposition == 'unplanned'
assert reduced.state['completions']['01.01'] == old_completions['01.01']
assert reduced.state['completions']['G01.1'][:1] == old_completions['G01.1']
assert len(reduced.state['completions']['G01.1']) == 2
reduced_journal = reduced.file_bytes('done')
assert old_journal in reduced_journal
reduced_completions = deepcopy(reduced.state['completions'])
reentry = deepcopy(fixture['fresh_commitment'])
incomplete = deepcopy(reentry)
incomplete['actions'].pop('reopen')
assert preview(incomplete, can_apply=False)['missing_actions']['reopen'] == ['G01.1']
refused('reentry-cannot-reuse-reduced-scope-acceptance', lambda: transition_tasks(root, **incomplete))
preview(reentry)
reentered, commitment = transition_tasks(root, **reentry)
assert not reentered.tasks['01.01'].done and not reentered.tasks['G01.1'].done
assert reentered.sequences['accepted'].items == ('01.01', 'G01.1')
assert reentered.file_bytes('done') == reduced_journal and reentered.state['completions'] == reduced_completions
assert reentered.state['current'] is None and '01.01' not in reentered.state['deferrals']
assert not reentered.sequence_status('accepted')['closure']['closed']
phases.append('closed-scope-withdrawal')

# Phase 3: neither withdrawal nor scope acknowledgement satisfies an explicit
# incoming gate prerequisite. Existing editing must deliberately reconcile it.
change_state(root, 'select', ident='prerequisite', reason='Review this ready prerequisite before changing its scope.')
change_state(root, 'defer', ident='02.04', reason='A retained explicit hold before scope review.', indefinite=True)
diamond_before = Tracker(root)
raw_links = {ident: {key: deepcopy(diamond_before.tasks[ident].metadata[key]) for key in ('requires', 'after')}
             for ident in fixture['diamond_withdrawal']['targets']}
selections = deepcopy(diamond_before.state['selections'])
deferrals = deepcopy(diamond_before.state['deferral_events'])
original_hold = deepcopy(diamond_before.state['deferrals']['02.04'])
diamond = deepcopy(fixture['diamond_withdrawal'])
refused('diamond-prerequisite-without-dependents', lambda: transition_tasks(
    root, ['prerequisite'], 'unplanned', reason=diamond['reason'], actions={'clear_selection': ['02.01']}),
    code='unmet_prerequisites')
refused('diamond-explicit-gate-prerequisite', lambda: transition_tasks(root, **diamond), code='unmet_prerequisites')
assert Tracker(root).tasks['G04.1'].metadata['requires'] == ['02.01']
edit_task(root, 'G04.1', changes={'requires': []})
assert preview(diamond)['required_actions'] == canonical_actions(diamond['actions'])
withdrawn_diamond, decision = transition_tasks(root, **diamond)
for ident, links in raw_links.items():
    assert withdrawn_diamond.tasks[ident].disposition == 'unplanned'
    assert {key: withdrawn_diamond.tasks[ident].metadata[key] for key in links} == links
    assert withdrawn_diamond.edges[ident] == {}
assert withdrawn_diamond.state['current'] is None and '02.04' not in withdrawn_diamond.state['deferrals']
assert withdrawn_diamond.state['selections'] == selections
assert withdrawn_diamond.state['deferral_events'][:-1] == deferrals
cancelled_hold = withdrawn_diamond.state['deferral_events'][-1]
assert cancelled_hold['task'] == '02.04' and cancelled_hold['operation'] == 'undefer'
assert cancelled_hold['record'] == original_hold
assert not withdrawn_diamond.tasks['G04.1'].done and withdrawn_diamond.tasks['G04.1'].disposition == 'planned'
assert withdrawn_diamond.file_bytes('done') == reduced_journal
assert withdrawn_diamond.state['completions'] == reduced_completions
assert decision['event']['actions']['requested']['cancel_deferrals'] == ['02.04']
refused('off-plan-join-cannot-reactivate-without-prerequisites', lambda: transition_tasks(
    root, ['02.04'], 'planned', reason='An incomplete new commitment.', placement={'02.04': 'group-only'}),
    code='unmet_prerequisites')
phases.append('explicit-dependency-reconciliation')

# Phase 4: the reviewed target can go stale while independent progress remains
# legal. Preview values and old tracker/project captures stay detached.
review_request = dict(targets=['review'], disposition='rejected', reason='A reviewed decision about the retained child.')
before_preview = Tracker(root)
revision = DispositionRevision.capture(before_preview, **review_request)
valid_preview = preview(review_request)
saved_preview = deepcopy(valid_preview)
valid_preview['changes']['03.01.01']['after'] = 'planned'
assert preview(review_request) == saved_preview
edit_task(root, 'review', changes={'description': 'A newer addressed definition needs its own review.'})
after_edit = files()
refused('stale-addressed-review', lambda: transition_tasks(root, **review_request, expected_revision=revision),
        code='conflict', reason='stale_revision')
assert files() == after_edit and Tracker(root).tasks['03.01.01'].disposition == 'unplanned'
fresh_revision = DispositionRevision.capture(Tracker(root), **review_request)
note_task(root, 'parent', message='Independent author progress while the child decision is reviewed.')
final, reviewed = transition_tasks(root, **review_request, expected_revision=fresh_revision)
assert 'A newer addressed definition needs its own review.' in final.tasks['03.01.01'].body
assert final.tasks['03.01.01'].disposition == 'rejected'
assert final.state['notes'][-1]['message'] == 'Independent author progress while the child decision is reviewed.\n'
assert captured.inventory(sort='id') == old_inventory
assert captured.status('delivered', history=True) == old_history
assert captured.sequence_status('accepted') == old_gate
assert snapshot.files == snapshot_files
with mock.patch('queuetie.tracker.git_head', side_effect=AssertionError('captured reconstruction read live HEAD')):
    historical = Tracker(root, config=snapshot.config, policy=snapshot.policy,
        state=decode_json(snapshot.files[snapshot.config.state], 'captured state'),
        catalogue_text=snapshot.files[snapshot.config.tasks].decode('utf-8'),
        _head=snapshot.head, _today=snapshot.today)
    historical._files = dict(snapshot.files)
    assert historical.status('delivered', history=True) == old_history
    assert historical.inventory(sort='id') == old_inventory
assert before_preview.status('review')['disposition'] == 'unplanned'
phases.append('reviewed-input-freshness')

# Phase 5: final live scope is mixed, current completion remains false, and
# retained historic success is independently inspectable but never reused.
before = files()
final_inventory = final.inventory(sort='id')
assert final_inventory['disposition_counts'] == fixture['final_disposition_counts']
assert all(not task.done for task in final.tasks.values())
assert final.file_bytes('done') == reduced_journal and final.state['completions'] == reduced_completions
assert sum(len(cycles) for cycles in final.state['completions'].values()) == 3
assert all(event['completion_evidence'] is False for event in final.state['planning_events'])
assert final.state['pending_planning'] is None
summary = run('status')
assert summary['tasks'] == 10 and summary['done'] == 0 and summary['pending'] == 10
assert summary['disposition_counts'] == fixture['final_disposition_counts']
assert summary['planned_pending_tasks'] == 4 and summary['review_count'] == 4 and summary['rejected_count'] == 2
review_ids = fixture['diamond_withdrawal']['targets']
assert ids(run('status', '--disposition', 'unplanned', '--sort', 'id')) == review_ids
assert ids(run('status', '--disposition', 'rejected', '--parent', 'parent', '--sort', 'id')) == ['03.01.01', '03.01.02']
assert run('status', 'review', '--context')['model_override'] == fixture['tasks'][-2]['model_override']
assert run('status', 'prerequisite', '--dependencies')['disposition'] == 'unplanned'
assert not run('status', '--sequence', 'accepted')['closure']['closed']
history = run('status', 'delivered', '--history')
assert history['disposition'] == 'planned' and not history['complete']
assert [row['operation_id'] for row in history['planning_history']] == [withdrawal['operation_id'], commitment['operation_id']]
assert all(not row['completion_evidence'] for row in history['planning_history'])
assert all('disposition' not in row for row in history['history'] if row['operation'] in ('done', 'note', 'reopen'))
reason = fixture['seed_decisions'][1]['reason']
assert run('status', 'rejected', '--history')['planning_decision']['reason'] == reason
human = run('status', 'rejected', '--history', json_output=False)
assert '\x1b' not in human and '\u202e' not in human and '${HOME}' in human
planned = set(fixture['final_planned_ids'])
forecast = final.plan(100)
assert set(forecast_ids(forecast)) == planned
assert set(forecast_ids(run('plan', '--next', '100'))) == planned
id_stream = run('plan', '--id', json_output=False)
assert id_stream == '01.01\n'
next_id = run('next', '--id', json_output=False)
assert next_id == '01.01\n'
assert final.next_task()['task'] == '01.01'
for ident in review_ids + ['03.01.01', '03.01.02']:
    assert not final.status(ident)['selectable']
detached = final.inventory(dispositions=['rejected'])
detached['items'][0]['planning_decision']['reason'] = 'Caller mutation'
assert final.inventory(sort='id') == final_inventory
assert files() == before
check_project(final, generated=True, strict_evidence=True)
run('check', '--generated', '--strict-evidence')
assert files() == before
assert stat.S_IMODE(final.config.tasks.stat().st_mode) == 0o640
assert stat.S_IMODE(final.config.done.stat().st_mode) == 0o600
assert b'\n' not in final.config.tasks.read_bytes().replace(b'\r\n', b'')
assert not any(forbidden(name) for name in sys.modules)
phases.append('truthful-final-projections')
assert phases == [phase['id'] for phase in fixture['phases']]
print(json.dumps(dict(passed=True, mixed_native_capture=True, closed_scope_reconciliation=True,
    explicit_dependency_reconciliation=True, reviewed_input_freshness=True,
    truthful_completion_history=True, projections_read_only=True, no_providers=True,
    api_origin=disposition_operations.__file__, api_origins=api_origins, interpreter=sys.executable,
    fixture_id=fixture['id'], fixture_sha256=hashlib.sha256(fixture_bytes).hexdigest(),
    phases=phases, refusals=refusals, commands=commands)))
'''


CLI_DRIVER = PROVIDER_GUARD + r'''
import json
from pathlib import Path
from queuetie import cli
expected = json.loads(Path(__file__).with_name('expected-api.json').read_text())
assert cli.__file__ == expected['api_origins']['queuetie.cli']
assert sys.executable == expected['interpreter']
raise SystemExit(cli.main(sys.argv[1:]))
'''


def run_scenario(python, root, *, env=None):
    root = Path(root)
    root.mkdir(parents=True, exist_ok=False)
    fixture = Path(__file__).with_name('fixtures') / 'planning_foundations/mixed.json'
    (root / 'mixed.json').write_bytes(fixture.read_bytes())
    (root / 'provider_guard.py').write_text(PROVIDER_GUARD, encoding='utf-8')
    (root / 'foundation_cli.py').write_text(CLI_DRIVER, encoding='utf-8')
    driver = root / 'foundation_driver.py'
    driver.write_text(DRIVER, encoding='utf-8')
    # The whole workflow runs in one driver process; under load it can exceed 90 s
    # (a loaded 4-CPU VM, 07.01). This bounds a hang; it is not a duration target.
    result = subprocess.run([str(python), '-B', str(driver)], cwd=root,
                            env=dict(os.environ if env is None else env), text=True,
                            encoding='utf-8', capture_output=True, timeout=600)
    assert result.returncode == 0, result.stdout + result.stderr
    assert not result.stderr, result.stderr
    report = json.loads(result.stdout)
    assert report['passed'] and report['closed_scope_reconciliation'] and report['no_providers'], report
    return report
