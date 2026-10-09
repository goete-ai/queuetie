"""22.03: five-provider validation against real concurrent CLI writers.

The startup hooks stop at actual validation/publication/read boundaries. They do
not replace a decision, forge a provider result, or inject a production fallback.
Only explicitly reviewed disposable copies of the shipped provider artifacts are
changed. Their real parse methods run before the worker-lock observation.
"""
from __future__ import annotations

from collections import Counter
import hashlib
import json
import os
from pathlib import Path
import shutil
import signal
import subprocess
import time

from model_cli_contract_scenario import document
from model_cli_workflow_support import offline_environment, save_json


ROOT = Path(__file__).resolve().parents[1]
FIRST_PARTY = ('codex', 'claude', 'grok', 'kimi', 'deepseek')
CHECKS = ('bundled-authoring', 'task-conflict', 'config-conflict',
          'independent-writer', 'code-conflict', 'resource-conflict',
          'trust-conflict', 'worker-lock-free', 'coherent-reader')
PHASES = ('bundled-publication', 'reviewed-artifact-publication',
          'coherent-snapshots', 'final-integrity')
TRACKER_FILES = ('TASKS.md', 'TODO.md', 'DONE.md', 'task-state.json',
                 'task-policy.json', 'queuetie.toml')


STARTUP = r'''
import json, os
if os.environ.get('QT_FIVE_BARRIER'):
    import time
    from pathlib import Path
    _barrier = json.loads(os.environ['QT_FIVE_BARRIER'])
    def _announce(**data):
        path = Path(_barrier['ready'])
        temporary = path.with_name(path.name + '.tmp')
        temporary.write_text(json.dumps(dict(pid=os.getpid(), **data)))
        os.replace(temporary, path)
    def _wait():
        deadline = time.monotonic() + 45
        while not Path(_barrier['release']).exists():
            if time.monotonic() > deadline:
                raise TimeoutError('five-provider test barrier was not released')
            time.sleep(0.01)
    if _barrier['mode'] == 'handoff':
        from queuetie.model_validation import ModelAuthoringValidation
        _validate = ModelAuthoringValidation.__call__
        def _validated(self, proposal):
            receipt = _validate(self, proposal)
            assert self.report['accepted'], 'cannot announce a rejected validation'
            _announce(report=self.report)
            _wait()
            return receipt
        ModelAuthoringValidation.__call__ = _validated
    elif _barrier['mode'] == 'write':
        import queuetie.operations as _operations
        _write = _operations.atomic_write
        _writes = 0
        def _written(path, text):
            global _writes
            _write(path, text)
            _writes += 1
            if _writes == 1:
                _announce(path=str(path))
                _wait()
        _operations.atomic_write = _written
    elif _barrier['mode'] == 'reader':
        import fcntl
        import queuetie.snapshots as _snapshots
        _flock = fcntl.flock
        _observed = False
        def _read_lock(fd, operation):
            global _observed
            if operation == fcntl.LOCK_SH and not _observed:
                _observed = True
                # Establish actual contention instead of inferring it from a
                # sleeping child or merely announcing process startup.
                try:
                    _flock(fd, operation | fcntl.LOCK_NB)
                except BlockingIOError:
                    _announce(contended=True)
                else:
                    raise AssertionError('reader did not meet a held writer lock')
            return _flock(fd, operation)
        _snapshots.fcntl.flock = _read_lock
'''


WORKER_OBSERVER = r'''

# Disposable qualification instrumentation. The original provider still owns
# validation and the exact result; only its return is paused after real parsing.
import fcntl as _test_fcntl, json as _test_json, os as _test_os, time as _test_time
from pathlib import Path as _TestPath
_test_parse = type(plugin).parse_model_spec
def _test_observed_parse(self, raw_spec, *, config):
    result = _test_parse(self, raw_spec, config=config)
    fd = _test_os.open(_TEST_LOCK, _test_os.O_RDWR)
    try:
        _test_fcntl.flock(fd, _test_fcntl.LOCK_EX | _test_fcntl.LOCK_NB)
    finally:
        _test_os.close(fd)
    _test_ready = _TestPath(_TEST_READY)
    _test_temporary = _test_ready.with_name(_test_ready.name + '.tmp')
    _test_temporary.write_text(_test_json.dumps({
        'pid': _test_os.getpid(), 'provider': self.provider_id,
        'raw_spec': raw_spec, 'lock_free': True,
    }))
    _test_os.replace(_test_temporary, _test_ready)
    deadline = _test_time.monotonic() + 45
    while not _TestPath(_TEST_RELEASE).exists():
        if _test_time.monotonic() > deadline:
            raise TimeoutError('five-provider worker observation was not released')
        _test_time.sleep(0.01)
    return result
type(plugin).parse_model_spec = _test_observed_parse
'''


