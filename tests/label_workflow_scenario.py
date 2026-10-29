"""29.03 connected example and real writers in source or installed Python.

Private instrumentation only coordinates writers or interrupts native storage;
the maintained example uses public queuetie.api and authored configuration.
"""
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
from unittest import mock

from python_bulk_scenario import guard, waiting_writer, resume


def files(root):
    return {p.relative_to(root).as_posix():(p.read_bytes(),p.stat().st_mtime_ns,p.stat().st_mode&0o777)
            for p in root.rglob('*') if p.is_file() and not p.name.endswith('.lock')}


def exercise(directory):
    guard()
    import queuetie.api as api
    from queuetie.api import ApiError
    from queuetie.storage import atomic_write
    directory=Path(directory).resolve();directory.mkdir(parents=True)
    example_path=Path(__file__).resolve().parents[1]/'docs/examples/label_workflows.py'
    spec=importlib.util.spec_from_file_location('maintained_labels',example_path)
    example=importlib.util.module_from_spec(spec);spec.loader.exec_module(example)
    project=example.initialize(directory/'review café');root=Path(project.root)
    journal=(root/'DONE.md').read_bytes()
    initial=project.capture()
    histories={i:initial.status(i,history=True).data['history'] for i in ('01.01','01.03','05.01')}
    order=initial.sequence_status('build').data['items']
    ownership=initial.milestone_status().data['ownership']
    graph={i:initial.status(i).data['dependencies'] for i in
           ('09.01','01.01','01.02','01.03','G42.1','G43.1','G44.1','03.01')}
    commands=[]
    def cli(*args,expected=0):
        process=subprocess.run([sys.executable,'-B',str(Path(__file__).with_name('python_bulk_scenario.py')),
            '--cli','--root',project.root,*args,'--json'],cwd=directory,capture_output=True,
            text=True,encoding='utf-8',timeout=60)
        commands.append(dict(arguments=list(args),exit_code=process.returncode))
        assert process.returncode==expected,(args,process.stdout,process.stderr)
        assert not (process.stderr if expected==0 else process.stdout)
        envelope=json.loads(process.stdout if expected==0 else process.stderr)
        assert envelope['ok']==(expected==0)
        return envelope['data' if expected==0 else 'error']

    saved=files(root)
    cli('edit','01.01','--labels','kept','obsolete')
    assert files(root)==saved
    native=cli('edit','01.01','--add-labels','review','--remove-labels','obsolete','--dry-run')
    called=project.command('edit_task',dict(ident='01.01',
        changes=dict(add_labels=['review'],remove_labels=['obsolete'])),dry_run=True)
    # 45.03: the CLI preview names the reviewed generation that the API reports as its revision.
    assert native.pop('generation_revision')==called.revision
    assert native==called.data and files(root)==saved
    cli('edit','01.01','--add-labels','review','--remove-labels','obsolete')
    assert cli('status','01.01')['labels']==['kept','review']
    maintained=example.execute(project)
    assert maintained['passed'] and maintained['acceptance_pending']

    def parity():
        snapshot=project.capture();saved=files(root)
        for mode in ('any','all'):
            operands=['--label','review','--label','kept','--label-mode',mode]
            assert cli('status',*operands)==snapshot.inventory(labels=['review','kept'],label_mode=mode).data
            for kind,ident in (('milestone','delivery'),('release','v1')):
                report=getattr(snapshot,kind+'_status')(ident,labels=['review','kept'],label_mode=mode,limit=1).data
                assert cli('status','--'+kind,ident,*operands,'--limit','1')==report
                assert any(b['task']=='09.01' and b['outside_filter'] and b['outside_scope'] for b in report['blockers'])
        assert cli('status','--label','review','--label','kept')==snapshot.inventory(labels=['review','kept']).data
        for scope in ('all','live','archived'):
            report=snapshot.label_status(scope=scope,limit=1,offset=1).data
            assert cli('status','--labels','--label-scope',scope,'--limit','1','--offset','1')==report
        assert cli('status','--labels','--disposition','unplanned')==snapshot.label_status(dispositions=['unplanned']).data
        text=(root/'views/Labels.md').read_text(encoding='utf-8')
        assert json.loads(text.split('```json\n',1)[1].split('\n```',1)[0])==snapshot.label_status(scope='all').data
        assert files(root)==saved
    parity()

    request=dict(schema_version=1,request_id='labels:concurrent',operations=[
        dict(kind='edit',target='01.01',changes=dict(add_labels=['race']))])
    preview=project.preview(request)
    with waiting_writer(project.root,request,preview.revision) as pipe:
        cli('edit','01.01','--add-labels','concurrent')
        saved=files(root);outcome=resume(pipe)
    assert not outcome['ok'] and outcome['reason']=='stale_revision' and outcome['publication']=='not-started',outcome
    assert files(root)==saved
    fresh=project.preview(request);project.apply(request,expected_revision=fresh.revision)
    assert project.capture().status('01.01').data['labels']==['bulk','concurrent','kept','race','review']

    request=dict(schema_version=1,request_id='labels:identical',operations=[
        dict(kind='edit',target='01.02',changes=dict(add_labels=['identical']))])
    preview=project.preview(request)
    with waiting_writer(project.root,request,preview.revision) as pipe:
        applied=project.apply(request,expected_revision=preview.revision)
        saved=files(root);outcome=resume(pipe)
    assert outcome['ok'] and outcome['data']['already_applied'],outcome
    assert outcome['data']['operation_id']==applied.data['operation_id'] and files(root)==saved

    request=dict(schema_version=1,request_id='labels:recover',operations=[
        dict(kind='edit',target='01.03',changes=dict(add_labels=['recovered'])),
        dict(kind='edit',target='03.01',changes=dict(add_labels=['bulk-view']))])
    preview=project.preview(request)
    def interrupt(path,text):
        atomic_write(path,text)
        if path.name=='TASKS.md':raise OSError('label workflow interruption after catalogue replacement')
    try:
        with mock.patch('queuetie.operations.atomic_write',side_effect=interrupt):
            project.apply(request,expected_revision=preview.revision)
    except ApiError as error:
        assert error.code=='io_error' and error.publication=='authoritative'
    else:raise AssertionError('native interruption did not fire')
    event=json.loads((root/'task-state.json').read_text())['pending_transfer']['event']
    assert cli('status',expected=2)['code']=='recovery_pending'
    cli('sync')
    saved=files(root);retry=project.apply(request,expected_revision=preview.revision)
    assert retry.already_applied and retry.data['operation_id']==event['operation_id'] and files(root)==saved
    assert '## recovered' in (root/'views/Labels.md').read_text()
    parity()
    final=project.capture()
    assert (root/'DONE.md').read_bytes()==journal
    assert final.sequence_status('build').data['items']==order
    assert final.milestone_status().data['ownership']==ownership
    for ident,history in histories.items():assert final.status(ident,history=True).data['history']==history
    for ident,dependencies in graph.items():assert final.status(ident).data['dependencies']==dependencies
    assert final.status('03.01').data['disposition']=='unplanned'
    assert final.milestone_status('review').data['implementation_finished_acceptance_pending']
    assert not final.status('G43.1').data['complete']
    assert cli('check','--generated','--strict-evidence')['result']=='ok'
    final.check(generated=True,strict_evidence=True)
    origins={name:module.__file__ for name,module in sorted(sys.modules.items())
             if name.startswith('queuetie') and getattr(module,'__file__',None)}
    return dict(passed=True,python=sys.version,executable=sys.executable,api_origin=api.__file__,origins=origins,
        example=str(example_path),example_result=maintained,commands=commands,
        phases=['documented-cli-and-public-api-example','all-any-discovery-and-delivery-parity',
                'cooperating-stale-cli-writer','identical-python-writer','native-bulk-and-generated-view-recovery',
                'completed-history-planning-ownership-order-and-pending-acceptance'])


def run_scenario(python,directory,*,env,scenario=None):
    result=subprocess.run([str(python),'-B',str(scenario or Path(__file__).resolve()),str(directory)],
        cwd=Path(directory).parent,env=env,capture_output=True,text=True,encoding='utf-8',timeout=180)
    assert result.returncode==0,result.stdout+result.stderr
    assert not result.stderr,result.stderr
    return json.loads(result.stdout)


if __name__=='__main__':print(json.dumps(exercise(sys.argv[1]),ensure_ascii=True))
