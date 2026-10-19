"""28.05: the same maintained example and writer races in the chosen interpreter.

Only test fault/barrier instrumentation uses private modules. The example itself
uses queuetie.api exclusively. Installed children never add a package source path.
"""
from contextlib import contextmanager
import importlib.abc
import importlib.util
import json
import multiprocessing
from pathlib import Path
import runpy
import subprocess
import sys
from unittest import mock


BLOCKED = ('queuetie.provider_discovery', 'queuetie.provider_resolution',
           'queuetie.provider_worker', 'queuetie.providers', 'textual', 'rich', 'PySide6')


def guard():
    class NoOptionalImports(importlib.abc.MetaPathFinder):
        def find_spec(self, fullname, path=None, target=None):
            if any(fullname == name or fullname.startswith(name+'.') for name in BLOCKED):
                raise AssertionError('optional import attempted: '+fullname)
    assert not any(name in sys.modules for name in BLOCKED)
    sys.meta_path.insert(0, NoOptionalImports())
    try:
        __import__('queuetie.provider_discovery')
    except AssertionError as error:
        assert str(error).startswith('optional import attempted:')
    else:
        raise AssertionError('import tripwire did not fire')


def writer(root, request, revision, pipe):
    guard()
    from queuetie.api import Project
    from queuetie.storage import state_lock
    @contextmanager
    def paused_lock(root):
        pipe.send('before-lock')
        assert pipe.poll(30) and pipe.recv() == 'continue'
        with state_lock(root) as held:
            yield held
    try:
        with mock.patch('queuetie.storage.state_lock', side_effect=paused_lock):
            result = Project(Path(root)).apply(request, expected_revision=revision)
        pipe.send(dict(ok=True, data=result.data))
    except BaseException as error:
        pipe.send(dict(ok=False, type=type(error).__name__, reason=getattr(error,'reason',None),
                       publication=getattr(error,'publication',None), message=str(error)))
    finally:
        pipe.close()


@contextmanager
def waiting_writer(root, request, revision):
    context = multiprocessing.get_context('spawn')
    pipe, child = context.Pipe()
    process = context.Process(target=writer, args=(str(root), request, revision, child))
    process.start()
    child.close()
    try:
        assert pipe.poll(30) and pipe.recv() == 'before-lock', 'writer did not reach admission barrier'
        yield pipe
    finally:
        process.join(30)
        if process.is_alive():
            process.terminate()
            process.join(5)
        pipe.close()
        assert process.exitcode == 0, ('writer failed or timed out', process.exitcode)


def resume(pipe):
    pipe.send('continue')
    assert pipe.poll(30), 'writer did not return'
    return pipe.recv()


def tracked_files(root):
    return {p.name:p.read_bytes() for p in root.iterdir() if p.is_file() and not p.name.endswith('.lock')}


