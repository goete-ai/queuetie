"""26.04 executable lifecycle workflow, shared by source/launcher/wheel tests.

The small guarded worker uses the *selected installation*, never source path
injection. CLI commands perform the public workflow; the worker inspects history
and injects one interrupted native removal to exercise the installed recovery.
"""
from __future__ import annotations
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys

from unplanned_review_scenario import snapshot

IDENT = '01.003.0007'
ALIAS = 'retained-idea'
PATHS = dict(tasks='planning/All Tasks.md', todo='views/Open.md', done='history/Done.md',
             state='.queuetie/State.json', policy='.queuetie/Policy.json')


def inspect(root, *, interrupt=False):
    from disposition_storage_support import forbid_providers
    with forbid_providers():
        try:
            __import__('queuetie.provider_worker')
        except AssertionError:
            pass
        else:
            raise AssertionError('provider guard positive control failed')
        from queuetie import removal_state
        from queuetie.tracker import Tracker
        tracker = Tracker(root)
        if interrupt:
            from unittest import mock
            from queuetie.removal import remove_tasks
            from queuetie.storage import atomic_write
            def stop_after_state(path, text):
                atomic_write(path, text)
                if path == tracker.config.state:
                    raise OSError('26.04 injected interruption after durable intent')
            with mock.patch('queuetie.operations.atomic_write', side_effect=stop_after_state):
                try:
                    remove_tasks(root, [ALIAS])
                except OSError as error:
                    assert str(error) == '26.04 injected interruption after durable intent'
                else:
                    raise AssertionError('the recovery injection did not fire')
            state = json.loads(tracker.config.state.read_text())
            assert state['pending_removal']['schema'] == 2
            return dict(interrupted=True, schema=2)
        from queuetie.validation import check_project
        before = snapshot(root)
        assert check_project(tracker, generated=True, strict_evidence=True)['warnings'] == []
        status = tracker.status(ALIAS)
        history = tracker.status(ALIAS, history=True)
        assert status['disposition'] == 'unplanned' and not status['selectable']
        assert status['delivery_membership'] == dict(group_gates=[], sequence=None)
        assert IDENT not in [i for row in tracker.plan()['forecast'] for i in row['tasks']]
        assert snapshot(root) == before
        return dict(operation_origin=str(Path(removal_state.__file__).resolve()),
                    provider_guard_control=True, status=status, history=history, state=tracker.state,
                    decisions=tracker.state['planning_events'],
                    notes=tracker.state['notes'], completions=tracker.state['completions'],
                    journal=tracker.file_bytes('done').hex())


