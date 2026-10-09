"""22.03: one native tracker lifecycle using all five real bundled providers.

Successful results are checked against literal provider-owned corpora. Missing
installed files and external hostile candidates are confined to disposable
installations. Neither validation nor a completion message is model execution.
"""
from __future__ import annotations

from collections import Counter
import html
import json
from pathlib import Path
import re
import traceback

from five_provider_lifecycle_support import (
    SOURCE, PROVIDERS, TASKS, FiveProviderWorkflow, assert_literal_resolution,
    canonical, scheduling_projection, validation_result,
)
from model_cli_workflow_support import TRACKER_FILES, require


PHASES = ('setup', 'authoring', 'inspection', 'hostile', 'lifecycle', 'recovery', 'controls')
PHASE_COUNTS = dict(zip(PHASES, (11, 42, 19, 100, 35, 32, 1)))
CONTROLS = ('network', 'provider_import', 'discovery', 'provider_read', 'provider_exec', 'worker')
CHECKS = (
    'bundled-inventory', 'delegate-unit',
    *(provider + '-authoring' for provider in PROVIDERS),
    'all-unit-aggregates', 'cross-provider-uniform-batch',
    *(provider + '-raw-resolved-inspection' for provider in PROVIDERS),
    'scheduling-differential', 'selection-output', 'generated-raw-views',
    'comparison-model-only', 'strict-model-check',
    *(provider + '-' + state for provider in PROVIDERS
      for state in ('missing', 'disabled', 'untrusted', 'broken', 'recovered')),
    'validation-did-not-write-journal',
    *(provider + '-lifecycle' for provider in PROVIDERS),
    *(provider + '-interrupted-recovery' for provider in PROVIDERS),
    'no-persisted-interpretation', 'final-generated-check', 'host-guard-controls',
)


def _scenario_passed(report):
    if (type(report) is not dict or type(report.get('schema_version')) is not int
            or report['schema_version'] != 1 or report.get('task') != '22.03'
            or report.get('passed') is not True or report.get('status') != 'passed'
            or report.get('providers') != list(PROVIDERS)
            or report.get('phases') != list(PHASES)
            or report.get('guard_removed') is not True
            or report.get('provider_inputs_unchanged') is not True
            or not report.get('provider_inputs_before')
            or report.get('provider_inputs_before') != report.get('provider_inputs_after')
            or Counter(report.get('checks', [])) != Counter(CHECKS)):
        return False
    if [row.get('control') for row in report['controls']] != list(CONTROLS):
        return False
    if len(report['commands']) != report.get('command_count') or len(report['commands']) != sum(PHASE_COUNTS.values()):
        return False
    if (Counter(row.get('phase') for row in report['commands']) != PHASE_COUNTS
            or report.get('phase_counts') != PHASE_COUNTS):
        return False
    if set(report['phase_counts']) != set(PHASES):
        return False
    tokens = {}
    for row in report['commands'] + report['controls']:
        guard = row.get('guard')
        if (type(row.get('pid')) is not int or type(row.get('expected')) is not int
                or type(row.get('exit_code')) is not int or row['exit_code'] != row['expected']
                or not isinstance(row.get('argv'), list) or not row['argv']
                or not all(type(arg) is str for arg in row['argv'])
                or type(guard) is not dict or guard.get('pid') != row['pid']
                or guard.get('package') != report.get('package') or guard.get('active') is not True
                or guard.get('network_blocked') is not True
                or type(guard.get('token')) is not str or not guard['token']
                or guard['token'] in tokens or type(row.get('ordinary')) is not bool
                or row['ordinary'] is not guard.get('ordinary')
                or type(row.get('metadata_only')) is not bool
                or row['metadata_only'] is not guard.get('metadata_only')):
            return False
        tokens[guard['token']] = row
        if row.get('control'):
            if row['exit_code'] != 1 or not any(
                    attempt.get('kind') == row['control'] and attempt.get('pid') == row['pid']
                    and attempt.get('token') == guard['token'] for attempt in row['attempts']):
                return False
            continue
        if row.get('attempts') != [] or row['phase'] not in PHASES:
            return False
        if row.get('readonly') and row.get('readonly_preserved') is not True:
            return False
        if (row['ordinary'] or row['metadata_only']) and row.get('provider_free_verified') is not True:
            return False
        success = row['exit_code'] == 0 or (row['command'] == 'compare' and row['exit_code'] == 1)
        text = row['stdout' if success else 'stderr']
        if row['stderr' if success else 'stdout'] or not text.endswith('\n'):
            return False
        if 'PRIVATE-' in text or '\x1b' in text or '\u202e' in text:
            return False
        if not row.get('human'):
            envelope = json.loads(text)
            if (set(envelope) != {'schema_version', 'command', 'ok', 'exit_code',
                                 'data' if success else 'error'}
                    or type(envelope['schema_version']) is not int or envelope['schema_version'] != 1
                    or envelope['command'] != row['command'] or envelope['ok'] is not success
                    or envelope['exit_code'] != row['exit_code']):
                return False
    if [fault.get('task') for fault in report['faults']] != list(TASKS.values()):
        return False
    for fault in report['faults']:
        row = tokens.get(fault['token'])
        if (not row or row['command'] != 'remove' or row['expected'] != 2
                or fault['pid'] != row['pid'] or fault['published'] is not True):
            return False
    return bool(report.get('package')) and set(report['fixtures']) == set(PROVIDERS)