def exercise(directory):
    guard()
    import queuetie.api as api
    from queuetie.api import ApiError, Project
    from queuetie.storage import atomic_write
    directory = Path(directory).resolve()
    directory.mkdir(parents=True)
    example_path = Path(__file__).resolve().parents[1] / 'docs/examples/python_bulk.py'
    spec = importlib.util.spec_from_file_location('maintained_example', example_path)
    example = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(example)
    commands = []

    def cli(project, *args, expected=0):
        process = subprocess.run([sys.executable, '-B', str(Path(__file__).resolve()), '--cli',
                                  '--root', project.root, *args, '--json'], cwd=directory,
                                 capture_output=True, text=True, encoding='utf-8', timeout=60)
        commands.append(dict(arguments=list(args), exit_code=process.returncode))
        assert process.returncode == expected, (args, process.stdout, process.stderr)
        assert not (process.stderr if expected == 0 else process.stdout)
        envelope = json.loads(process.stdout if expected == 0 else process.stderr)
        assert envelope['ok'] == (expected == 0), envelope
        return envelope['data' if expected == 0 else 'error']

    def parity(project):
        captured = project.capture()
        for kind, ident in (('milestone','red'), ('release','v1')):
            called = getattr(captured, kind+'_status')(ident, labels=['visible'], limit=1).data
            assert cli(project, 'status', '--'+kind, ident, '--label', 'visible', '--limit', '1') == called
        assert cli(project, 'status', '--delivery') == captured.delivery_status().data

    project = example.initialize(directory / 'delivery café')
    parity(project)
    maintained = example.execute(project)
    parity(project)
    assert project.capture().status('01.02').data['metadata']['requires'] == ['09.01']
    assert project.capture().prerequisite('sequence:base:implementation').data['targets'] == ['01.01']

    def fresh(name):
        project = Project(directory / name)
        project.command('initialize')
        project.command('add_task', dict(ident='01.01', title='Keep source'))
        return project

    def proposal(key):
        return dict(schema_version=1, request_id=key, operations=[
            dict(kind='create', ref='new', title='Allocated once'),
            dict(kind='edit', target='01.01', changes={'priority':7})])

    concurrent = fresh('concurrent')
    request = proposal('writer:stale')
    preview = concurrent.preview(request)
    with waiting_writer(concurrent.root, request, preview.revision) as pipe:
        cli(concurrent, 'edit', '01.01', '--description', 'A real cooperating CLI edit.')
        saved = tracked_files(Path(concurrent.root))
        result = resume(pipe)
    assert not result['ok'] and result['reason'] == 'stale_revision', result
    assert result['publication'] == 'not-started' and tracked_files(Path(concurrent.root)) == saved

    request = proposal('writer:same')
    preview = concurrent.preview(request)
    with waiting_writer(concurrent.root, request, preview.revision) as pipe:
        first = concurrent.apply(request, expected_revision=preview.revision)
        saved = tracked_files(Path(concurrent.root))
        result = resume(pipe)
    assert result['ok'] and result['data']['already_applied'], result
    assert result['data']['operation_id'] == first.data['operation_id']
    assert result['data']['created_ids'] == first.created_ids == {'new':'01.02'}
    assert tracked_files(Path(concurrent.root)) == saved
    concurrent.capture().check(generated=True, strict_evidence=True)

    recovered = []
    for mode in ('exact-retry', 'competing-cli-sync', 'sync-then-edit'):
        project = fresh(mode)
        request = proposal('recovery:'+mode)
        preview = project.preview(request)
        journal = (Path(project.root)/'DONE.md').read_bytes()
        def interrupt(path, text):
            atomic_write(path, text)
            if path.name == 'TASKS.md':
                raise OSError('test interruption after authoritative catalogue replace')
        try:
            with mock.patch('queuetie.operations.atomic_write', side_effect=interrupt):
                project.apply(request, expected_revision=preview.revision)
        except ApiError as error:
            assert error.code == 'io_error' and error.publication == 'authoritative'
        else:
            raise AssertionError('interruption did not fire')
        event = json.loads((Path(project.root)/'task-state.json').read_text(encoding='utf-8'))['pending_transfer']['event']
        try:
            project.capture()
        except ApiError as error:
            assert error.code == 'recovery_pending'
        else:
            raise AssertionError('capture accepted pending generation')
        assert cli(project, 'status', expected=2)['code'] == 'recovery_pending'
        if mode == 'exact-retry':
            result = project.apply(request, expected_revision=preview.revision).data
            assert result['recovered']
        else:
            with waiting_writer(project.root, request, preview.revision) as pipe:
                cli(project, 'sync')
                if mode == 'sync-then-edit':
                    cli(project, 'edit', '01.01', '--description', 'Keep the edit after recovery.')
                saved = tracked_files(Path(project.root))
                outcome = resume(pipe)
            assert tracked_files(Path(project.root)) == saved
            if mode == 'sync-then-edit':
                assert not outcome['ok'] and outcome['reason'] == 'stale_retry', outcome
            else:
                assert outcome['ok'], outcome
                result = outcome['data']
                assert result['already_applied']
        if mode != 'sync-then-edit':
            assert result['operation_id'] == event['operation_id'] and result['created_ids'] == {'new':'01.02'}
            assert project.apply(request, expected_revision=preview.revision).already_applied
        state = json.loads((Path(project.root)/'task-state.json').read_text(encoding='utf-8'))
        assert not state['pending_transfer'] and len(state['sequence_transfers']) == 1
        assert (Path(project.root)/'DONE.md').read_bytes() == journal
        project.capture().check(generated=True, strict_evidence=True)
        recovered.append(mode)

    origins = {name:module.__file__ for name,module in sorted(sys.modules.items())
               if name.startswith('queuetie') and getattr(module,'__file__',None)}
    assert not any(name in sys.modules for name in BLOCKED)
    return dict(passed=True, python=sys.version, executable=sys.executable, api_version=api.API_VERSION,
                api_origin=api.__file__, origins=origins, example=str(example_path),
                example_phases=maintained['phases'], created_ids=maintained['created_ids'],
                cli_commands=commands, concurrent=['stale-cli-writer','identical-python-writer'],
                recovery=recovered, optional_import_guard=list(BLOCKED))


def run_scenario(python, directory, *, env, scenario=None):
    scenario = Path(scenario or __file__).resolve()
    result = subprocess.run([str(python), '-B', str(scenario), str(directory)],
                            cwd=Path(directory).parent, env=env, text=True, encoding='utf-8',
                            capture_output=True, timeout=180)
    assert result.returncode == 0, result.stdout + result.stderr
    assert not result.stderr, result.stderr
    return json.loads(result.stdout)


if __name__ == '__main__':
    if sys.argv[1:2] == ['--cli']:
        guard()
        sys.argv = ['queuetie', *sys.argv[2:]]
        runpy.run_module('queuetie', run_name='__main__')
    else:
        print(json.dumps(exercise(sys.argv[1]), ensure_ascii=True))
