"""26.03 real executable review scenario shared by source/launcher/wheel tests.

Rejection is constructed using the accepted foundation API solely to verify
review exits; this does not expose or qualify the later sequence-27 CLI.
"""
from __future__ import annotations
from contextlib import contextmanager
import json
import os
from pathlib import Path
import subprocess
import sys


def snapshot(root):
    return {p.relative_to(root).as_posix(): (p.read_bytes(), p.stat().st_mtime_ns, p.stat().st_mode & 0o777)
            for p in root.rglob('*') if p.is_file()}


@contextmanager
def readonly(root):
    paths = [*root.rglob('*'), root]
    modes = {p: p.stat().st_mode & 0o777 for p in paths}
    try:
        for path in paths:
            path.chmod(modes[path] & ~0o222)
        yield
    finally:
        # Restore traversal/write access before tempfile cleanup.
        for path in reversed(paths):
            path.chmod(modes[path])


def guarded_inspection(root, *, reject=False):
    from disposition_storage_support import forbid_providers
    with forbid_providers():
        try:
            __import__('queuetie.provider_worker')
        except AssertionError:
            pass
        else:
            raise AssertionError('provider guard control failed')
        import queuetie.review
        from queuetie.cli import _summary
        from queuetie.disposition_operations import transition_tasks
        from queuetie.tracker import Tracker
        from queuetie.validation import check_project
        from queuetie.views import render_views
        if reject:
            transition_tasks(root, ['90.01'], 'rejected', reason='Review resolved by a retained decision')
        tracker = Tracker(root)
        before = snapshot(root)
        report = tracker.review()
        assert check_project(tracker, generated=True, strict_evidence=True)['warnings'] == []
        render_views(tracker, tracker._files)
        assert snapshot(root) == before
        return dict(operation_origin=str(Path(queuetie.review.__file__).resolve()),
                    review=report, summary=_summary(tracker), state=tracker.state,
                    provider_guard_control=True)