def _source_manifest(package):
    folder = Path(package) / 'provider_plugins'
    return {p.relative_to(folder).as_posix(): {
        'sha256': hashlib.sha256(p.read_bytes()).hexdigest(),
        'mode': p.stat().st_mode & 0o777,
    } for p in folder.rglob('*') if p.is_file()
        and '__pycache__' not in p.parts and p.suffix not in ('.pyc', '.pyo')}


def _scheduling(value):
    """Remove presentation only; keep every scheduling field and exact ordering."""
    if isinstance(value, dict):
        return {k: _scheduling(v) for k, v in value.items()
                if k not in ('model_override', 'model_resolution', 'unit_model',
                             'title', 'titles')}
    if isinstance(value, list):
        return [_scheduling(v) for v in value]
    return value


def scenario_passed(report):
    """An incomplete or duplicated phase/provider report cannot claim acceptance."""
    try:
        expected = Counter((provider, check)
                           for provider in FIRST_PARTY for check in CHECKS)
        actual = Counter((row['provider'], row['check']) for row in report['checks'])
        records = report['records']
        complete = (report['passed'] is True
                and report['providers'] == list(FIRST_PARTY)
                and report['completed_phases'] == list(PHASES)
                and actual == expected
                and report['commands'] == len(records) and bool(records)
                and all(type(row['exit_code']) is int and type(row['expected']) is int
                        and row['exit_code'] == row['expected']
                        and row['expected'] in (0, 2) and row['argv']
                        and type(row['stdout']) is str and type(row['stderr']) is str
                        and type(row['command']) is str and bool(row['command'])
                        and row['finished'] is True for row in records)
                and all(row['evidence']['command_indices']
                        and all(type(index) is int and 0 <= index < len(records)
                                for index in row['evidence']['command_indices'])
                        for row in report['checks'])
                and all(report[key] is True for key in (
                    'source_preserved', 'scheduling_unchanged', 'journal_unchanged',
                    'state_unchanged', 'no_persisted_resolution')))
        if not complete:
            return False
        decoded = [document(row['stdout'].encode('utf-8'), row['stderr'].encode('utf-8'),
                            code=row['exit_code'], command=row['command']) for row in records]
        for row in report['checks']:
            check, evidence = row['check'], row['evidence']
            commands = [records[index] for index in evidence['command_indices']]
            if check.endswith('-conflict'):
                first = commands[0]
                if (first['expected'] != 2 or evidence['no_partial_publication'] is not True
                        or evidence['fresh_retry'] is not True
                        or json.loads(first['stderr'])['error']['code'] != 'conflict'
                        or not any(item['expected'] == 0 and 'edit' in item['argv']
                                   and '--model-validation' in item['argv']
                                   and 'required' in item['argv'] for item in commands[1:])):
                    return False
            elif check in ('independent-writer', 'worker-lock-free'):
                if not (evidence['writer_finished_before_release'] is True
                        and evidence['independent_field_preserved'] is True):
                    return False
                if check == 'worker-lock-free':
                    observed = evidence['worker_receipt']
                    if not (observed['lock_free'] is True
                            and observed['provider'] == row['provider']
                            and type(observed['pid']) is int and observed['pid'] > 0):
                        return False
                    index = evidence['worker_command_index']
                    if index not in evidence['command_indices']:
                        return False
                    value = decoded[index]['model_validation']['results'][0]
                    worker = value['model_resolution']['provenance']['worker']
                    if not (worker['pid'] == observed['pid'] != records[index]['pid']
                            and value['model_override'] == dict(provider=row['provider'],
                                                               spec=observed['raw_spec'])):
                        return False
            elif check == 'coherent-reader':
                if not (evidence['reader_receipt']['contended'] is True
                        and evidence['all_providers_resolved'] is True):
                    return False
                for kind in ('writer', 'reader'):
                    index = evidence[kind + '_command_index']
                    if (index not in evidence['command_indices']
                            or evidence[kind + '_receipt']['pid'] != records[index]['pid']):
                        return False
        return True
    except (AssertionError, KeyError, IndexError, TypeError, ValueError):
        return False


