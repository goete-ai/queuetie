"""16.08: one continuous public model lifecycle, reusable in three installations.

Only local, credential-free synthetic providers are used. All project changes go
through real commands except fixture configuration and deliberate concurrent file
replacement. The shared 16.06 decoder verifies the canonical wire contract.
"""
from __future__ import annotations

from collections import Counter
import json
from pathlib import Path
import subprocess
import traceback

from model_cli_workflow_support import (PROVIDER, RAW, TRACKER_FILES, Workflow,
                                        require, snapshot)

PHASES = ('standalone', 'discovery-trust', 'authoring', 'inspection', 'checks',
          'publication', 'ordinary', 'controls')
PHASE_COUNTS = dict(zip(PHASES, (4, 9, 18, 10, 21, 16, 20, 5)))
CONTROLS = ('network', 'provider_import', 'discovery', 'provider_read', 'provider_exec', 'worker')
BARRIERS = ('independent-title', 'helper-replacement', 'revocation', 'configuration',
            'concurrent-pair', 'worker-outside-lock')
CHECKS = ('standalone-never-initializes', 'standalone-explicit-context-only',
    'metadata-never-executes', 'approval-explicit-and-pinned', 'exact-utf8-stdin-file-inline',
    'auto-untrusted', 'required-untrusted-no-publication', 'required-identical-noop',
    'batch-preview', 'batch-failure-no-publication', 'whole-pair-replacement',
    'skip-never-executes', 'clear-never-executes', 'project-policy-and-explicit-override',
    'raw-provider-free', 'resolved-exact-provenance', 'inventory-page-before-resolution',
    'inspection-does-not-reschedule', 'selection-preserves-request', 'human-safe',
    'ordinary-check-provider-free', 'live-includes-completed', 'archived-scope', 'all-scope',
    'strict-rejects-unvalidated', 'unit-policy-provider-free', 'checks-readonly',
    'live-repair-does-not-hide-archive', 'independent-title-preserved',
    'stale-helper-conflicts', 'stale-revocation-conflicts', 'stale-config-conflicts',
    'concurrent-pair-preserved', 'worker-lock-free', 'hostile-provider-ordinary-workflow',
    'no-persisted-interpretation', 'worker-network-control', 'worker-credential-free',
    'host-guard-controls', 'final-generated-check')


def resolution(result):
    return result['model_validation']['results'][0]['model_resolution']