def run_scenario(command, python, root, *, env, fixtures=None):
    root = Path(root)
    root.mkdir(parents=True)
    project = root / 'review project café'
    project.mkdir()
    (project / 'queuetie.toml').write_text('schema=1\n[views]\nreview="reading/REVIEW.md"\n'
                                         'pending="reading/PENDING.md"\n', encoding='utf-8')
    fixtures = Path(fixtures or Path(__file__).parent)
    driver = fixtures / Path(__file__).name
    command = list(map(str, command))
    records = []

    def cli(*words, expected=0, json_output=True, pure=False):
        before = snapshot(project) if pure else None
        argv = [*command, '--root', str(project), *words, *(['--json'] if json_output else [])]
        p = subprocess.run(argv, cwd=root, env=env, text=True, encoding='utf-8',
                           capture_output=True, timeout=120)
        records.append(dict(args=list(words), exit_code=p.returncode, expected=expected,
                            json_output=json_output, readonly=pure))
        assert p.returncode == expected, (records[-1], p.stdout, p.stderr)
        assert not (p.stderr if expected == 0 else p.stdout), (records[-1], p.stdout, p.stderr)
        if pure:
            assert snapshot(project) == before, ('inspection wrote files', records[-1])
        if not json_output:
            return p.stdout if expected == 0 else p.stderr
        envelope = json.loads(p.stdout if expected == 0 else p.stderr)
        assert envelope['schema_version'] == 1 and envelope['ok'] is (expected == 0)
        assert envelope['exit_code'] == expected and envelope['command'] == words[0]
        return envelope['data' if expected == 0 else 'error']

    def worker(mode):
        p = subprocess.run([str(python), '-B', str(driver), mode, str(project)], cwd=root,
                           env=env, text=True, encoding='utf-8', capture_output=True, timeout=120)
        assert p.returncode == 0 and not p.stderr, (mode, p.stdout, p.stderr)
        return json.loads(p.stdout)

    cli('init', '--optional-group', '90')
    cli('add', '01.01', '--title', 'Review parent', '--disposition', 'unplanned', '--aliases', 'parent')
    cli('add', '01.02', '--title', 'Idea café', '--disposition', 'unplanned', '--aliases', 'idea',
        '--parent', 'parent', '--labels', 'research', '--description', 'Exact raw scope 雪.',
        '--model-provider', 'not-installed', '--model-spec', '  Raw café\nrequest  ', '--model-validation', 'skip')
    cli('add', '90.01', '--title', 'Optional idea', '--disposition', 'unplanned')
    cli('note', 'idea', '--message', 'Research observation', '--request-id', 'review:observation')
    original = worker('inspect')
    assert original['provider_guard_control']
    assert original['summary']['queue_status'] == 'no-planned-work'
    assert original['summary']['review_count'] == 3 and original['summary']['done'] == 0
    journal = (project / 'DONE.md').read_bytes()
    before = snapshot(project)
    assert cli('status', '--review', pure=True)['matched'] == 3
    row = cli('status', '--review', '--parent', 'parent', '--model-provider', 'not-installed',
              '--has-model', '--label', 'research', '--search', 'cafe\u0301', pure=True)
    assert row['displayed'] == row['matched'] == 1 and row['review_count'] == 3
    assert row['items'][0]['task'] == '01.02'
    assert row['items'][0]['metadata']['model_override']['spec'] == '  Raw café\nrequest  '
    page = cli('status', '--review', '--sort', 'id', '--limit', '1', '--offset', '1', pure=True)
    assert page['items'][0]['task'] == '01.02' and page['next_offset'] == 2
    assert cli('status', '--review', '--id', '--sort', 'id', '--limit', '1', '--offset', '1',
               json_output=False, pure=True) == '01.02\n'
    assert cli('status', '--review', '--id', '--offset', '999', json_output=False, pure=True) == ''
    assert cli('status', '--review', '--id', '--limit', '1', pure=True)['matched'] == 3
    assert cli('status', '--review', '--search', 'absent phrase', pure=True)['matched'] == 0
    for verb in ('next', 'plan'):
        for flags in ((), ('--include-optional',)):
            assert cli(verb, '--id', *flags, json_output=False, pure=True) == 'no_task\n'
    cli('status', 'idea', '--context', pure=True)
    history = cli('status', 'idea', '--history', pure=True)
    assert any(e['operation'] == 'note' and not e['completion_evidence'] for e in history['history'])
    for flags in (('--review', '--state', 'removed'), ('--review', '--disposition', 'planned'),
                  ('--review', '--id', '--resolve-model'), ('--id',)):
        assert cli('status', *flags, expected=2, pure=True)['code'] == 'invalid_arguments'
    assert snapshot(project) == before
    cli('edit', 'idea', '--priority', '0', '--labels', 'reviewed')
    assert cli('status', '--review', '--sort', 'priority', pure=True)['items'][0]['task'] == '01.02'
    assert cli('next', '--id', json_output=False, pure=True) == 'no_task\n'
    cli('disposition', 'idea', '--to', 'planned', '--group-only', '--reason', 'Explicit new commitment')
    report = cli('status', '--review', pure=True)
    assert report['matched'] == 2 and {r['task'] for r in report['items']} == {'01.01', '90.01'}
    assert cli('next', '--id', json_output=False, pure=True) == '01.02\n'
    mixed = cli('status', pure=True)
    assert mixed['review_count'] == 2 and mixed['disposition_counts']['planned'] == 1
    rejected = worker('reject')
    assert rejected['summary']['rejected_count'] == 1 and rejected['summary']['review_count'] == 1
    assert rejected['summary']['done'] == 0
    assert rejected['state']['notes'] == original['state']['notes']
    assert rejected['state']['completions'] == original['state']['completions']
    assert (project / 'DONE.md').read_bytes() == journal
    decision = cli('status', '--disposition', 'rejected', '--state', 'pending', pure=True)
    assert [r['task'] for r in decision['items']] == ['90.01']
    retained = cli('status', '90.01', '--history', pure=True)
    assert retained['disposition'] == 'rejected' and not retained['complete']
    cli('add', '02.01', '--title', 'Archived review', '--disposition', 'unplanned')
    cli('remove', '02.01')
    live = cli('status', '--review', pure=True)
    assert live['review_count'] == live['matched'] == 1
    archive = cli('status', '--disposition', 'unplanned', '--state', 'removed', pure=True)
    assert [r['task'] for r in archive['items']] == ['02.01']
    text = (project / 'reading/REVIEW.md').read_text()
    assert 'Review parent' in text and 'Idea café' not in text and 'Optional idea' not in text
    assert 'Archived review' not in text and '- [ ]' not in text and '- [x]' not in text
    cli('check', '--generated', '--strict-evidence', pure=True)
    with readonly(project):
        guarded = worker('inspect')
        cli('status', '--review', pure=True)
        cli('status', '--review', '--id', json_output=False, pure=True)
        cli('status', 'idea', '--history', pure=True)
        cli('check', '--generated', '--strict-evidence', pure=True)
    # Real consumer-closed stdout must preserve the quiet pipeline contract.
    p = subprocess.Popen([*command, '--root', str(project), 'status', '--review', '--id'],
                         cwd=root, env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    p.stdout.close()
    p.stdout = None
    _, stderr = p.communicate(timeout=120)
    assert p.returncode == 0 and stderr == b'', stderr
    final = worker('inspect')
    assert final['summary']['review_count'] == 1 and final['summary']['rejected_count'] == 1
    assert (project / 'DONE.md').read_bytes() == journal
    return dict(passed=True, commands=records, operation_origin=original['operation_origin'],
                live_review_ids=['01.01'], planned_ids=['01.02'], rejected_ids=['90.01'],
                archived_review_ids=['02.01'], provider_guard_control=guarded['provider_guard_control'],
                read_only_project_verified=True, quiet_pipe_exit=True,
                notes_and_completion_history_preserved=True,
                rejection_scope='foundation projection only; public rejection authoring remains sequence 27')


if __name__ == '__main__':
    print(json.dumps(guarded_inspection(Path(sys.argv[2]), reject=sys.argv[1] == 'reject'),
                     ensure_ascii=True))
