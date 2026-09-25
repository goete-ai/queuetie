"""14.08: real resolver, public CLI, audited fast paths and process-tree evidence."""
from __future__ import annotations
import json
import os
from pathlib import Path
import signal
import subprocess
import time

from provider_runtime_corpus import load_corpus, validate_matrix
from provider_runtime_driver import files, require
from provider_installation_scenario import GUARD
from provider_worker_limits_scenario import run_scenario as run_process_tree

# A test-only extension of the already positively controlled discovery hook.
# No product source is changed. Normal tracker commands must not even import
# provider services; public metadata commands may import services, never plugins.
RUNTIME_GUARD = GUARD.replace("    def _audit(event,args):\n", """    def _audit(event,args):
        if _policy.get('ordinary'):
            if event=='import' and args and args[0].startswith('queuetie.provider_'):
                _reject('runtime_import')
            if event in ('os.scandir','os.listdir') and args and _path(args[0]):
                _reject('discovery')
""").replace("'active':True,'read_source':_policy['read_source']", "'active':True,'ordinary':_policy.get('ordinary',False),'read_source':_policy['read_source']")

ORDINARY = ('init', 'add', 'status', 'plan', 'sync', 'check', 'edit', 'context', 'done', 'reopen', 'status_again')
PROBES = ('absent', 'untrusted', 'disabled', 'syntax_error', 'import_error', 'missing_dependency',
          'bad_api', 'noise', 'exception', 'wrong_result', 'flood_stdout', 'reject_spec')
CONTROLS = ('runtime_import', 'discovery', 'source_read', 'direct_exec', 'worker', 'network')


def command(argv, *, cwd, env, timeout=120):
    """Actual child PID, clean channels and bounded wait for test commands."""
    argv = list(map(str,argv)); started = time.monotonic()
    with subprocess.Popen(argv,cwd=cwd,env=env,stdout=subprocess.PIPE,stderr=subprocess.PIPE,start_new_session=True) as p:
        try:
            out,err = p.communicate(timeout=timeout)
        except BaseException:
            try: os.killpg(p.pid,signal.SIGKILL)
            except ProcessLookupError: pass
            p.wait()
            raise
        return {'argv':argv,'pid':p.pid,'exit_code':p.returncode,'stdout':out.decode('utf-8'),
                'stderr':err.decode('utf-8'),'seconds':time.monotonic()-started}


def decode_command(row, expected):
    require(row['exit_code']==expected, row)
    require(not row['stderr' if expected==0 else 'stdout'], ('mixed CLI streams',row))
    obj = json.loads(row['stdout' if expected==0 else 'stderr'])
    require(obj['schema_version']==1 and obj['ok'] is (expected==0) and obj['exit_code']==expected, obj)
    return obj['data'] if expected==0 else obj['error']


def fault_suite(provider, raw):
    """Valid author corpus with positive/negative cases, not permitted crashes."""
    return {'schema_version':1,'provider':provider,'identity':{
        'api_version':1,'provider_id':provider,'plugin_version':'1.0.0','description_schema':'qt1408.fault.v1'},
        'cases':[{'id':'echo','spec':raw,'config':{},'expect':{
            'status':'valid','reason':None,'description':{'raw':raw},'diagnostics':[]}},
            {'id':'reject','spec':'invalid','config':{},'expect':{
                'status':'invalid','reason':'invalid_model_spec','description':None,'diagnostics':[
                    {'code':'invalid_model_spec','message':'fixture specification rejection','severity':'error'}]}}]}


