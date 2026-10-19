"""30.03: one source/installed scenario; private imports only instrument writers."""
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
from unittest import mock

from python_bulk_scenario import BLOCKED, guard, waiting_writer, resume


def files(root):
    return {p.relative_to(root).as_posix():(p.read_bytes(),p.stat().st_mtime_ns,p.stat().st_mode & 0o777)
            for p in root.rglob('*') if p.is_file() and not p.name.endswith('.lock')}


def exercise(directory):
    guard()
    import queuetie.api as api
    from queuetie.api import ApiError
    from queuetie.storage import atomic_write
    directory = Path(directory).resolve()
    directory.mkdir(parents=True)
    example_path = Path(__file__).resolve().parents[1]/'docs/examples/sequence_size.py'
    spec = importlib.util.spec_from_file_location('size_example', example_path)
    example = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(example)
    project = example.initialize(directory/'ordered café')
    root = Path(project.root)
    original = (root/'queuetie.toml').read_text(encoding='utf-8')
    maintained = example.execute(project)
    journal = (root/'DONE.md').read_bytes()
    commands = []

    def cli(*args, expected=0, human=False):
        process = subprocess.run([sys.executable,'-B',str(Path(__file__).with_name('python_bulk_scenario.py')),
            '--cli','--root',project.root,*args,*([] if human else ['--json'])],cwd=directory,
            capture_output=True,text=True,encoding='utf-8',timeout=60)
        commands.append(dict(arguments=list(args),exit_code=process.returncode,human=human))
        assert process.returncode == expected, (args,process.stdout,process.stderr)
        assert not (process.stderr if expected==0 else process.stdout)
        if human:
            return process.stdout
        result = json.loads(process.stdout if expected==0 else process.stderr)
        assert result['ok'] == (expected==0)
        return result['data' if expected==0 else 'error']

    saved = files(root)
    captured = project.capture()
    assert cli('status','--sequence','steps') == captured.sequence_status('steps').data
    assert cli('status','--release','v1') == captured.release_status('v1').data
    assert cli('check','--generated','--strict-evidence') == captured.check(generated=True,strict_evidence=True).data
    assert 'unfinished' in cli('status','--sequence','steps',human=True)
    assert files(root) == saved
    assert not captured.status('01.02').data['prerequisite_ready']

    rejected = example.refuse(project, lambda: project.command('add_task',dict(title='Refused',in_sequence='steps')))
    assert cli('add','--title','Refused','--in-sequence','steps',expected=2)['details']['sequence_size'] == rejected
    assert files(root) == saved
    move = dict(targets=['01.04'],source={'01.04':None},destination='steps',position=2,
                reason='Explicit incoming placement',request_id='qualification:size-move')
    review = project.command('move_tasks',dict(request=move),dry_run=True).data
    request_file = directory/'move.json'
    request_file.write_text(json.dumps(move),encoding='utf-8')
    assert cli('move','--request-file',str(request_file),'--dry-run') == review
    assert not review['can_apply']
    assert cli('move','--request-file',str(request_file),expected=2)['details']['reason'] == 'sequence_size_exceeded'
    args = ('disposition','02.01','--to','planned','--reason','Explicit incoming placement',
            '--in-sequence','steps','--at-end','--request-id','qualification:size-plan')
    planning = project.command('disposition_tasks',dict(targets=['02.01'],disposition='planned',
        reason='Explicit incoming placement',in_sequence='steps',at_end=True,request_id='qualification:size-plan'),dry_run=True)
    assert cli(*args,'--dry-run') == planning.data and not planning.data['can_apply']
    assert cli(*args,expected=2)['details']['reason'] == 'sequence_size_exceeded'
    assert files(root) == saved

    example.configure(project,original,1,mode='warn')
    edit = dict(operation='edit',ident='steps',items=['01.01','01.02','01.04','G41.1'])
    preview = project.command('change_sequence',edit,dry_run=True).data
    cli_args = ('edit','--sequence','steps','--items',*edit['items'])
    assert cli(*cli_args,'--dry-run')['sequence_size'] == preview['sequence_size']
    applied = cli(*cli_args)
    assert applied['sequence_size'] == preview['sequence_size'] and applied['warnings'] == preview['warnings']
    assert 'maximum 1' in cli('edit','01.03','--description','Keep independent classification.',human=True)

    # Real separate writer, paused immediately before admission: configuration is bound.
    request = dict(schema_version=1,request_id='qualification:size-stale',operations=[
        dict(kind='edit',target='01.03',changes=dict(priority=7))])
    preview = project.preview(request)
    with waiting_writer(root,request,preview.revision) as pipe:
        example.configure(project,original,2,mode='warn')
        saved = files(root)
        result = resume(pipe)
    assert not result['ok'] and result['reason']=='stale_revision' and result['publication']=='not-started', result
    assert files(root)==saved

    # Actual interrupted bulk growth, refused changed recovery inputs, then CLI sync.
    request = dict(schema_version=1,request_id='qualification:size-recover',operations=[
        dict(kind='create',ref='new',title='Allocate once'),
        dict(kind='sequence',operation='edit',id='steps',
             fields=dict(items=['01.01','01.02','01.04','$new','G41.1']))])
    preview = project.preview(request)
    assert preview.can_apply and preview.data['warnings']
    bound_config = (root/'queuetie.toml').read_bytes()
    def interrupted(path,text):
        atomic_write(path,text)
        if path.name=='TASKS.md':
            raise OSError('qualification after authoritative catalogue replacement')
    try:
        with mock.patch('queuetie.operations.atomic_write',side_effect=interrupted):
            project.apply(request,expected_revision=preview.revision)
    except ApiError as error:
        assert error.code=='io_error' and error.publication=='authoritative'
    else:
        raise AssertionError('interruption did not fire')
    assert cli('status',expected=2)['code']=='recovery_pending'
    example.configure(project,original,1,mode='enforce')
    saved = files(root)
    conflict = cli('sync',expected=2)
    assert conflict['code']=='conflict' and 'changed' in conflict['message']
    assert files(root)==saved
    (root/'queuetie.toml').write_bytes(bound_config)
    assert cli('sync')['warnings']
    saved = files(root)
    result = project.apply(request,expected_revision=preview.revision)
    assert result.already_applied and result.created_ids==preview.created_ids and result.data['warnings']
    assert files(root)==saved
    state = json.loads((root/'task-state.json').read_text(encoding='utf-8'))
    assert not state['pending_transfer']
    assert sum(e['operation_id']==result.data['operation_id'] for e in state['sequence_transfers'])==1
    final = project.capture()
    assert final.sequence_status('steps').data['items'] == ['01.01','01.02','01.04',preview.created_ids['new'],'G41.1']
    assert final.status('01.02').data['metadata']['requires']==['09.01']
    assert not final.status('01.02').data['prerequisite_ready']
    assert final.status('02.01').data['disposition']=='unplanned'
    assert not final.status('G43.1').data['complete']
    assert (root/'DONE.md').read_bytes()==journal
    assert cli('check','--generated','--strict-evidence')['result']=='ok'
    origins = {name:module.__file__ for name,module in sorted(sys.modules.items())
               if name.startswith('queuetie') and getattr(module,'__file__',None)}
    assert not any(name in sys.modules for name in BLOCKED)
    return dict(passed=True,python=sys.version,executable=sys.executable,api_version=api.API_VERSION,
        origins=origins,example=str(example_path),example_result=maintained,cli_commands=commands,
        created_ids=result.created_ids,optional_import_guard=list(BLOCKED),
        phases=['maintained-example','cli-python-reads-and-refusals','cli-warning-publication',
                'real-stale-configuration-writer','bound-recovery-and-exact-retry'])


def run_scenario(python,directory,*,env,scenario=None):
    result = subprocess.run([str(python),'-B',str(Path(scenario or __file__).resolve()),str(directory)],
        cwd=Path(directory).parent,env=env,text=True,encoding='utf-8',capture_output=True,timeout=180)
    assert result.returncode==0, result.stdout+result.stderr
    assert not result.stderr, result.stderr
    return json.loads(result.stdout)


if __name__=='__main__':
    print(json.dumps(exercise(sys.argv[1]),ensure_ascii=True))
