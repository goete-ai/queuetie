"""29.01 public CLI/Python parity, shared by source and installed qualification."""
import json
from pathlib import Path
import subprocess
import sys

from python_bulk_scenario import guard


def files(root):
    return {p.name:(p.read_bytes(),p.stat().st_mtime_ns) for p in root.iterdir()
            if p.is_file() and not p.name.endswith('.lock')}


def exercise(root):
    guard()
    import queuetie.api as api
    from queuetie.api import ApiError, Project
    root=Path(root).resolve();project=Project(root);project.command('initialize')
    commands=[]
    def cli(*args,expected=0):
        result=subprocess.run([sys.executable,'-B',str(Path(__file__).with_name('python_bulk_scenario.py')),
            '--cli','--root',str(root),*args,'--json'],cwd=root.parent,capture_output=True,
            text=True,encoding='utf-8',timeout=30)
        commands.append(dict(arguments=list(args),exit_code=result.returncode))
        assert result.returncode==expected,(args,result.stdout,result.stderr)
        assert not (result.stderr if expected==0 else result.stdout)
        return json.loads(result.stdout if expected==0 else result.stderr)['data' if expected==0 else 'error']
    for ident,labels in (('01.01',['kept','old']),('01.02',['other','old']),('01.03',[]),('G42.1',[])):
        project.command('add_task',dict(ident=ident,title=ident,labels=labels,
                                      aliases=['first'] if ident=='01.01' else []))
    project.command('change_sequence',dict(operation='add',ident='order',title='Real order',items=['01.01','01.02']))
    project.command('change_milestone',dict(operation='add',ident='scope',title='Scope',
        items=['01.01','01.02','01.03'],gate='G42.1',convert_gate=True,ownership='required'))
    for ident in ('01.01','01.02','01.03','G42.1'):
        project.command('done_task',dict(ident=ident,message='Preserved actual claim '+ident))
    project.command('add_task',dict(ident='03.01',title='Off plan',disposition='unplanned',labels=['off-plan']))
    initial=project.capture();journal=(root/'DONE.md').read_bytes()
    histories={i:initial.status(i,history=True).data['history'] for i in ('01.01','01.02','01.03','G42.1')}
    accepted=initial.milestone_status('scope').data['acceptance']
    assert accepted['accepted']

    def paired(changes,*args,through_cli):
        saved=files(root)
        native=cli('edit','first','--also','01.02',*args,'--dry-run')
        preview=project.command('edit_task',dict(ident='first',also=['01.02'],changes=changes),dry_run=True)
        # 45.03: the CLI preview names the reviewed generation that the API reports as its revision.
        assert native.pop('generation_revision')==preview.revision
        assert preview.data==native and files(root)==saved
        if through_cli:cli('edit','first','--also','01.02',*args)
        else:project.command('edit_task',dict(ident='first',also=['01.02'],changes=changes),expected_revision=preview.revision)
        for ident in ('01.01','01.02'):
            assert cli('status',ident)==project.capture().status(ident).data
        return native

    added=paired(dict(add_labels=[' CAFÉ ','Cafe\u0301'],remove_labels=['OLD']),
                 '--add-labels',' CAFÉ ','Cafe\u0301','--remove-labels','OLD',through_cli=True)
    assert added['fields']['01.01']['labels']==dict(before=['kept','old'],after=['café','kept'])
    assert added['fields']['01.02']['labels']==dict(before=['old','other'],after=['café','other'])
    assert added['dependencies']==dict(added=[],removed=[]) and not added['eligibility_changes']
    paired(dict(add_labels=['review'],remove_labels=['café']),
           '--add-labels','review','--remove-labels','café',through_cli=False)
    before=files(root)
    cli('edit','first','--add-labels','REVIEW','--remove-labels','absent')
    project.command('edit_task',dict(ident='first',changes=dict(add_labels=[],remove_labels=[])))
    assert files(root)==before
    for args in (('--labels','--add-labels'),('--add-labels','BUG','--remove-labels','bug')):
        assert cli('edit','first',*args,expected=2)['code']=='invalid_arguments'
    try:project.command('edit_task',dict(ident='first',also=['99.99'],changes=dict(add_labels=['no-subset'])))
    except ApiError:pass
    else:raise AssertionError('invalid target accepted')
    assert files(root)==before

    request=dict(schema_version=1,request_id='labels:mixed',operations=[
        dict(kind='edit',target='first',changes=dict(add_labels=['bulk'],remove_labels=['review'])),
        dict(kind='edit',target='01.02',changes=dict(add_labels=['different'])),
        dict(kind='edit',target='G42.1',changes=dict(add_labels=['accepted'])),
        dict(kind='edit',target='03.01',changes=dict(add_labels=['classified']))])
    preview=project.preview(request);assert preview.can_apply and not any(preview.required_actions.values())
    applied=project.apply(request,expected_revision=preview.revision)
    saved=files(root);again=project.apply(request,expected_revision=preview.revision)
    assert again.already_applied and applied.data['operation_id']==again.data['operation_id'] and files(root)==saved
    assert cli('status','01.01')['labels']==['bulk','kept']
    assert cli('status','01.02')['labels']==['different','other','review']

    request=dict(schema_version=1,request_id='labels:stale',operations=[
        dict(kind='edit',target='first',changes=dict(add_labels=['fresh'],remove_labels=['bulk']))])
    old=project.preview(request)
    cli('edit','first','--add-labels','concurrent')
    saved=files(root)
    try:project.apply(request,expected_revision=old.revision)
    except ApiError as error:assert error.reason=='stale_revision' and error.publication=='not-started'
    else:raise AssertionError('stale preview accepted')
    assert files(root)==saved
    fresh=project.preview(request);project.apply(request,expected_revision=fresh.revision)
    assert cli('status','01.01')['labels']==['concurrent','fresh','kept']
    final=project.capture()
    assert final.milestone_status('scope').data['acceptance']==accepted
    assert final.milestone_status().data['ownership']==initial.milestone_status().data['ownership']
    # Sequence member reports include labels; compare the execution membership,
    # while the per-task dependency assertions below protect the actual graph.
    assert final.sequence_status('order').data['items']==initial.sequence_status('order').data['items']
    assert final.status('03.01').data['disposition']=='unplanned'
    for ident,history in histories.items():
        assert final.status(ident,history=True).data['history']==history
        assert final.status(ident).data['dependencies']==initial.status(ident).data['dependencies']
    assert (root/'DONE.md').read_bytes()==journal
    assert cli('check','--generated','--strict-evidence')['result']=='ok'
    final.check(generated=True,strict_evidence=True)
    origins={name:m.__file__ for name,m in sys.modules.items()
             if name.startswith('queuetie') and getattr(m,'__file__',None)}
    return dict(passed=True,api_origin=api.__file__,origins=origins,commands=commands,
        phases=['paired-native-and-supported-previews','noop-and-atomic-rejection',
                'heterogeneous-deltas-and-exact-retry','stale-review-current-generation',
                'accepted-history-order-ownership-and-off-plan-preservation'],
        python=sys.version,executable=sys.executable)


def run_scenario(python,root,*,env,scenario=None):
    result=subprocess.run([str(python),'-B',str(scenario or Path(__file__).resolve()),str(root)],
        cwd=Path(root).parent,env=env,capture_output=True,text=True,encoding='utf-8',timeout=120)
    assert result.returncode==0,result.stdout+result.stderr
    assert not result.stderr,result.stderr
    return json.loads(result.stdout)


if __name__=='__main__':print(json.dumps(exercise(sys.argv[1]),ensure_ascii=True))