def run_scenario(python, root, *, cli, env, package, report_path=None, startup_directory=None):
    root = Path(root); root.mkdir(parents=True,exist_ok=False,mode=0o700)
    module = Path(__file__).parent
    report = {'schema_version':1,'passed':False,'package':str(Path(package).resolve()),'ordinary':[],
              'metadata':[],'probes':[],'controls':[]}
    def save():
        if report_path:
            Path(report_path).write_text(json.dumps(report,ensure_ascii=True,indent=2)+'\n',encoding='utf-8')
    result = command([python,'-B',module/'provider_runtime_driver.py',root/'matrix'],cwd=root,env=env,timeout=180)
    report['matrix_command'] = result; save()
    require(result['exit_code']==0 and not result['stderr'], result)
    matrix = json.loads(result['stdout']); require(validate_matrix(matrix),'matrix validation failed')
    require(Path(matrix['origin']).resolve().parent==Path(package).resolve(),'matrix loaded wrong installation')
    report['matrix'] = matrix; save()
    project, trust = Path(matrix['project']), Path(matrix['trust_store'])
    plugins = project/'plugins'
    receipts = root/'receipts'; receipts.mkdir()
    # The real wrapper replaces PYTHONPATH with its own src directory. Use an
    # explicit disposable startup location there, never change the launcher.
    hooks = Path(startup_directory) if startup_directory is not None else root/'startup'
    hooks.mkdir(parents=True,exist_ok=True); hook = hooks/'sitecustomize.py'
    with hook.open('x',encoding='utf-8') as stream:
        stream.write(RUNTIME_GUARD)
    env = dict(env,HOME=str(root/'matrix/home'),XDG_CONFIG_HOME=str(root/'matrix/home/config'),
               XDG_STATE_HOME=str(root/'matrix/home/state'))
    raw = load_corpus()['spec']
    seq = 0
    def invoke(args, *, expected=0, ordinary=False, audit=False, control=None):
        nonlocal seq
        seq += 1; token = f'qt1408-{seq:04d}'
        policy = dict(folder=str(receipts),token=token,read_source=False,ordinary=ordinary,
                      git_project=str(project) if ordinary else None,
                      protected=[str(plugins),str(Path(package)/'provider_plugins')],basenames=[])
        settings = dict(env)
        if audit:
            settings['PYTHONPATH'] = str(hooks)+(os.pathsep+settings['PYTHONPATH'] if settings.get('PYTHONPATH') else '')
            settings['QT_DISCOVERY_GUARD'] = json.dumps(policy)
        row = command(args,cwd=root,env=settings,timeout=120)
        row.update(expected=expected,ordinary=ordinary,audited=audit,control=control)
        if audit:
            path = receipts/(token+'-'+str(row['pid'])+'.json')
            row['guard'] = json.loads(path.read_text()) if path.is_file() else None
            attempts = receipts/(token+'-attempts.jsonl')
            row['attempts'] = [json.loads(x) for x in attempts.read_text().splitlines()] if attempts.exists() else []
            require(row['guard'] and row['guard']['pid']==row['pid'] and row['guard']['package']==str(Path(package).resolve()),row)
            require(bool(row['attempts']) is bool(control),row)
        return row
    def tracker(args):
        return [*cli,'--root',str(project),*args,'--json']
    def provider(args):
        return tracker(['providers','--no-user-config','--trust-store',str(trust),*map(str,args)])
    try:
        commands = [
            ['init'],['add','01.01','--title','Unvalidated raw request','--model-provider','qt1408_parse_hang','--model-spec',raw,'--model-validation','skip'],
            ['status','01.01'],['plan'],['sync'],['check','--generated'],['edit','01.01','--title','Renamed without provider work'],
            ['status','01.01','--context'],['done','01.01','-m','fixture evidence only'],['reopen','01.01','--reason','repeat qualification'],['status','01.01']]
        for name,args in zip(ORDINARY,commands):
            row = invoke(tracker(args),ordinary=True,audit=True)
            report['ordinary'].append(dict(row,case=name)); save()
            data = decode_command(row,0)
            if name in ('status','status_again'):
                require(data['model_override']=={'provider':'qt1408_parse_hang','spec':raw}, 'stored raw pair lost')
        before = files(project); trust_before = files(trust)
        for args in (['list'],['show','qt1408_parse_hang']):
            row = invoke(provider(args),audit=True)
            report['metadata'].append(row); save()
            require(decode_command(row,0)['metadata_only'],row)
        for name in PROBES:
            provider_id = 'qt1408_'+name
            if name in ('exception','wrong_result','flood_stdout','reject_spec'):
                # A crash is a failed conformance test, NEVER an accepted fixture
                # expectation. The corpus asks for a valid raw echo deliberately.
                suite = fault_suite(provider_id, raw)
                suite_path = root/(name+'.json'); suite_path.write_text(json.dumps(suite),encoding='utf-8')
                args = ['check',provider_id,'--suite',suite_path,'--repeats','2']
            else:
                args = ['show',provider_id,'--load']
            expected = 0 if name=='noise' else 2
            row = invoke(provider(args),expected=expected)
            report['probes'].append(dict(row,case=name)); save()
            data = decode_command(row,expected)
            if expected==0:
                require(data['inspection']['status']=='loaded' and not data['inspection']['parser_called'],data)
                require(data['worker']['stdout']['bytes']>0,'noise was not captured')
            else:
                details = data['details']
                if name in PROBES[:3]:
                    require(details['reason']=='provider_'+('missing' if name=='absent' else name),data)
                elif 'report' in details:
                    checked = details['report']
                    require(checked['passed'] is False,data)
                    if checked['inspection']:
                        expected_reason = next(r['expected_reason'] for r in load_corpus()['cases'] if r['id']==name)
                        require(checked['inspection']['reason']==expected_reason,data)
                    else:
                        require(checked['conformance']['passed'] is False and checked['conformance']['executed_attempts']==4,data)
                else:
                    raise AssertionError(data)
            # A fresh valid check after every bad CLI request proves no global
            # authorization/stream/worker state was left unusable.
            healthy = invoke(provider(['show','qt1408_healthy','--load']))
            row = report['probes'][-1]; row['healthy_after'] = healthy
            require(decode_command(healthy,0)['passed'],healthy); save()
        report['administration_preserved_inputs'] = files(project)==before and files(trust)==trust_before
        require(report['administration_preserved_inputs'],'administration changed task or authorization bytes')
        controls = {
            'runtime_import':'import queuetie.provider_resolution',
            'discovery':f'import os; list(os.scandir({str(plugins)!r}))',
            'source_read':f'open({str(plugins/"qt1408_healthy.py")!r}).read()',
            'direct_exec':f'exec(compile("pass", {str(plugins/"qt1408_healthy.py")!r}, "exec"))',
            'worker':'import subprocess,sys; subprocess.run([sys.executable,"-c","pass"])',
            'network':'import socket; socket.getaddrinfo("localhost",80)',
        }
        for name,code in controls.items():
            row = invoke([python,'-B','-c',code],expected=1,ordinary=True,audit=True,control=name)
            report['controls'].append(row); save()
            require(row['exit_code']==1 and not row['stdout'],row)
    finally:
        hook.unlink(missing_ok=True)
        report['guard_removed'] = not hook.exists(); save()
    # Existing test-supervisor-only subreaping is reused verbatim. Its escaped
    # descendant is a negative scope control and is killed by the test, not by
    # the product. This scope is recorded, never advertised as sandboxing.
    report['process_tree'] = run_process_tree(python,root/'process-tree',env=env)
    report['passed'] = True
    report['passed'] = validate_scenario(report)
    save()
    require(report['passed'],'runtime qualification evidence incomplete')
    return report