def _scenario_passed(report):
    """Reject partial/duplicated/unaudited evidence, not merely a claimed OK flag."""
    if not isinstance(report, dict) or type(report.get('schema_version')) is not int or report.get('schema_version') != 1 or report.get('passed') is not True:
        return False
    if report.get('status')!='passed' or report.get('phases')!=list(PHASES) or report.get('guard_removed') is not True:
        return False
    if Counter(report.get('checks', []))!=Counter(CHECKS):
        return False
    records, controls, barriers = report.get('commands'), report.get('controls'), report.get('barriers')
    if not isinstance(records,list) or not records or not isinstance(controls,list) or not isinstance(barriers,list):
        return False
    if [r.get('control') for r in controls if isinstance(r,dict)]!=list(CONTROLS):
        return False
    if [r.get('name') for r in barriers if isinstance(r,dict)]!=list(BARRIERS):
        return False
    if Counter(r.get('phase') for r in records if isinstance(r,dict))!=PHASE_COUNTS:
        return False
    tokens=set()
    by_token={}
    for row in [*records,*controls]:
        if not isinstance(row,dict): return False
        guard=row.get('guard')
        if (type(row.get('pid')) is not int or type(row.get('expected')) is not int or
            type(row.get('exit_code')) is not int or row['exit_code']!=row['expected'] or
            not isinstance(guard,dict) or guard.get('pid')!=row['pid'] or guard.get('active') is not True or
            guard.get('network_blocked') is not True or guard.get('package')!=report.get('package') or
            not isinstance(guard.get('token'),str) or not guard['token'] or guard['token'] in tokens or
            type(row.get('ordinary')) is not bool or guard.get('ordinary') is not row['ordinary'] or
            type(row.get('metadata_only')) is not bool or guard.get('metadata_only') is not row['metadata_only'] or
            not isinstance(row.get('argv'),list) or not row['argv'] or
            not all(isinstance(a,str) for a in row['argv'])):
            return False
        tokens.add(guard['token']); by_token[guard['token']]=row
        if row.get('control'):
            attempts=row.get('attempts')
            if row['exit_code']!=1 or not isinstance(attempts,list) or not attempts:
                return False
            if not all(isinstance(a,dict) and a.get('pid')==row['pid'] and a.get('token')==guard['token'] for a in attempts):
                return False
            if not any(a.get('kind')==row['control'] for a in attempts): return False
            continue
        if row.get('attempts')!=[] or row.get('phase') not in PHASES: return False
        if row.get('readonly') and row.get('readonly_preserved') is not True: return False
        if (row['ordinary'] or row['metadata_only']) and row.get('provider_free_verified') is not True: return False
        try:
            text=row['stderr' if row['exit_code'] else 'stdout']
            if row['stdout' if row['exit_code'] else 'stderr'] or not text.endswith('\n') or text.endswith('\n\n'):
                return False
            if 'PRIVATE-' in text or '\x1b' in text or '\u202e' in text: return False
            if not row.get('human'):
                value=json.loads(text)
                key='error' if row['exit_code'] else 'data'
                if (set(value)!={'schema_version','command','ok','exit_code',key} or
                    type(value['schema_version']) is not int or value['schema_version']!=1 or
                    value['command']!=row['command'] or value['exit_code']!=row['exit_code'] or
                    value['ok'] is not (row['exit_code']==0)):
                    return False
        except (KeyError,ValueError,TypeError): return False
    for barrier in barriers:
        row=by_token.get(barrier.get('token'))
        if not row or barrier.get('ready') is not True or barrier.get('pid')!=row['pid'] or barrier.get('expected')!=row['expected']:
            return False
        if row['expected'] and barrier.get('preserved_on_conflict') is not True: return False
    events=report.get('worker_events')
    if not isinstance(events,list) or not events or not all(isinstance(e,dict) for e in events):return False
    imports=[e for e in events if e.get('kind')=='import']
    if not imports or any(e.get('credential_free') is not True for e in imports): return False
    if sum(e.get('kind')=='network_denied' for e in events)!=1:return False
    return bool(report.get('package'))


def scenario_passed(report):
    try:
        return _scenario_passed(report)
    except (KeyError, TypeError, ValueError, AttributeError):
        return False