def run_scenario(command, python, root, *, env, fixtures=None, first_timeout=120):
    """`first_timeout` bounds the command's first run, which may be the first
    execution of an installed entry point (44.08)."""
    root = Path(root)
    root.mkdir(parents=True)
    project = root / 'lifecycle project café'
    project.mkdir()
    fixtures = Path(fixtures or Path(__file__).parent)
    driver = fixtures / Path(__file__).name
    command = list(map(str, command))
    records = []
    first_runs = [first_timeout]

    def cli(*words, expected=0, pure=False, target=None):
        target = target or project
        before = snapshot(target) if pure else None
        result = subprocess.run([*command, '--root', str(target), *map(str, words), '--json'],
                                cwd=root, env=env, text=True, encoding='utf-8',
                                capture_output=True, timeout=first_runs.pop() if first_runs else 120)
        records.append(dict(args=list(map(str, words)), exit_code=result.returncode,
                            expected=expected, readonly=pure))
        assert result.returncode == expected, (records[-1], result.stdout, result.stderr)
        assert not (result.stderr if expected == 0 else result.stdout), (result.stdout, result.stderr)
        if pure:
            assert snapshot(target) == before, ('inspection modified input', records[-1])
        envelope = json.loads(result.stdout if expected == 0 else result.stderr)
        assert envelope['ok'] is (expected == 0) and envelope['exit_code'] == expected
        return envelope['data' if expected == 0 else 'error']

    def worker(mode='inspect', target=None):
        result = subprocess.run([str(python), '-B', str(driver), mode, str(target or project)],
                                cwd=root, env=env, text=True, encoding='utf-8',
                                capture_output=True, timeout=120)
        assert result.returncode == 0 and not result.stderr, (mode, result.stdout, result.stderr)
        return json.loads(result.stdout)

    flags = [arg for kind, name in PATHS.items() for arg in ('--' + kind + '-file', name)]
    cli('init', *flags)
    with (project / 'queuetie.toml').open('a', encoding='utf-8') as stream:
        stream.write('\n[views]\nreview="reading/REVIEW.md"\n')
    cli('add', IDENT, '--title', 'Retain café 雪', '--aliases', ALIAS, 'literal-id',
        '--labels', 'research', '--description', 'Original execution scope.',
        '--model-provider', 'not-installed', '--model-spec', '  exact ${MODEL}\n request ',
        '--model-validation', 'skip')
    cli('done', ALIAS, '--message', 'Actual success from an earlier execution cycle.')
    cli('disposition', ALIAS, '--to', 'unplanned', '--reason', 'Retain changed scope for review',
        '--reopen', IDENT, '--request-id', 'native-unplan')
    cli('note', ALIAS, '--message', 'Observation is not success.', '--request-id', 'native-note')
    tasks, state, done = (project / PATHS[k] for k in ('tasks', 'state', 'done'))
    tasks.write_bytes(tasks.read_bytes().replace(b'\n', b'\r\n'))
    for path, mode in ((tasks, 0o640), (state, 0o600), (done, 0o600)):
        path.chmod(mode)
    with done.open('ab') as stream:
        stream.write(b'\nHandwritten history remains verbatim.\n')
    cli('sync')
    original = worker()
    description = root / 'updated description.md'
    description.write_text('Revised scope.  \n\nExact ${TEXT} café 雪.\n', encoding='utf-8')
    cli('edit', ALIAS, '--description-file', description, '--labels', 'research', 'reviewed',
        '--priority', '1', '--dry-run', pure=True)
    cli('edit', ALIAS, '--description-file', description, '--labels', 'research', 'reviewed', '--priority', '1')
    cli('edit', ALIAS, '--clear-model')
    cli('edit', ALIAS, '--model-provider', 'not-installed', '--model-spec', ' Raw replacement\r\n${MODEL} ',
        '--model-validation', 'skip')
    cli('note', ALIAS, '--message', 'Observation is not success.', '--request-id', 'native-note', pure=True)
    cli('status', ALIAS, '--history', pure=True)
    cli('status', '--review', '--label', 'reviewed', pure=True)
    cli('done', ALIAS, '--message', 'Actual success from an earlier execution cycle.', expected=2, pure=True)
    cli('select', ALIAS, expected=2, pure=True)
    exact = tasks.read_bytes()
    old = worker()
    for key in ('decisions', 'notes', 'completions', 'journal'):
        assert old[key] == original[key], key
    cli('remove', ALIAS, '--dry-run', pure=True)
    cli('remove', ALIAS)
    archived = cli('status', ALIAS, '--history', pure=True)
    assert archived['status'] == 'removed' and archived['disposition'] == 'unplanned'
    cli('restore', ALIAS, '--dry-run', pure=True)
    cli('restore', ALIAS)
    cli('restore', ALIAS, pure=True)
    assert tasks.read_bytes() == exact
    assert worker('interrupt')['interrupted']
    accepted = state.read_bytes()
    changed = json.loads(accepted)
    note = changed['notes'][0]
    note['message'] = 'A different but structurally valid retained observation.\n'
    note['digest'] = hashlib.sha256(note['message'].encode('utf-8')).hexdigest()
    state.write_text(json.dumps(changed), encoding='utf-8')
    error = cli('sync', expected=2, pure=True)
    assert error['code'] == 'conflict' and 'decision history changed' in error['message'], error
    state.write_bytes(accepted)
    cli('sync')
    cli('remove', ALIAS, pure=True)
    retired = worker()
    clone = root / 'full historical clone'
    shutil.copytree(project, clone)
    before = snapshot(clone)
    cli('init', target=clone, pure=True)
    assert snapshot(clone) == before
    copied = worker(target=clone)
    assert copied['state'] == retired['state'] and copied['journal'] == retired['journal']
    cli('restore', ALIAS, target=clone)
    assert worker()['status']['status'] == 'removed'
    cli('restore', ALIAS)
    assert tasks.read_bytes() == exact
    # Adoption of a catalogue alone preserves definitions, not absent provenance.
    adopted = root / 'catalogue only'
    adopted.mkdir()
    shutil.copy2(tasks, adopted / 'TASKS.md')
    cli('init', target=adopted)
    row = cli('status', ALIAS, '--history', pure=True, target=adopted)
    assert row['disposition'] == 'unplanned' and row['planning_decision'] is None and row['history'] == []
    cli('compare', adopted / 'TASKS.md', pure=True)
    assert cli('plan', '--include-optional', pure=True)['forecast'] == []
    assert [row['task'] for row in cli('status', '--review', pure=True)['items']] == [IDENT]
    cli('check', '--generated', '--strict-evidence', pure=True)
    cli('check', '--generated', '--strict-evidence', target=clone, pure=True)
    cli('check', '--generated', '--strict-evidence', target=adopted, pure=True)
    final = worker()
    assert all(final[key] == old[key] for key in ('decisions', 'notes', 'completions', 'journal'))
    assert all(path.stat().st_mode & 0o777 == mode for path, mode in ((tasks, 0o640), (state, 0o600), (done, 0o600)))
    assert b'\r\n' in tasks.read_bytes() and tasks.read_bytes().replace(b'\r\n', b'').find(b'\n') == -1
    return dict(passed=True, commands=records, operation_origin=final['operation_origin'],
                provider_guard_control=True, history_preserved=True, explicit_unplanned=True,
                literal_id=IDENT, recovery_guard=True, import_and_clone=True, crlf_and_modes=True)


if __name__ == '__main__':
    print(json.dumps(inspect(Path(sys.argv[2]), interrupt=sys.argv[1] == 'interrupt'), ensure_ascii=True))