def run_scenario(command, root, *, env=None, startup_directory=None,
                 report_path=None, package_directory=None, fixture_root=None):
    root = Path(root).resolve()
    root.mkdir(mode=0o700, parents=True, exist_ok=False)
    root.chmod(0o700)
    package = Path(package_directory or ROOT / 'src/queuetie').resolve()
    fixtures = Path(fixture_root or ROOT).resolve()
    source_before = _source_manifest(package)
    project = root / 'project'
    project.mkdir(mode=0o700)
    home = root / 'home'
    home.mkdir(mode=0o700)
    startup = root / 'startup'
    startup.mkdir(mode=0o700)
    hook = (Path(startup_directory) if startup_directory else startup) / 'sitecustomize.py'
    assert not hook.exists() and not hook.is_symlink(), 'never overwrite existing startup instrumentation'
    hook_owned = False
    environment = offline_environment(env)
    environment.update(HOME=str(home), XDG_CONFIG_HOME=str(home / 'config'),
                       XDG_STATE_HOME=str(home / 'state'))
    if startup_directory is None:
        environment['PYTHONPATH'] = str(startup) + (
            os.pathsep + environment['PYTHONPATH'] if environment.get('PYTHONPATH') else '')
    config_home = home / 'config/queuetie'
    config_home.mkdir(mode=0o700, parents=True)
    user_config = config_home / 'queuetie.toml'
    user_bytes = b'schema=1\n[providers.limits]\ntimeout_seconds=45\n'
    user_config.write_bytes(user_bytes)
    user_config.chmod(0o600)
    records, checks, completed_phases = [], [], []
    active = []
    release_paths = []
    report = dict(passed=False, providers=list(FIRST_PARTY), records=records,
                  checks=checks, completed_phases=completed_phases, commands=0,
                  package_directory=str(package), fixture_root=str(fixtures),
                  provider_source_manifest=source_before)

    def persist():
        report['commands'] = len(records)
        if report_path is not None:
            save_json(report_path, report)

    def argv(args):
        return [*map(str, command), '--root', str(project), *map(str, args), '--json']

    def spawn(args, *, expected=0, extra=None):
        row = dict(argv=argv(args), command=str(args[0]), cwd=str(root), expected=expected,
                   exit_code=None, finished=False, stdout='', stderr='')
        index = len(records)
        records.append(row)
        persist()
        process = subprocess.Popen(row['argv'], cwd=root,
            env=dict(environment, **(extra or {})),
            stdout=subprocess.PIPE, stderr=subprocess.PIPE, start_new_session=True)
        row['pid'] = process.pid
        item = (process, index, args)
        active.append(item)
        return item

    def finish(item):
        process, index, args = item
        out, err = process.communicate(timeout=70)
        row = records[index]
        row.update(exit_code=process.returncode, finished=True,
                   stdout=out.decode('utf-8'), stderr=err.decode('utf-8'))
        active.remove(item)
        persist()
        assert process.returncode == row['expected'], row
        return document(out, err, code=row['expected'], command=args[0])

    def run(*args, expected=0):
        return finish(spawn(args, expected=expected))

    def managed():
        return {name: (path.read_bytes(), path.stat().st_mode,
                       path.stat().st_mtime_ns)
                for name in TRACKER_FILES if (path := project / name).exists()}

    def marker_wait(marker, item):
        process = item[0]
        deadline = time.monotonic() + 45
        while not marker.exists():
            if process.poll() is not None:
                finish(item)
                raise AssertionError('process exited before the requested barrier')
            assert time.monotonic() < deadline, 'five-provider barrier was not reached'
            time.sleep(0.01)
        return json.loads(marker.read_text(encoding='utf-8'))

    def barriers(label):
        ready, release = root / (label + '-ready'), root / (label + '-release')
        assert not ready.exists() and not release.exists(), 'barrier labels must be unique'
        release_paths.append(release)
        return ready, release

    def checked(provider, check, first, **evidence):
        checks.append(dict(provider=provider, check=check,
            evidence=dict(command_indices=list(range(first, len(records))), **evidence)))
        persist()

    cases = {}
    for provider in FIRST_PARTY:
        suite = json.loads((fixtures / f'tests/fixtures/provider_{provider}/conformance-1.json').read_bytes())
        valid = [case for case in suite['cases']
                 if case['expect']['status'] == 'valid' and not case['config']]
        first = valid[0]
        second = next(case for case in valid if case['spec'] != first['spec'])
        cases[provider] = (first, second)

    ids = {provider: (f'01.{i:02}', f'02.{i:02}')
           for i, provider in enumerate(FIRST_PARTY, 1)}

    def edit_args(provider, case, *, batch=True, policy='required'):
        first, second = ids[provider]
        return ('edit', first, *(('--also', second) if batch else ()),
                '--model-provider', provider, '--model-spec', case['spec'],
                '--model-validation', policy)

    def assert_valid(validation, provider, case, targets, source):
        assert validation['policy'] == 'required' and validation['accepted'], validation
        assert len(validation['results']) == 1, validation
        row = validation['results'][0]
        assert row['tasks'] == list(targets), row
        assert row['model_override'] == dict(provider=provider, spec=case['spec']), row
        value = row['model_resolution']
        for key, expected in case['expect'].items():
            assert value[key] == expected, (provider, key, value, expected)
        assert value['provenance']['source'] == source, value
        assert value['provenance']['worker']['returncode'] == 0, value
        assert value['provenance']['worker']['cleanup']['leader_reaped'], value
        return value

    def delayed(provider, check, case, change, *, source='bundled',
                expected=2, freshness=True):
        ready, release = barriers(provider + '-' + check)
        args = edit_args(provider, case)
        item = spawn(args, expected=expected, extra={'QT_FIVE_BARRIER': json.dumps(
            dict(mode='handoff', ready=str(ready), release=str(release)))})
        receipt = marker_wait(ready, item)
        assert receipt['pid'] == item[0].pid, receipt
        assert_valid(receipt['report'], provider, case, ids[provider], source)
        change()
        before = managed()
        release.write_text('release', encoding='ascii')
        result = finish(item)
        if expected:
            assert result['code'] == 'conflict', result
            assert managed() == before, 'stale batch changed tracker bytes/modes/mtimes'
            if freshness:
                assert result['details']['reason'] == 'model_validation_stale', result
                assert result['details']['publication'] == 'not-started', result
                assert result['details']['model_validation']['accepted'], result
        return result

    def recover(provider, case, source):
        value = run(*edit_args(provider, case))
        assert_valid(value['model_validation'], provider, case, ids[provider], source)
        for ident in ids[provider]:
            assert run('status', ident)['model_override'] == dict(provider=provider, spec=case['spec'])

    try:
        persist()
        with hook.open('x', encoding='utf-8') as stream:
            hook_owned = True
            stream.write(STARTUP)
        run('init')
        config = project / 'queuetie.toml'
        config.write_text(config.read_text(encoding='utf-8') +
            '\n[providers.discovery]\ninclude_user=false\ninclude_entry_points=false\ndirectories=["plugins"]\n',
            encoding='utf-8')
        plugins = project / 'plugins'
        plugins.mkdir(mode=0o700)
        for provider in FIRST_PARTY:
            first = len(records)
            for index, (ident, case) in enumerate(zip(ids[provider], cases[provider])):
                extra = () if index == 0 else ('--requires', ids[provider][0])
                value = run('add', ident, '--title', provider + (' primary' if index == 0 else ' dependant'),
                    *extra, '--model-provider', provider, '--model-spec', case['spec'],
                    '--model-validation', 'required')
                assert_valid(value['model_validation'], provider, case, (ident,), 'bundled')
            checked(provider, 'bundled-authoring', first, targets=list(ids[provider]))
        run('select', ids['codex'][0], '--reason', 'Concurrency qualification; local interpretation only.')
        before_plan = _scheduling(run('plan', '--next', '50'))
        before_journal = (project / 'DONE.md').read_bytes()
        before_state = (project / 'task-state.json').read_bytes()

        for provider in FIRST_PARTY:
            base, alternate = cases[provider]
            first = len(records)
            delayed(provider, 'task-conflict', base,
                lambda: run(*edit_args(provider, alternate, batch=False, policy='skip')),
                freshness=False)
            assert run('status', ids[provider][0])['model_override']['spec'] == alternate['spec']
            recover(provider, base, 'bundled')
            checked(provider, 'task-conflict', first, batch_targets=list(ids[provider]),
                    no_partial_publication=True, fresh_retry=True)

            first = len(records)
            delayed(provider, 'config-conflict', alternate, lambda: user_config.write_bytes(
                user_bytes + f'\n[providers.settings.{provider}]\nunknown_model_policy="reject"\n'.encode()))
            user_config.write_bytes(user_bytes)
            recover(provider, alternate, 'bundled')
            checked(provider, 'config-conflict', first, input='user provider settings',
                    no_partial_publication=True, fresh_retry=True)

            first = len(records)
            title = provider + ' concurrent independent title'
            delayed(provider, 'independent-writer', base,
                lambda: run('edit', ids[provider][0], '--title', title), expected=0)
            assert run('status', ids[provider][0])['title'] == title
            checked(provider, 'independent-writer', first,
                    writer_finished_before_release=True, independent_field_preserved=True)
        completed_phases.append(PHASES[0])
        persist()

        # Copy complete reviewed closures and bind explicitly. No bundled source
        # or dependency pin is modified to manufacture a hostile installation.
        shipped = package / 'provider_plugins'
        for provider in FIRST_PARTY:
            for suffix in ('.py', '.provider.json'):
                shutil.copy2(shipped / (provider + suffix), plugins)
            shutil.copytree(shipped / (provider + '_data'), plugins / (provider + '_data'))
        inventory = run('providers', 'list')
        bindings = {row['candidate']['provider_id']: row['candidate']['candidate_id']
                    for row in inventory['candidates'] if row['candidate']['source'] == 'file'
                    and row['candidate']['provider_id'] in FIRST_PARTY}
        assert set(bindings) == set(FIRST_PARTY), inventory
        config.write_text(config.read_text(encoding='utf-8') + '\n[providers.bindings]\n' +
            ''.join(provider + '=' + json.dumps(bindings[provider]) + '\n' for provider in FIRST_PARTY),
            encoding='utf-8')

        def approve(provider):
            artifact = run('providers', 'show', provider, '--candidate', bindings[provider], '--review')['artifact']
            run('providers', 'approve', provider, '--candidate', bindings[provider],
                '--fingerprint', artifact['fingerprint'])
            return artifact

        for provider in FIRST_PARTY:
            approve(provider)
        for provider in FIRST_PARTY:
            base, alternate = cases[provider]
            source = plugins / (provider + '.py')
            original = source.read_bytes()
            resource = plugins / (provider + '_data/capabilities.json')
            resource_bytes = resource.read_bytes()

            first = len(records)
            delayed(provider, 'code-conflict', alternate,
                lambda: source.write_bytes(original + b'\n# replaced after successful interpretation\n'), source='file')
            source.write_bytes(original)
            approve(provider)
            recover(provider, alternate, 'file')
            checked(provider, 'code-conflict', first, no_partial_publication=True,
                    fresh_retry=True, changed_artifact=str(source))

            first = len(records)
            delayed(provider, 'resource-conflict', base,
                lambda: resource.write_bytes(b'{"changed_after_validation":true}\n'), source='file')
            resource.write_bytes(resource_bytes)
            approve(provider)
            recover(provider, base, 'file')
            checked(provider, 'resource-conflict', first, no_partial_publication=True,
                    fresh_retry=True, changed_artifact=str(resource))

            first = len(records)
            delayed(provider, 'trust-conflict', alternate,
                lambda: run('providers', 'revoke', provider, '--candidate', bindings[provider]), source='file')
            approve(provider)
            recover(provider, alternate, 'file')
            checked(provider, 'trust-conflict', first, no_partial_publication=True,
                    fresh_retry=True, revoked_candidate=bindings[provider])

            first = len(records)
            ready, release = barriers(provider + '-worker')
            observer = ('\n_TEST_LOCK=' + repr(str(project / '.task-state.lock')) +
                        '\n_TEST_READY=' + repr(str(ready)) +
                        '\n_TEST_RELEASE=' + repr(str(release)) + '\n' + WORKER_OBSERVER)
            source.write_bytes(original + observer.encode('utf-8'))
            approve(provider)
            item = spawn(edit_args(provider, base))
            receipt = marker_wait(ready, item)
            assert receipt['provider'] == provider and receipt['raw_spec'] == base['spec'], receipt
            assert receipt['lock_free'] is True and receipt['pid'] != item[0].pid, receipt
            title = provider + ' writer while the real provider worker waits'
            run('edit', ids[provider][0], '--title', title)
            release.write_text('release', encoding='ascii')
            result = finish(item)
            assert_valid(result['model_validation'], provider, base, ids[provider], 'file')
            assert run('status', ids[provider][0])['title'] == title
            source.write_bytes(original)
            approve(provider)
            checked(provider, 'worker-lock-free', first, worker_receipt=receipt,
                    worker_command_index=item[1],
                    writer_finished_before_release=True, independent_field_preserved=True)
        completed_phases.append(PHASES[1])
        persist()

        # TASKS is replaced as a complete batch before TODO. A reader which
        # demonstrably contends with that writer must report the final coherent
        # generation, including real interpretations of all five providers.
        for provider in FIRST_PARTY:
            first = len(records)
            _, alternate = cases[provider]
            ready, release = barriers(provider + '-publication')
            read_ready, read_release = barriers(provider + '-reader')
            old_tasks = (project / 'TASKS.md').read_bytes()
            old_todo = (project / 'TODO.md').read_bytes()
            writer = spawn(edit_args(provider, alternate), extra={'QT_FIVE_BARRIER': json.dumps(
                dict(mode='write', ready=str(ready), release=str(release)))})
            written = marker_wait(ready, writer)
            assert written['path'] == str(project / 'TASKS.md'), written
            assert (project / 'TASKS.md').read_bytes() != old_tasks
            assert (project / 'TODO.md').read_bytes() == old_todo
            reader = spawn(('status', '--all', '--sort', 'id', '--resolve-model'),
                extra={'QT_FIVE_BARRIER': json.dumps(dict(mode='reader',
                    ready=str(read_ready), release=str(read_release)))})
            read = marker_wait(read_ready, reader)
            assert read['contended'] is True and reader[0].poll() is None, read
            release.write_text('release', encoding='ascii')
            result = finish(writer)
            assert_valid(result['model_validation'], provider, alternate, ids[provider], 'file')
            inventory = finish(reader)
            assert inventory['matched'] == 10 and inventory['displayed'] == 10, inventory
            rows = {row['task']: row for row in inventory['items']}
            for peer in FIRST_PARTY:
                for ident in ids[peer]:
                    row = rows[ident]
                    assert row['model_resolution']['status'] == 'valid', row
                    assert row['model_resolution']['description']['raw_spec'] == row['model_override']['spec'], row
                    assert row['model_override']['provider'] == peer, row
            for ident in ids[provider]:
                assert rows[ident]['model_override'] == dict(provider=provider, spec=alternate['spec'])
            run('check', '--generated', '--strict-evidence')
            checked(provider, 'coherent-reader', first, writer_receipt=written,
                    reader_receipt=read, writer_command_index=writer[1],
                    reader_command_index=reader[1], all_providers_resolved=True)
        completed_phases.append(PHASES[2])

        assert _scheduling(run('plan', '--next', '50')) == before_plan, 'model work changed scheduling'
        assert (project / 'DONE.md').read_bytes() == before_journal, 'model work rewrote the journal'
        assert (project / 'task-state.json').read_bytes() == before_state, 'model work changed selection/state semantics'
        run('check', '--generated', '--strict-evidence', '--models', '--strict-models')
        for name in ('TASKS.md', 'TODO.md', 'DONE.md', 'task-state.json'):
            assert 'model_resolution' not in (project / name).read_text(encoding='utf-8'), name
        assert _source_manifest(package) == source_before, 'shipped provider source changed'
        completed_phases.append(PHASES[3])
        report.update(passed=True, source_preserved=True, scheduling_unchanged=True,
                      journal_unchanged=True, state_unchanged=True, no_persisted_resolution=True)
        persist()
        assert scenario_passed(report), 'incomplete five-provider concurrency coverage'
        return report
    except BaseException as error:
        report.update(passed=False, failure=repr(error))
        persist()
        raise
    finally:
        # The provider manager owns workers in their own process groups. Release
        # local observations, then interrupt the isolated CLI group so its real
        # worker teardown runs; kill the CLI group only if graceful cleanup stalls.
        try:
            for release in release_paths:
                release.touch(exist_ok=True)
            for item in active[:]:
                process, index, _ = item
                if process.poll() is None:
                    try:
                        os.killpg(process.pid, signal.SIGINT)
                    except ProcessLookupError:
                        pass
                try:
                    out, err = process.communicate(timeout=10)
                except subprocess.TimeoutExpired:
                    try:
                        os.killpg(process.pid, signal.SIGKILL)
                    except ProcessLookupError:
                        pass
                    out, err = process.communicate(timeout=10)
                records[index].update(exit_code=process.returncode, finished=True,
                                      stdout=out.decode('utf-8'), stderr=err.decode('utf-8'))
        except BaseException as error:
            report.update(passed=False, cleanup_failure=repr(error))
            raise
        finally:
            if hook_owned:
                hook.unlink(missing_ok=True)
            persist()