def run_scenario(command, root, *, env=None, python=None, startup_directory=None, report_path=None):
    w=Workflow(command, root, env=env, python=python, startup_directory=startup_directory, report_path=report_path)
    run=w.run
    pair=dict(provider=PROVIDER,spec=RAW)
    flags=('--model-provider',PROVIDER,'--model-spec',RAW)
    try:
        w.phase='standalone'
        require(run('model','describe','--provider',PROVIDER,'--spec',RAW,project=False,readonly=True)
            ['model_resolution']['reason']=='provider_missing','standalone used implicit project')
        untrusted=run('model','describe','--provider',PROVIDER,'--spec-file','-',raw=RAW.encode(),readonly=True)
        require(untrusted['model_override']==pair and untrusted['model_resolution']['reason']=='provider_untrusted',
            'raw untrusted standalone request changed')
        error=run('model','describe','--provider',PROVIDER,'--spec',RAW,'--strict',expected=2,readonly=True)
        require(error['code']=='model_validation_failed' and error['details']['model_override']==pair,'strict lost raw request')
        w.check('standalone-never-initializes',not any((w.project/n).exists() for n in TRACKER_FILES if n!='queuetie.toml'))
        # Standalone never discovers CWD tracker/configuration, including invalid data.
        (w.cwd/'queuetie.toml').write_text('not valid TOML !!!')
        missing=run('model','describe','--provider',PROVIDER,'--spec',RAW,project=False,readonly=True)
        w.check('standalone-explicit-context-only',missing['model_resolution']['reason']=='provider_missing')
        w.phase_done()

        w.phase='discovery-trust'
        run('providers','list',metadata=True,readonly=True)
        show=run('providers','show',PROVIDER,metadata=True,readonly=True)
        require(show['metadata_only'],'show unexpectedly loaded provider')
        artifact=w.approve()
        w.check('metadata-never-executes',not w.worker_events())
        require(not any((w.project/n).exists() for n in TRACKER_FILES if n!='queuetie.toml'),'approval initialized tracker')
        described=run('model','describe','--provider',PROVIDER,'--spec',RAW,'--strict',readonly=True)
        require(described['model_override']==pair and described['model_resolution']['status']=='valid','approved standalone failed')
        spec=w.cwd/'exact model.txt';spec.write_bytes(RAW.encode())
        for args,raw in [(('--spec-file',str(spec)),None),(('--spec-file','-'),RAW.encode())]:
            described=run('model','describe','--provider',PROVIDER,*args,'--strict',raw=raw,readonly=True)
            require(described['model_resolution']['description']['raw']==RAW,'spec input was normalized')
        w.check('exact-utf8-stdin-file-inline')
        run('providers','revoke',PROVIDER,'--candidate',artifact['identity']['candidate_id'],metadata=True)
        revoked=run('model','describe','--provider',PROVIDER,'--spec',RAW,readonly=True)
        w.check('approval-explicit-and-pinned',revoked['model_resolution']['reason']=='provider_untrusted')
        w.phase_done()

        w.phase='authoring'
        run('init',ordinary=True)
        added=run('add','01.01','--title','First','--aliases','first','--unit','joint',
                  '--model-provider',PROVIDER,'--model-spec-file','-',raw=RAW.encode())
        w.check('auto-untrusted',resolution(added)['reason']=='provider_untrusted' and added['model_override']==pair)
        before=w.tracker()
        error=run('edit','first',*flags,'--model-validation','required',expected=2)
        w.check('required-untrusted-no-publication',error['code']=='model_validation_failed' and w.tracker()==before)
        artifact=w.approve()
        before=w.tracker()
        checked=run('edit','first',*flags,'--model-validation','required')
        w.check('required-identical-noop',resolution(checked)['status']=='valid' and w.tracker()==before)
        run('add','01.02','--title','Peer','--unit','joint',ordinary=True)
        before=w.tracker()
        preview=run('edit','first','--also','01.02',*flags,'--dry-run','--model-validation','required')
        w.check('batch-preview',preview['model_validation']['results'][0]['tasks']==['01.01','01.02'] and w.tracker()==before)
        invalid=run('edit','first','--also','01.02','--title','Never publish','--model-provider',PROVIDER,
                    '--model-spec','invalid','--model-validation','auto',expected=2)
        w.check('batch-failure-no-publication',invalid['code']=='model_validation_failed' and w.tracker()==before)
        run('edit','first','--also','01.02',*flags,'--model-validation','required')
        replacement='replacement\r\n  exact ';spec.write_bytes(replacement.encode())
        result=run('edit','first','--model-provider',PROVIDER,'--model-spec-file',spec,'--model-validation','required')
        w.check('whole-pair-replacement',result['model_override']==dict(provider=PROVIDER,spec=replacement)
            and resolution(result)['description']['raw']==replacement)
        skipped=run('edit','first','--model-provider',PROVIDER,'--model-spec','invalid',
                    '--model-validation','skip',ordinary=True)
        w.check('skip-never-executes',resolution(skipped)['status']=='unchecked')
        run('edit','first','--clear-model',ordinary=True)
        before=w.tracker();run('edit','first','--clear-model',ordinary=True)
        w.check('clear-never-executes',before==w.tracker() and run('status','first',ordinary=True)['model_override'] is None)
        original=w.config.read_text()
        w.config.write_text(original.replace('[providers.discovery]','[providers]\nauthoring_policy="required"\n[providers.discovery]'))
        before=w.tracker()
        rejected=run('edit','first','--model-provider','absent','--model-spec','opaque',expected=2)
        require(rejected['details']['model_validation']['policy_source']=='project' and before==w.tracker(),
            'project required policy not respected')
        override=run('edit','first','--model-provider','absent','--model-spec','opaque','--model-validation','skip',ordinary=True)
        w.check('project-policy-and-explicit-override',override['model_validation']['policy_source']=='invocation')
        w.config.write_text(original)
        run('edit','first',*flags,'--model-validation','required')
        w.phase_done()

        w.phase='inspection'
        raw=run('status','first',ordinary=True,readonly=True)
        w.check('raw-provider-free',raw['model_override']==pair and 'model_resolution' not in raw)
        resolved=run('status','first','--resolve-model',readonly=True)
        r=resolved['model_resolution']
        w.check('resolved-exact-provenance',resolved['metadata']==raw['metadata'] and r['status']=='valid'
            and r['description']['raw']==RAW and r['description']['credential_free'] is True
            and r['provenance']['source']=='file' and r['description_schema']=='workflow_demo.integration.v1')
        parses=sum(e['kind']=='parse' for e in w.worker_events())
        inventory=run('status','--has-model','--model-provider',PROVIDER,'--sort','id','--limit','1','--resolve-model',readonly=True)
        w.check('inventory-page-before-resolution',inventory['matched']==2 and inventory['displayed']==1 and
            sum(e['kind']=='parse' for e in w.worker_events())==parses+1)
        plan=run('plan',ordinary=True,readonly=True)
        nxt=run('next',ordinary=True,readonly=True)
        require(run('next','--resolve-model',readonly=True)['task']==nxt['task'],'resolution changed next task')
        resolved_plan=run('plan','--next','2','--resolve-model',readonly=True)
        require([u['tasks'] for u in resolved_plan['forecast']]==[u['tasks'] for u in plan['forecast'][:2]],'resolution changed forecast')
        w.check('inspection-does-not-reschedule',run('plan',ordinary=True,readonly=True)==plan)
        selected=run('select','first','--resolve-model')
        w.check('selection-preserves-request',selected['current']['task']=='01.01' and selected['model_override']==pair)
        human=run('status','first','--resolve-model',human=True,readonly=True)
        w.check('human-safe','\\u001b' in human and '\\u202e' in human)
        w.phase_done()

        w.phase='checks'
        for ident,spec,provider in [('01.03','invalid',PROVIDER),('01.04','opaque','absent'),('01.05','invalid',PROVIDER)]:
            run('add',ident,'--title','Check '+ident,'--model-provider',provider,'--model-spec',spec,'--model-validation','skip',ordinary=True)
        run('add','01.06','--title','Ordinary task',ordinary=True)
        run('done','01.03','--message','Externally completed despite local invalid metadata.',ordinary=True)
        run('done','01.05','--message','Historical external evidence.',ordinary=True)
        run('remove','01.05','--allow-done',ordinary=True)
        ordinary=run('check','--generated','--strict-evidence',ordinary=True,readonly=True)
        w.check('ordinary-check-provider-free','model_check' not in ordinary)
        plan=run('plan',ordinary=True,readonly=True)
        def check(*args,expected=0,ordinary=False):
            result=run('check',*args,expected=expected,readonly=True,ordinary=ordinary)
            if expected:
                require(result['code']=='model_validation_failed','wrong model check failure code')
                result=result['details']['check']
            return result['model_check']
        live=check('--models',expected=2)
        w.check('live-includes-completed',live['counts']['tasks']==5 and live['counts']['live_completed']==1
            and live['counts']['errors']==1 and live['counts']['warnings']==1)
        strict=check('--strict-models',expected=2)
        w.check('strict-rejects-unvalidated',strict['counts']['errors']==2)
        archived=check('--models','--model-scope','archived',expected=2)
        w.check('archived-scope',archived['counts']['tasks']==1 and archived['counts']['archived_completed']==1
            and archived['tasks'][0]['task']=='01.05')
        combined=check('--models','--model-scope','all',expected=2)
        w.check('all-scope',combined['counts']['tasks']==6 and combined['counts']['errors']==2)
        run('edit','01.02','--model-provider',PROVIDER,'--model-spec','different','--model-validation','skip',ordinary=True)
        units=check('--single-model-units',expected=2,ordinary=True)
        w.check('unit-policy-provider-free',units['tasks']==[] and units['counts']['errors']==1)
        check('--models','--model-scope','all','--single-model-units',expected=2)
        # Unit choices affect reporting, not the same scheduling forecast.
        require([u['tasks'] for u in run('plan',ordinary=True)['forecast']]==[u['tasks'] for u in plan['forecast']],
            'model check changed forecast')
        w.check('checks-readonly')
        run('edit','01.03','--also','01.04','--clear-model',ordinary=True)
        run('edit','01.02',*flags,'--model-validation','required')
        repaired=check('--strict-models','--single-model-units','--generated','--strict-evidence')
        all_after=check('--models','--model-scope','all',expected=2)
        w.check('live-repair-does-not-hide-archive',repaired['counts']['errors']==0 and all_after['counts']['errors']==1)
        w.phase_done()

        w.phase='publication'
        value=w.handoff('independent-title',lambda:run('edit','first','--title','Concurrent independent title',ordinary=True),expected=0)
        w.check('independent-title-preserved',value['title']=='Concurrent independent title')
        w.handoff('helper-replacement',lambda:w.helper.write_text('replacement helper'))
        w.check('stale-helper-conflicts');artifact=w.approve()
        w.handoff('revocation',lambda:run('providers','revoke',PROVIDER,'--candidate',artifact['identity']['candidate_id'],metadata=True))
        w.check('stale-revocation-conflicts');artifact=w.approve()
        original=w.user_config.read_text()
        w.handoff('configuration',lambda:w.user_config.write_text(original+'\n[providers.bindings]\nworkflow_demo="'+artifact['identity']['candidate_id']+'"\n'))
        w.check('stale-config-conflicts');w.user_config.write_text(original)
        w.handoff('concurrent-pair',lambda:run('edit','first','--model-provider',PROVIDER,
            '--model-spec','concurrent winner','--model-validation','required'),stale=False)
        w.check('concurrent-pair-preserved',run('status','first',ordinary=True)['model_override']['spec']=='concurrent winner')
        # An actual worker obtains LOCK_EX and stays alive while another real CLI
        # writer updates the target. No guessed sleep is used as synchronization.
        args=('edit','first','--model-provider',PROVIDER,'--model-spec','worker-barrier','--model-validation','required')
        policy=w.policy();argv=w.argv(args)
        with subprocess.Popen(argv,cwd=w.cwd,env=w.environment_for(policy),stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,start_new_session=True) as proc:
            try:
                w.wait(w.worker_ready,proc)
                run('edit','first','--title','Writer during actual worker',ordinary=True)
                w.worker_release.write_text('release')
                out,err=proc.communicate(timeout=45)
                value=w.finish(proc,out,err,args=args,policy=policy,expected=0,argv=argv)
                w.check('worker-lock-free',value['title']=='Writer during actual worker' and resolution(value)['status']=='valid')
                w.report['barriers'].append(dict(name='worker-outside-lock',ready=True,pid=proc.pid,token=policy['token'],expected=0,
                    worker_pid=int(w.worker_ready.read_text()),preserved_on_conflict=None))
            finally:
                if proc.poll() is None:w.kill(proc)
        run('edit','first',*flags,'--model-validation','required')
        w.phase_done()

        w.phase='ordinary'
        # Even a broken candidate cannot control ordinary tracking, clearing or
        # raw views. Auditing catches imports/scans/workers, not just output noise.
        original=w.plugin.read_text()
        sentinel=w.audit/'hostile-executed'
        w.plugin.write_text('from pathlib import Path\nPath('+repr(str(sentinel))+').write_text("executed")\nraise RuntimeError("hostile")\n')
        run('--version',human=True,ordinary=True)
        run('--help',human=True,ordinary=True)
        run('add','01.07','--title','Ordinary lifecycle',ordinary=True)
        run('edit','01.07','--title','Changed ordinary task',ordinary=True)
        run('status','first','--context',ordinary=True,readonly=True)
        run('status','--all','--sort','id','--limit','2',ordinary=True,readonly=True)
        run('plan',ordinary=True,readonly=True)
        run('next',ordinary=True,readonly=True)
        run('select','01.07','--reason','Exercise ordinary lifecycle.',ordinary=True)
        run('note','01.07','--message','Progress without provider work.',ordinary=True)
        run('select','--clear',ordinary=True)
        run('defer','01.07','--reason','External wait','--indefinite',ordinary=True)
        run('undefer','01.07',ordinary=True)
        run('done','01.07','--message','Completed independent work.',ordinary=True)
        run('reopen','01.07','--reason','Recheck independent work.',ordinary=True)
        run('remove','01.07',ordinary=True)
        run('restore','01.07','--reason','Keep original identity.',ordinary=True)
        run('edit','first','--also','01.02','--clear-model',ordinary=True)
        run('sync',ordinary=True)
        run('check','--generated','--strict-evidence',ordinary=True,readonly=True)
        w.check('hostile-provider-ordinary-workflow',not sentinel.exists())
        w.plugin.write_text(original)
        w.check('no-persisted-interpretation',all('model_resolution' not in (w.project/n).read_text()
            and 'model_validation' not in (w.project/n).read_text() for n in TRACKER_FILES if (w.project/n).exists()))
        w.phase_done()

        w.phase='controls'
        artifact=w.approve()
        error=run('model','describe','--provider',PROVIDER,'--spec','network-probe','--strict',expected=2,readonly=True)
        w.check('worker-network-control',error['code']=='model_validation_failed' and
            error['details']['model_resolution']['status']=='plugin_error' and
            sum(e['kind']=='network_denied' for e in w.worker_events())==1)
        healthy=run('model','describe','--provider',PROVIDER,'--spec',RAW,'--strict',readonly=True)
        w.check('worker-credential-free',healthy['model_resolution']['description']['credential_free'] is True and
            all(e['credential_free'] for e in w.worker_events() if e['kind']=='import'))
        controls=[('network','import socket;socket.getaddrinfo("localhost",80)',False),
            ('provider_import','import queuetie.provider_resolution',True),
            ('discovery','import os;list(os.scandir('+repr(str(w.plugins))+'))',True),
            ('provider_read','open('+repr(str(w.plugin))+').read()',True),
            ('provider_exec','exec(compile("pass",'+repr(str(w.plugin))+',"exec"))',True),
            ('worker','import subprocess,sys;subprocess.run([sys.executable,"-c","pass"])',True)]
        for name,code,ordinary in controls:w.control(name,code,ordinary=ordinary)
        w.check('host-guard-controls')
        run('check','--generated','--strict-evidence',ordinary=True,readonly=True)
        w.check('final-generated-check')
        w.phase_done()
        w.report.update(passed=True,status='passed')
    except BaseException as error:
        w.report.update(passed=False,status='interrupted' if isinstance(error,KeyboardInterrupt) else 'failed',
            failure=str(error),traceback=traceback.format_exc())
        raise
    finally:
        w.close()
    require(scenario_passed(w.report),'incomplete integration scenario evidence')
    return w.report
