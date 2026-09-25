"""13.08 integrated native-model workflow, identical for source/wrapper/wheel.

Only the launcher/install location differs. All task behavior uses public CLI
commands; file edits model supported configuration/handwritten Markdown input.
Provider fixtures are deliberately unusable, and no live service is contacted.
"""
from __future__ import annotations

import html
import json
import os
from pathlib import Path
import re
import shlex
import sys

from model_structural_support import (BROKEN_PROVIDER, MISSING_PROVIDER,
                                      ProviderTripwire, ScenarioCommands, snapshot)

PHASES = (
    'custom_paths', 'authoring_and_agreement', 'batch_previews_and_noops',
    'invalid_input_no_publication', 'inspection_and_comparison',
    'scheduling_and_optional_work', 'editor_and_notes',
    'completion_reopening_and_units', 'retirement_restoration_and_history',
    'final_read_only_and_integrity',
)


def run_scenario(command, root, *, env=None, package_directory,
                 startup_directory=None, report_path=None, editor_python=sys.executable):
    root = Path(root)
    root.mkdir(parents=True, exist_ok=False)
    sandbox = root.parent/(root.name+' structural fixtures')
    environment = dict(os.environ if env is None else env)
    wrapper_root = Path(startup_directory).parent if startup_directory else None
    spec = '\ufeff  native-1308-REQUEST café\u0301 🧠\r\n\t${HOME} $(not-a-command)\n<!-- task: {} -->\x1b[31m\u202e  '
    pair = dict(provider=BROKEN_PROVIDER, spec=spec)
    alternate = dict(provider=BROKEN_PROVIDER, spec=spec+' ')
    missing = dict(provider=MISSING_PROVIDER, spec='opaque;validation-is-not-requested')
    paths = dict(tasks='planning/All Tasks.md', todo='views/Queue.md', done='history/Journal.md',
                 state='.queuetie/State.json', policy='.queuetie/Policy.json')
    with ProviderTripwire(root, sandbox, env=environment, package_directory=package_directory,
                         startup_directory=startup_directory) as guard:
        calls = ScenarioCommands(command, root, guard, report_path=report_path, wrapper_root=wrapper_root)
        run, read = calls.run, calls.readonly
        calls.phase = PHASES[0]
        run('init', *[value for name, path in paths.items() for value in ('--'+name+'-file', path)],
            '--optional-group', '90')
        config = root/'queuetie.toml'
        configured = re.sub(r'(?m)^group\s*=.*$', 'group = "04"', config.read_text(encoding='utf-8'))
        configured = re.sub(r'(?m)^priority\s*=.*$', 'priority = 17', configured)
        config.write_text(configured + '\n[views]\npending="views/Pending.md"\n'
                          'completed="views/Completed.md"\ndeferred="views/Deferred.md"\n'
                          '\n[providers]\nauthoring_policy="skip"\n', encoding='utf-8')
        run('sync')
        summary = read('status')
        assert summary['files'] == paths and summary['defaults']['group'] == '04'
        for name in ('TASKS.md', 'TODO.md', 'DONE.md', 'task-state.json', 'task-policy.json'):
            assert not (root/name).exists(), 'custom path silently fell back to '+name
        tasks, journal, state = (root/paths[k] for k in ('tasks', 'done', 'state'))
        tasks.write_bytes(tasks.read_bytes().replace(b'\n', b'\r\n'))
        for path in (tasks, journal, state):
            path.chmod(0o640)
        with journal.open('ab') as stream:
            stream.write(b'\nHandwritten history: retain exactly.\n')
        initial_journal = journal.read_bytes()
        run('sync')
        calls.completed_phase(PHASES[0])

        calls.phase = PHASES[1]
        run('add', '01.01', '--title', 'First joint member', '--aliases', 'primary', '--unit', 'joint')
        run('add', '01.02', '--title', 'Second joint member', '--aliases', 'partner', '--unit', 'joint')
        assert read('status', 'primary')['unit_model']['status'] == 'delegate'
        run('edit', 'primary', '--model-provider', BROKEN_PROVIDER, '--model-spec-file', '-', raw=spec.encode())
        detail = read('status', 'primary')
        assert detail['model_override'] == pair and detail['unit_model']['status'] == 'mixed'
        model_file = sandbox/'exact specification.txt'
        model_file.write_bytes(spec.encode('utf-8'))
        run('edit', 'partner', '--model-provider', BROKEN_PROVIDER, '--model-spec-file', str(model_file))
        uniform = read('status', 'primary')['unit_model']
        assert uniform['status'] == 'uniform' and uniform['model_override'] == pair
        run('edit', 'partner', '--model-provider', BROKEN_PROVIDER, '--model-spec', alternate['spec'])
        conflict = read('status', 'primary')['unit_model']
        assert conflict == dict(status='conflict', model_override=None, members=[
            dict(task='01.01', complete=False, model_override=pair),
            dict(task='01.02', complete=False, model_override=alternate)])
        # Inline, named file and stdin all passed through the real CLI. The raw
        # string is unchanged even though comment-safe storage is ASCII escaped.
        assert spec not in tasks.read_text(encoding='utf-8')
        assert b'\\u003c!-- task:' in tasks.read_bytes()
        assert b'\n' not in tasks.read_bytes().replace(b'\r\n', b'')
        calls.completed_phase(PHASES[1])

        calls.phase = PHASES[2]
        preview = read('edit', 'primary', '--also', 'partner', '--model-provider', MISSING_PROVIDER,
                       '--model-spec', missing['spec'], '--dry-run')
        assert set(preview['fields']) == {'01.01', '01.02'}
        for ident, before in (('01.01', pair), ('01.02', alternate)):
            assert preview['fields'][ident]['model_override'] == {'before': before, 'after': missing}
        unchanged_state, unchanged_journal = state.read_bytes(), journal.read_bytes()
        run('edit', 'primary', '--also', 'partner', '--model-provider', MISSING_PROVIDER,
            '--model-spec', missing['spec'])
        assert read('status', 'primary')['unit_model']['model_override'] == missing
        read('edit', 'primary', '--also', 'partner', '--model-provider', MISSING_PROVIDER,
             '--model-spec', missing['spec'])  # genuine no-op, including mtimes
        read('edit', 'primary', '--also', 'partner', '--clear-model', '--dry-run')
        run('edit', 'primary', '--also', 'partner', '--clear-model')
        assert read('status', 'primary')['unit_model']['status'] == 'delegate'
        read('edit', 'primary', '--also', 'partner', '--clear-model')
        run('edit', 'primary', '--model-provider', BROKEN_PROVIDER, '--model-spec', spec)
        run('edit', 'partner', '--model-provider', BROKEN_PROVIDER, '--model-spec', alternate['spec'])
        assert state.read_bytes() == unchanged_state and journal.read_bytes() == unchanged_journal
        auto = read('add', '--title', 'Unreserved automatic request', '--model-provider', MISSING_PROVIDER,
                    '--model-spec', missing['spec'], '--dry-run')
        assert auto['candidate_id'] == '04.01' and not auto['event_identity_reserved']
        added = run('add', '--title', 'Automatically allocated', '--model-provider', MISSING_PROVIDER,
                    '--model-spec', missing['spec'])
        assert added['task'] == '04.01' and added['model_override'] == missing
        calls.completed_phase(PHASES[2])

        calls.phase = PHASES[3]
        for flags in (
                ('--model-provider', BROKEN_PROVIDER), ('--model-spec', 'partial'),
                ('--model-provider', BROKEN_PROVIDER, '--model-spec', 'x', '--clear-model'),
                ('--model-provider', BROKEN_PROVIDER, '--model-provider', MISSING_PROVIDER, '--model-spec', 'x'),
                ('--model-provider', BROKEN_PROVIDER, '--model-spec-file', '-', '--description-file', '-')):
            assert read('edit', 'primary', *flags, expected=2)['code'] == 'invalid_arguments'
        for raw in (b'\xff', b'\x00', b' \n\t', b'x'*16385):
            read('add', '--title', 'Must not be allocated', '--model-provider', BROKEN_PROVIDER,
                 '--model-spec-file', '-', raw=raw, expected=2)
        read('edit', 'primary', '--also', '99.99', '--model-provider', MISSING_PROVIDER,
             '--model-spec', 'must-not-publish-subset', expected=2)
        read('edit', 'primary', '--model-provider', BROKEN_PROVIDER,
             '--model-spec-file', str(sandbox/'does-not-exist'), expected=2)
        assert read('status', 'primary')['unit_model'] == conflict
        assert read('add', '--title', 'Still unreserved', '--dry-run')['candidate_id'] == '04.02'
        calls.completed_phase(PHASES[3])

        calls.phase = PHASES[4]
        run('add', '02.01', '--title', 'Parent with missing provider', '--model-provider', MISSING_PROVIDER,
            '--model-spec', missing['spec'])
        run('add', '02.02', '--title', 'Child delegates', '--parent', '02.01', '--requires', '02.01')
        run('add', 'G02.1', '--title', 'Verification gate', '--model-provider', BROKEN_PROVIDER,
            '--model-spec', 'gate-only')
        run('add', '--sequence', 'delivery', '--title', 'Parent then child',
            '--items', '02.01', '02.02', 'G02.1')
        sequence = read('status', '--sequence', 'delivery')
        assert 'unit_model' not in sequence and 'model_override' not in sequence
        assert [m['unit_model']['status'] for m in sequence['members']] == ['uniform', 'delegate', 'uniform']
        assert read('status', '02.02')['model_override'] is None
        read('edit', '--sequence', 'delivery', '--model-provider', BROKEN_PROVIDER,
             '--model-spec', 'not-a-task', expected=2)
        inventory = read('status', '--model-provider', BROKEN_PROVIDER, '--model-provider', MISSING_PROVIDER,
                         '--sort', 'id', '--limit', '2')
        assert inventory['matched'] == 5 and inventory['displayed'] == 2 and inventory['next_offset'] == 2
        assert [r['task'] for r in inventory['items']] == ['01.01', '01.02']
        assert read('status', '--no-model')['items'][0]['task'] == '02.02'
        assert read('status', '--model-provider', 'totally-absent')['items'] == []
        assert read('status', 'primary', '--context')['unit_model'] == conflict
        assert read('status', '02.02', '--dependencies')['model_override'] is None
        assert any(row['model_override'] == missing for row in read('status', '--tree')['items'])
        # Compare a model-only delta, then an equivalent source-escape spelling,
        # through the same command used for arbitrary incoming catalogues.
        text = tasks.read_bytes().decode('utf-8')
        match = re.search(r'<!-- task:\s*(\{.*?\})\s*-->', text)
        metadata = json.loads(match[1]); metadata['model_override'] = missing
        encoded = json.dumps(metadata, ensure_ascii=True).replace('<', '\\u003c').replace('>', '\\u003e')
        incoming = sandbox/'changed.md'
        incoming.write_bytes((text[:match.start(1)]+encoded+text[match.end(1):]).encode())
        changed = read('compare', str(incoming), expected=1)
        assert changed['definition_changes'] == []
        assert changed['metadata_changes'] == [dict(task='01.01', fields={
            'model_override': dict(local=pair, incoming=missing)})]
        equivalent = sandbox/'equivalent.md'
        assert r'\u00e9' in text
        equivalent.write_bytes(text.replace(r'\u00e9', 'é').encode())
        assert read('compare', str(equivalent))['metadata_changes'] == []
        bad = sandbox/'invalid.md'
        metadata['model_override'] = None
        bad.write_bytes((text[:match.start(1)]+json.dumps(metadata)+text[match.end(1):]).encode())
        read('compare', str(bad), expected=2)
        for args in (('status', 'primary'), ('status', 'primary', '--context'),
                     ('status', '--all'), ('plan',), ('compare', str(incoming))):
            output = read(*args, human=True, expected=1 if args[0] == 'compare' else 0)
            assert not any(c in output for c in ('\x1b', '\u202e', '\ufeff')), 'unsafe model display'
        full = BROKEN_PROVIDER+' '+json.dumps(spec, ensure_ascii=True)
        assert full in html.unescape((root/'views/Pending.md').read_text(encoding='utf-8'))
        # Strict next honors a declared sequence before unsequenced units;
        # a conflicting model request must not reorder that boundary.
        assert read('next', '--id', human=True) == '02.01\n'
        read('remove', '--sequence', 'delivery', '--dry-run')
        run('remove', '--sequence', 'delivery')
        calls.completed_phase(PHASES[4])

        calls.phase = PHASES[5]
        run('add', '90.01', '--title', 'Optional opaque request', '--model-provider', MISSING_PROVIDER,
            '--model-spec', 'optional-native-1308')
        excluded = read('status', '90.01')
        assert excluded['status'] == 'excluded' and excluded['unit_model']['status'] == 'uniform'
        assert all('90.01' not in row['tasks'] for row in read('plan')['forecast'])
        included = read('plan', '--include-optional')
        assert any('90.01' in row['tasks'] for row in included['forecast'])
        read('select', '90.01', expected=2)
        selected = run('select', '90.01', '--include-optional', '--reason', 'Explicit optional qualification')
        assert selected['model_override']['spec'] == 'optional-native-1308'
        assert read('plan')['current']['model_override']['spec'] == 'optional-native-1308'
        run('select', '--clear')
        assert read('next')['unit_model'] == conflict
        assert read('next', '--id', human=True) == '01.01\n'
        assert read('plan', '--id', human=True) == '01.01\n'
        selected = run('select', 'primary')
        assert selected['unit_model'] == conflict and selected['model_override'] == pair
        assert read('plan')['current']['unit_model'] == conflict
        run('select', '--clear')
        run('defer', 'partner', '--reason', 'Explicit external wait', '--indefinite')
        deferred = next(row for row in read('plan', '--ready') if row['unit'] == 'unit:joint')
        assert deferred['unit_model'] == conflict
        run('undefer', 'partner')
        assert read('next')['task'] == '01.01'
        # Optional completion requires an explicit policy opt-in; the request is
        # never a reason to change that policy. Reopening is likewise explicit.
        read('done', '90.01', '--no-message', expected=2)
        run('done', '90.01', '--include-optional', '--no-message')
        run('reopen', '90.01', '--include-optional', '--reason', 'Qualification repeat')
        assert read('status', '90.01')['model_override']['spec'] == 'optional-native-1308'
        calls.completed_phase(PHASES[5])

        calls.phase = PHASES[6]
        run('add', '03.01', '--title', 'Archive round trip', '--aliases', 'historical',
            '--model-provider', BROKEN_PROVIDER, '--model-spec-file', str(model_file))
        run('add', '03.02', '--title', 'Legacy absence stays absent')
        settings = sandbox/'editor.json'
        settings.write_text(json.dumps(dict(text='Edited prose; not a model request.\n')), encoding='utf-8')
        editor = shlex.join([str(editor_python), str(Path(__file__).with_name('fake_editor.py')), str(settings)])
        run('edit', 'historical', '--editor', extra_env={'VISUAL': editor, 'EDITOR': editor})
        detail = read('status', 'historical')
        assert detail['model_override'] == pair and 'Edited prose' in detail['description']
        run('edit', 'historical', '--editor', '--model-provider', MISSING_PROVIDER,
            '--model-spec', missing['spec'], extra_env={'VISUAL': editor, 'EDITOR': editor})
        assert read('status', 'historical')['model_override'] == missing
        run('edit', 'historical', '--model-provider', BROKEN_PROVIDER, '--model-spec', spec)
        preview = read('note', 'historical', '--message', 'Observed structural behavior.', '--dry-run')
        assert preview['can_apply']
        run('note', 'historical', '--message', 'Observed structural behavior.', '--request-id', 'native-1308-note')
        read('note', 'historical', '--message', 'Observed structural behavior.', '--request-id', 'native-1308-note')
        assert read('status', 'historical')['model_override'] == pair
        calls.completed_phase(PHASES[6])

        calls.phase = PHASES[7]
        original = tasks.read_bytes()
        read('done', 'primary', '--message', 'Explicit measured outcome.', '--dry-run')
        run('done', 'primary', '--message', 'Explicit measured outcome.')
        after_done_journal = journal.read_bytes()
        read('done', 'primary', '--message', 'Explicit measured outcome.')
        completed_conflict = dict(conflict, members=[dict(conflict['members'][0], complete=True), conflict['members'][1]])
        assert read('status', 'partner')['unit_model'] == completed_conflict
        forecast = next(r for r in read('plan')['forecast'] if r['unit'] == 'unit:joint')
        assert forecast['tasks'] == ['01.02'] and forecast['unit_model'] == completed_conflict
        assert read('next')['task'] == '01.02'
        run('edit', 'partner', '--clear-unit')
        assert read('status', 'partner')['unit_model']['model_override'] == alternate
        run('edit', 'partner', '--unit', 'joint')
        assert read('status', 'partner')['unit_model'] == completed_conflict
        read('reopen', 'primary', '--reason', 'Verify retained request', '--dry-run')
        run('reopen', 'primary', '--reason', 'Verify retained request')
        assert tasks.read_bytes() == original and journal.read_bytes() == after_done_journal
        assert read('status', 'primary')['unit_model'] == conflict
        calls.completed_phase(PHASES[7])

        calls.phase = PHASES[8]
        original = tasks.read_bytes()
        read('remove', 'historical', '--dry-run')
        run('remove', 'historical')
        archived = read('status', 'historical')
        assert archived['model_override'] == pair and archived['unit_model'] is None
        assert read('status', 'historical', '--history')['model_override'] == pair
        assert any(r['task'] == '03.01' and r['model_override'] == pair
                   for r in read('status', '--state', 'removed', '--has-model')['items'])
        read('add', '03.01', '--title', 'Cannot reuse retired identity', expected=2)
        read('add', '03.03', '--title', 'Cannot reuse retired alias', '--aliases', 'historical', expected=2)
        read('restore', 'historical', '--reason', 'Restore exact request', '--dry-run')
        run('restore', 'historical', '--reason', 'Restore exact request')
        assert tasks.read_bytes() == original
        # History continues to describe the archived request after a live edit.
        run('edit', 'historical', '--model-provider', MISSING_PROVIDER, '--model-spec', missing['spec'])
        history = read('status', 'historical', '--history')
        assert history['model_override'] == missing
        removal = next(row for row in history['history'] if row['operation'] == 'remove')
        assert removal['model_override'] == pair
        run('done', 'historical', '--message', 'Only this explicit evidence was observed.')
        before_retirement = journal.read_bytes()
        run('remove', 'historical', '--allow-done')
        run('restore', 'historical')
        assert journal.read_bytes() == before_retirement
        assert read('status', 'historical')['model_override'] == missing
        run('remove', '03.02')
        run('restore', '03.02')
        legacy = read('status', '03.02')
        assert legacy['model_override'] is None and 'model_override' not in legacy['metadata']
        calls.completed_phase(PHASES[8])

        calls.phase = PHASES[9]
        run('add', '--sequence', 'delivery', '--title', 'Parent then child',
            '--items', '02.01', '02.02', 'G02.1')
        run('sync')
        for args in (('status',), ('status', '--all'), ('status', '--tree'), ('status', '--has-model'),
                     ('status', 'primary', '--context'), ('status', 'historical', '--history'),
                     ('status', '02.02', '--dependencies'), ('status', '--sequence', 'delivery'),
                     ('plan',), ('plan', '--ready'), ('next',), ('check', '--generated', '--strict-evidence')):
            read(*args)
        assert journal.read_bytes().startswith(initial_journal)
        assert 'native-1308-REQUEST' not in journal.read_text(encoding='utf-8'), 'request invented execution evidence'
        ledger = json.loads(state.read_bytes())
        assert not any(value for key, value in ledger.items() if key.startswith('pending_'))
        assert 'unit_model' not in ledger and 'model_resolution' not in ledger
        for path in (tasks, journal, state):
            assert path.stat().st_mode & 0o777 == 0o640, path
        assert b'\n' not in tasks.read_bytes().replace(b'\r\n', b'')
        assert guard.unchanged_candidates()
        calls.completed_phase(PHASES[9])
        assert tuple(calls.report['phases']) == PHASES
        # Check all canonical command responsibilities used in this workflow,
        # rather than claiming coverage from a list of untouched booleans.
        verbs = {row['argv'][len(command)+2] for row in calls.report['commands']}
        expected_verbs = {'init','add','edit','status','compare','plan','next','select','defer',
                          'undefer','note','done','reopen','remove','restore','sync','check'}
        assert verbs == expected_verbs, verbs
        calls.report['canonical_commands'] = sorted(verbs)
        return calls.finish()