def scenario_passed(report):
    """An interrupted or unaudited run cannot masquerade as complete evidence."""
    try:
        return _scenario_passed(report)
    except (KeyError, TypeError, ValueError, AttributeError):
        return False


def run_scenario(command, root, *, package_directory, env=None, python=None,
                 startup_directory=None, report_path=None, fixture_root=SOURCE):
    w = FiveProviderWorkflow(command, root, package_directory=package_directory,
        env=env, python=python, startup_directory=startup_directory,
        report_path=report_path, fixture_root=fixture_root)
    run = w.run
    pairs = {provider: dict(provider=provider, spec=w.fixtures[provider]['cases']['valid']['spec'])
             for provider in PROVIDERS}
    ids = list(TASKS.values())
    aliases = {provider: 'member-' + provider for provider in PROVIDERS}

    def flags(provider, *, invalid=False):
        spec = w.fixtures[provider]['cases']['invalid' if invalid else 'valid']['spec']
        return ('--model-provider', provider, '--model-spec', spec)

    def assert_failure(result, provider, reason, *, status='unvalidated', authoring=False):
        if authoring:
            require(result['code'] == 'model_validation_failed', 'wrong authoring failure code')
            result = validation_result(result['details'])
        else:
            result = result['model_resolution']
        require(result['status'] == status and result['reason'] == reason
                and result['description'] is None, 'wrong failure outcome: ' + provider + '/' + reason)
        return result

    try:
        w.phase = 'setup'
        run('init', ordinary=True)
        w.base_config = w.config.read_text(encoding='utf-8')
        w.configure()
        run('sync', ordinary=True)
        require(w.report['package'] == str(w.package), 'CLI imported a different package')
        listing = run('providers', 'list', metadata=True, readonly=True)
        bundled_ids = {}
        for provider in PROVIDERS:
            selected = listing['providers'][provider]['selected']['candidate']
            require(selected['source'] == 'bundled'
                    and selected['root'] == str(w.bundled), 'bundled provider was substituted')
            bundled_ids[provider] = selected['candidate_id']
        w.check('bundled-inventory')
        for provider, task in TASKS.items():
            run('add', task, '--title', 'Implementation ' + task, '--aliases', aliases[provider],
                '--unit', 'joint', ordinary=True)
        run('add', '02.01', '--title', 'Independent work', ordinary=True)
        baseline_plan = run('plan', '--next', '10', ordinary=True, readonly=True)
        baseline_next = run('next', ordinary=True, readonly=True)
        w.check('delegate-unit', baseline_next['unit_model']['status'] == 'delegate')
        journal = w.project / 'DONE.md'
        original_journal = journal.read_bytes()
        w.phase_done()

        w.phase = 'authoring'
        aggregates = {'delegate'}
        for provider, task in TASKS.items():
            result = run('edit', task, *flags(provider), '--model-validation', 'auto')
            require(result['model_override'] == pairs[provider], 'auto changed requested pair')
            assert_literal_resolution(validation_result(result), provider, w.fixtures)
            checked = run('edit', aliases[provider], '--model-provider', provider,
                '--model-spec-file', '-', '--model-validation', 'required',
                raw=pairs[provider]['spec'].encode('utf-8'), readonly=True)
            assert_literal_resolution(validation_result(checked), provider, w.fixtures)
            rejected = run('edit', ids[0], '--also', *ids[1:], '--title', 'Never published',
                *flags(provider, invalid=True), '--model-validation', 'auto', expected=2, readonly=True)
            require(rejected['code'] == 'model_validation_failed'
                    and rejected['details']['model_validation']['results'][0]['tasks'] == ids,
                    'batch rejection lost complete target set')
            assert_literal_resolution(validation_result(rejected['details']), provider, w.fixtures, state='invalid')
            skipped = run('edit', task, *flags(provider, invalid=True),
                          '--model-validation', 'skip', ordinary=True)
            require(validation_result(skipped)['status'] == 'unchecked'
                    and validation_result(skipped)['description'] is None, 'skip ran provider work')
            invalid = run('status', task, '--resolve-model', readonly=True)
            assert_literal_resolution(invalid['model_resolution'], provider, w.fixtures, state='invalid')
            repaired = run('edit', task, *flags(provider), '--model-validation', 'required')
            assert_literal_resolution(validation_result(repaired), provider, w.fixtures)
            raw = run('status', task, ordinary=True, readonly=True)
            aggregates.add(raw['unit_model']['status'])
            require(raw['model_override'] == pairs[provider], 'recovery changed request')
            w.check(provider + '-authoring')
        preview = run('edit', ids[0], '--also', *ids[1:], *flags('codex'),
                      '--model-validation', 'required', '--dry-run', readonly=True)
        require(preview['model_validation']['results'][0]['tasks'] == ids, 'batch preview is incomplete')
        run('edit', ids[0], '--also', *ids[1:], *flags('codex'), '--model-validation', 'required')
        uniform = run('status', ids[0], ordinary=True, readonly=True)['unit_model']
        require(uniform['model_override'] == pairs['codex']
                and all(member['model_override'] == pairs['codex'] for member in uniform['members']),
                'joint uniform request is not exact')
        aggregates.add(uniform['status'])
        w.check('cross-provider-uniform-batch', uniform['status'] == 'uniform')
        for provider in PROVIDERS[1:]:
            run('edit', TASKS[provider], *flags(provider), '--model-validation', 'required')
        w.check('all-unit-aggregates', aggregates == {'delegate', 'mixed', 'uniform', 'conflict'})
        w.phase_done()

        w.phase = 'inspection'
        for provider, task in TASKS.items():
            raw = run('status', aliases[provider], ordinary=True, readonly=True)
            resolved = run('status', task, '--resolve-model', readonly=True)
            require(raw['model_override'] == resolved['model_override'] == pairs[provider]
                    and raw['metadata'] == resolved['metadata'] and 'model_resolution' not in raw,
                    'resolved inspection replaced raw data')
            assert_literal_resolution(resolved['model_resolution'], provider, w.fixtures)
            require(resolved['unit_model']['status'] == 'conflict'
                    and resolved['unit_model']['model_resolution'] is None,
                    'heterogeneous unit acquired a fabricated shared interpretation')
            for member, peer in zip(resolved['unit_model']['members'], PROVIDERS):
                require(member['task'] == TASKS[peer] and member['model_override'] == pairs[peer],
                        'joint member ordering or raw request changed')
                assert_literal_resolution(member['model_resolution'], peer, w.fixtures)
            w.check(provider + '-raw-resolved-inspection')
        plan = run('plan', '--next', '10', ordinary=True, readonly=True)
        resolved_plan = run('plan', '--next', '10', '--resolve-model', readonly=True)
        nxt = run('next', '--resolve-model', readonly=True)
        w.check('scheduling-differential',
            canonical(scheduling_projection(plan)) == canonical(scheduling_projection(baseline_plan))
            and canonical(scheduling_projection(resolved_plan)) == canonical(scheduling_projection(baseline_plan))
            and canonical(scheduling_projection(nxt)) == canonical(scheduling_projection(baseline_next)))
        require(run('next', '--id', human=True, ordinary=True, readonly=True) == ids[0] + '\n',
                'raw ID-only selection changed')
        selected = run('select', aliases['grok'], '--resolve-model')
        current = run('plan', '--next', '10', '--resolve-model', readonly=True)['current']
        w.check('selection-output', selected['current']['task'] == TASKS['grok']
            and selected['model_override'] == current['model_override'] == pairs['grok']
            and selected['unit_model']['status'] == current['unit_model']['status'] == 'conflict')
        run('select', '--clear', ordinary=True)
        pending = html.unescape((w.project / 'views/Pending.md').read_text(encoding='utf-8'))
        w.check('generated-raw-views', all(provider + ' ' + json.dumps(pair['spec'], ensure_ascii=True)
                                          in pending for provider, pair in pairs.items()))
        catalogue = (w.project / 'TASKS.md').read_text(encoding='utf-8')
        incoming = w.cwd / 'incoming.md'
        def replace_request(match):
            metadata = json.loads(match[1])
            pair = metadata.get('model_override')
            if pair:
                metadata['model_override'] = dict(provider=pair['provider'],
                    spec=w.fixtures[pair['provider']]['cases']['invalid']['spec'])
            return '<!-- task: ' + json.dumps(metadata, ensure_ascii=True).replace('<', '\\u003c').replace('>', '\\u003e') + ' -->'
        incoming.write_text(re.sub(r'<!-- task:\s*(\{.*?\})\s*-->', replace_request, catalogue), encoding='utf-8')
        comparison = run('compare', incoming, expected=1, ordinary=True, readonly=True)
        expected_changes = [dict(task=TASKS[provider], fields={'model_override': dict(
            local=pairs[provider], incoming=dict(provider=provider,
                spec=w.fixtures[provider]['cases']['invalid']['spec']))}) for provider in PROVIDERS]
        w.check('comparison-model-only', comparison['definition_changes'] == []
                and comparison['metadata_changes'] == expected_changes)
        checked = run('check', '--strict-models', '--generated', '--strict-evidence', readonly=True)
        w.check('strict-model-check', checked['model_check']['counts']['errors'] == 0
                and checked['model_check']['counts']['tasks'] == 6)
        w.phase_done()

        w.phase = 'hostile'
        external_ids = {}
        for provider, task in TASKS.items():
            # Remove only one copied installed entry. No alternate candidate has
            # been created for this provider yet, so this is genuinely missing.
            bindings = {peer: candidate for peer, candidate in bundled_ids.items() if peer != provider}
            w.configure(bindings=bindings)
            with w.unavailable(provider):
                absent = run('status', task, '--resolve-model', readonly=True)
                assert_failure(absent, provider, 'provider_missing')
                changed_spec = pairs[provider]['spec'] + '\n'
                permitted = run('edit', task, '--model-provider', provider, '--model-spec', changed_spec)
                require(validation_result(permitted)['reason'] == 'provider_missing'
                        and permitted['model_override'] == dict(provider=provider, spec=changed_spec),
                        'auto did not preserve unavailable raw request')
                denied = run('edit', task, *flags(provider), '--model-validation', 'required',
                             expected=2, readonly=True)
                assert_failure(denied, provider, 'provider_missing', authoring=True)
                run('plan', '--next', '10', ordinary=True, readonly=True)
                w.check(provider + '-missing')
            w.configure(bindings=bundled_ids)
            run('edit', task, *flags(provider), '--model-validation', 'required')
            w.configure(bindings=bundled_ids, disabled=[bundled_ids[provider]])
            disabled = run('status', task, '--resolve-model', readonly=True)
            assert_failure(disabled, provider, 'provider_disabled')
            permitted = run('edit', task, *flags(provider), readonly=True)
            require(validation_result(permitted)['reason'] == 'provider_disabled', 'auto rejected disabled provider')
            denied = run('edit', task, *flags(provider), '--model-validation', 'required',
                         expected=2, readonly=True)
            assert_failure(denied, provider, 'provider_disabled', authoring=True)
            run('status', task, ordinary=True, readonly=True)
            w.check(provider + '-disabled')
            w.configure(bindings=bundled_ids)
            sentinel = w.audit / (provider + '-hostile-imported')
            plugin = w.plugins / (provider + '.py')
            plugin.write_text('import sys\nfrom pathlib import Path\nPath(' + repr(str(sentinel))
                + ').write_text("imported")\nprint("PRIVATE-IMPORT")\n'
                'print("PRIVATE-IMPORT-STDERR", file=sys.stderr)\n'
                'raise RuntimeError("PRIVATE-EXCEPTION")\n', encoding='utf-8')
            listing = run('providers', 'list', metadata=True, readonly=True)
            candidate = next(row['candidate'] for row in listing['candidates']
                if row['candidate']['provider_id'] == provider and row['candidate']['source'] == 'file')
            external_ids[provider] = candidate['candidate_id']
            bindings = dict(bundled_ids, **{provider: candidate['candidate_id']})
            w.configure(bindings=bindings)
            untrusted = run('status', task, '--resolve-model', readonly=True)
            assert_failure(untrusted, provider, 'provider_untrusted')
            permitted = run('edit', task, *flags(provider), readonly=True)
            require(validation_result(permitted)['reason'] == 'provider_untrusted', 'auto rejected untrusted candidate')
            denied = run('edit', task, *flags(provider), '--model-validation', 'required',
                         expected=2, readonly=True)
            assert_failure(denied, provider, 'provider_untrusted', authoring=True)
            w.check(provider + '-untrusted', not sentinel.exists())
            w.approve_candidate(provider, candidate['candidate_id'])
            broken = run('status', task, '--resolve-model', readonly=True)
            failure = assert_failure(broken, provider, 'import_failed', status='plugin_error')
            require(failure['provenance']['source'] == 'file' and sentinel.is_file(),
                    'broken selected candidate was not executed or silently fell back')
            require(failure['provenance']['worker']['stdout']['retained_bytes'] > 0
                    and failure['provenance']['worker']['stderr']['retained_bytes'] > 0,
                    'noisy failure did not exercise both captured streams')
            denied = run('edit', ids[0], '--also', *ids[1:], '--title', 'Never published',
                         *flags(provider), '--model-validation', 'auto', expected=2, readonly=True)
            assert_failure(denied, provider, 'import_failed', status='plugin_error', authoring=True)
            require(denied['details']['model_validation']['results'][0]['tasks'] == ids,
                    'broken batch did not preserve complete target report')
            denied = run('edit', task, *flags(provider), '--model-validation', 'required',
                         expected=2, readonly=True)
            assert_failure(denied, provider, 'import_failed', status='plugin_error', authoring=True)
            run('check', '--generated', '--strict-evidence', ordinary=True, readonly=True)
            w.check(provider + '-broken')
            w.configure(bindings=bundled_ids)
            recovered = run('edit', task, *flags(provider), '--model-validation', 'required', readonly=True)
            assert_literal_resolution(validation_result(recovered), provider, w.fixtures)
            w.check(provider + '-recovered')
        w.check('validation-did-not-write-journal', journal.read_bytes() == original_journal)
        w.phase_done()

        w.phase = 'lifecycle'
        # Every first-party name now points to an explicitly approved broken
        # candidate. Ordinary commands are audited to forbid any provider work.
        w.configure(bindings=external_ids)
        for provider, task in TASKS.items():
            original = (w.project / 'TASKS.md').read_bytes()
            message = 'Measured independent completion for ' + task + '.'
            run('done', aliases[provider], '--message', message, ordinary=True)
            completed_journal = journal.read_bytes()
            require(completed_journal.startswith(original_journal) and message.encode() in completed_journal,
                    'completion changed historical journal bytes')
            run('done', task, '--message', message, ordinary=True, readonly=True)
            completed = run('status', task, '--resolve-model', readonly=True)
            require(completed['model_override'] == pairs[provider]
                    and next(member for member in completed['unit_model']['members']
                             if member['task'] == task)['complete'],
                    'completed joint member or original request disappeared')
            assert_failure(completed, provider, 'import_failed', status='plugin_error')
            ledger = json.loads((w.project / 'task-state.json').read_bytes())['completions']
            run('reopen', task, '--reason', 'Repeat the independently measured work.', ordinary=True)
            require((w.project / 'TASKS.md').read_bytes() == original
                    and journal.read_bytes() == completed_journal, 'reopening rewrote source or journal')
            run('remove', aliases[provider], ordinary=True)
            archived = run('status', aliases[provider], '--resolve-model', readonly=True)
            require(archived['model_override'] == pairs[provider] and archived['unit_model'] is None,
                    'archive changed native request')
            assert_failure(archived, provider, 'import_failed', status='plugin_error')
            run('restore', aliases[provider], '--reason', 'Restore the exact archived request.', ordinary=True)
            require((w.project / 'TASKS.md').read_bytes() == original
                    and journal.read_bytes() == completed_journal
                    and json.loads((w.project / 'task-state.json').read_bytes())['completions'] == ledger,
                    'restore rewrote archived request or completion evidence')
            require(all(pair['spec'].encode() not in completed_journal for pair in pairs.values()),
                    'model request was fabricated as execution evidence')
            w.check(provider + '-lifecycle')
        w.phase_done()

        w.phase = 'recovery'
        for provider, task in TASKS.items():
            original = (w.project / 'TASKS.md').read_bytes()
            journal_before = journal.read_bytes()
            ledger = json.loads((w.project / 'task-state.json').read_bytes())['completions']
            w.interrupt_removal(task)
            state_path = w.project / 'task-state.json'
            saved = state_path.read_bytes()
            pending = json.loads(saved)
            archived_metadata = re.search(r'<!-- task:\s*(\{.*?\})\s*-->', pending['removed'][task]['block'])
            require(pending['pending_removal'] is not None and archived_metadata is not None
                    and json.loads(archived_metadata[1])['model_override'] == pairs[provider],
                    'partial removal lost the native archive')
            run('status', task, expected=2, ordinary=True, readonly=True)
            # A self-consistent altered archive is still rejected by the original
            # publication receipt; sync cannot silently accept replacement input.
            damaged = json.loads(saved)
            archive = damaged['removed'][task]
            changed_block = archive['block'].replace(pairs[provider]['spec'], 'changed-after-publication')
            require(changed_block != archive['block'], 'recovery mutation did not change the archived request')
            archive['block'] = changed_block
            damaged['lifecycle'][-1]['archives'][task] = archive
            state_path.write_text(json.dumps(damaged), encoding='utf-8')
            error = run('sync', expected=2, ordinary=True, readonly=True)
            require(error['code'] == 'conflict', 'altered recovery archive was accepted')
            state_path.write_bytes(saved)
            run('sync', ordinary=True)
            run('restore', task, '--reason', 'Recovered the original interrupted removal.', ordinary=True)
            require((w.project / 'TASKS.md').read_bytes() == original and journal.read_bytes() == journal_before
                    and json.loads(state_path.read_bytes())['completions'] == ledger,
                    'recovery changed exact source or completion journal')
            raw = run('status', task, ordinary=True, readonly=True)
            require(raw['model_override'] == pairs[provider], 'recovery changed raw request')
            w.check(provider + '-interrupted-recovery')
        w.configure(bindings=bundled_ids)
        run('sync', ordinary=True)
        run('check', '--strict-models', '--generated', '--strict-evidence', readonly=True)
        w.check('final-generated-check')
        w.check('no-persisted-interpretation', all('model_resolution' not in (w.project / name).read_text()
            and 'model_validation' not in (w.project / name).read_text()
            for name in TRACKER_FILES if (w.project / name).exists()))
        w.phase_done()

        w.phase = 'controls'
        code = [
            ('network', 'import socket; socket.getaddrinfo("localhost", 80)', False),
            ('provider_import', 'import queuetie.provider_resolution', True),
            ('discovery', 'import os; list(os.scandir(' + repr(str(w.bundled)) + '))', True),
            ('provider_read', 'open(' + repr(str(w.bundled / 'codex.py')) + ').read()', True),
            ('provider_exec', 'exec(compile("pass", ' + repr(str(w.bundled / 'codex.py')) + ', "exec"))', True),
            ('worker', 'import subprocess, sys; subprocess.run([sys.executable, "-c", "pass"])', True),
        ]
        for name, snippet, ordinary in code:
            w.control(name, snippet, ordinary=ordinary)
        run('check', '--generated', '--strict-evidence', ordinary=True, readonly=True)
        w.check('host-guard-controls')
        w.phase_done()
        w.report.update(passed=True, status='passed', command_count=len(w.report['commands']),
                        phase_counts=dict(Counter(row['phase'] for row in w.report['commands'])))
    except BaseException as error:
        w.report.update(passed=False, status='interrupted' if isinstance(error, KeyboardInterrupt) else 'failed',
                        failure=str(error), traceback=traceback.format_exc())
        raise
    finally:
        w.close()
    if not scenario_passed(w.report):
        w.report.update(passed=False, status='failed', failure='incomplete five-provider lifecycle evidence')
        w.save()
        raise ValueError(w.report['failure'])
    return w.report