def validate_scenario(report):
    """Independent evidence accounting rejects omitted cases or mixed CLI streams."""
    try:
        if (report.get('passed') is not True or report['guard_removed'] is not True
                or report['administration_preserved_inputs'] is not True or not validate_matrix(report['matrix'])
                or Path(report['matrix']['origin']).resolve().parent!=Path(report['package']).resolve()
                or [r['case'] for r in report['ordinary']]!=list(ORDINARY)
                or [r['case'] for r in report['probes']]!=list(PROBES)
                or [r['control'] for r in report['controls']]!=list(CONTROLS)
                or len(report['metadata'])!=2):
            return False
        matrix_command = report['matrix_command']
        if (matrix_command['exit_code'] != 0 or matrix_command['stderr']
                or matrix_command['pid'] != report['matrix']['pid']
                or json.loads(matrix_command['stdout']) != report['matrix']):
            return False
        tokens = set()
        for row in report['ordinary']+report['metadata']+report['controls']:
            guard = row['guard']
            if (guard['pid']!=row['pid'] or guard['package']!=report['package'] or not guard['active']
                    or guard['token'] in tokens or guard['read_source'] is not False
                    or row['exit_code']!=row['expected'] or row['audited'] is not True
                    or guard['ordinary'] is not row['ordinary']):
                return False
            tokens.add(guard['token'])
            if row['control']:
                kinds = {r['kind'] for r in row['attempts']}
                wanted = {'direct_exec':'provider_exec'}.get(row['control'],row['control'])
                if wanted not in kinds or any(r['pid']!=row['pid'] or r['token']!=guard['token'] for r in row['attempts']):
                    return False
            elif row['attempts']:
                return False
        for row in report['ordinary']:
            if row['ordinary'] is not True or row['expected'] != 0:
                return False
            data = decode_command(row,0)
            if row['case'] in ('status','status_again') and data['model_override'] != {
                    'provider':'qt1408_parse_hang','spec':load_corpus()['spec']}:
                return False
        for row in report['metadata']:
            if row['ordinary'] is not False or not decode_command(row,0)['metadata_only']:
                return False
        for row in report['probes']:
            name = row['case']; expected = 0 if name=='noise' else 2
            if row['expected'] != expected:
                return False
            data = decode_command(row,expected)
            if expected == 0:
                if not data['passed'] or data['inspection']['status'] != 'loaded' or data['inspection']['parser_called']:
                    return False
            elif name in PROBES[:3]:
                if data['details']['reason'] != 'provider_'+('missing' if name=='absent' else name):
                    return False
            else:
                checked = data['details']['report']
                reason = next(r['expected_reason'] for r in load_corpus()['cases'] if r['id']==name)
                if checked['passed'] is not False:
                    return False
                if checked['inspection']:
                    if checked['inspection']['reason'] != reason:
                        return False
                else:
                    conformance = checked['conformance']
                    if (conformance['passed'] is not False or conformance['executed_attempts'] != 4
                            or len(conformance['cases']) != 2 or len(conformance['cases'][0]['runs']) != 2
                            or any(r['reason'] != reason or r['matched'] for r in conformance['cases'][0]['runs'])
                            or len(conformance['cases'][1]['runs']) != 2
                            or any(r['reason'] != reason for r in conformance['cases'][1]['runs'])):
                        return False
            healthy = decode_command(row['healthy_after'],0)
            if healthy['passed'] is not True or healthy['inspection']['status'] != 'loaded' or healthy['inspection']['parser_called']:
                return False
        tree = report['process_tree']
        if (tree['passed'] is not True or [r['case'] for r in tree['rows']]!=['cancel','exit','success','flood','interrupt','escaped']
                or any(r['leader_reaped'] is not True for r in tree['rows'])
                or tree['rows'][-1]['escaped_child_cleaned_by_test_only'] is not True):
            return False
        return True
    except (KeyError,TypeError,ValueError,AssertionError,AttributeError):
        return False
