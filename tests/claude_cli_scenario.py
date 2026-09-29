"""18.03: replay documented Claude examples, bindings, errors and the complete corpus."""
from __future__ import annotations

from collections import Counter
import json
import hashlib
from pathlib import Path
import shutil
import traceback

from claude_provider_support import CASES, SUITES, ROOT, MESSAGES
from claude_grammar_contract import interpret_spec, ContractViolation
from claude_cli_support import ClaudeWorkflow, EXAMPLES, PLUGIN_EXAMPLES, UNKNOWN, RAW, WORKER_CONTROLS, check_resolution
from model_cli_workflow_support import require

PHASES=('standalone','authoring','configuration','bindings','corpus','ordinary')
CHECKS=('standalone-no-tracker','documented-examples','exact-inline-file-stdin',
        'task-authoring-inspection','rejected-authoring-unchanged','skipped-raw-invalid',
        'unknown-policy','malformed-config','explicit-root-only','external-trust',
        'explicit-bundled-binding','explicit-external-binding','revocation',
        'complete-sdk-corpus','complete-worker-corpus','package-data','ordinary-plugin-free')
CONTROLS=('network',)


def command_plan():
    standalone=[prefix+name for name,_ in EXAMPLES for prefix in ('standalone-','repeat-')]
    standalone+=['inline-exact','file-exact','stdin-exact']
    authoring=['init']
    for name,raw in EXAMPLES:
        authoring+=['author-'+name]
        if expected_exit(raw):authoring+=['skip-'+name]
        authoring+=['raw-'+name,'resolved-'+name]
    configuration=['unknown-reject','known-under-reject','standalone-ignores-project','unknown-edit-rejected']
    configuration+=[prefix+name for name in ('wrong-policy','wrong-type','unknown-setting')
                    for prefix in ('config-','config-edit-')]
    configuration+=['malformed-toml']
    bindings=['bundled-inventory','duplicate-inventory','untrusted-copy-not-selected','bundled-binding',
        'external-untrusted','external-required-untrusted','external-review','external-approve',
        'approved-ambiguous','external-approved','invocation-bundled','external-revoke','external-revoked']
    ordinary=['ordinary-status','ordinary-list','ordinary-edit','ordinary-done','ordinary-check']
    return dict(zip(PHASES,(standalone,authoring,configuration,bindings,[p.stem for p in SUITES],ordinary)))


def semantic_document(label, value):
    """Recheck recorded values independently of the scenario's success flags."""
    configurations={'wrong-policy':{'unknown_model_policy':'bad'},'wrong-type':{'unknown_model_policy':1},
                    'unknown-setting':{'model':'bad'}}
    config={}
    if label in ('unknown-reject','known-under-reject','unknown-edit-rejected'):config={'unknown_model_policy':'reject'}
    for name,settings in configurations.items():
        if label in ('config-'+name,'config-edit-'+name):config=settings
    expected_raw = {prefix+name: raw for name,raw in EXAMPLES
                    for prefix in ('standalone-','repeat-','author-','skip-','raw-','resolved-')}
    expected_raw.update({label: RAW for label in ('inline-exact','file-exact','stdin-exact',
        'bundled-binding','external-untrusted','external-required-untrusted','approved-ambiguous',
        'external-approved','invocation-bundled','external-revoked')})
    expected_raw.update({label: UNKNOWN for label in
                        ('unknown-reject','unknown-edit-rejected','standalone-ignores-project')})
    expected_raw['known-under-reject']=EXAMPLES[0][1]
    expected_raw['untrusted-copy-not-selected']=EXAMPLES[0][1]
    for name in configurations:
        expected_raw['config-'+name]=EXAMPLES[0][1]
        expected_raw['config-edit-'+name]=RAW
    host_only = ('external-untrusted','external-required-untrusted','external-revoked','approved-ambiguous')
    executions = {}
    def walk(item):
        if isinstance(item,dict):
            if 'model_override' in item and label in expected_raw:
                require(item['model_override']==dict(provider='claude',spec=expected_raw[label]), 'recorded raw pair changed')
            if 'model_override' in item and 'model_resolution' in item and item['model_override'] is not None:
                raw = expected_raw.get(label, item['model_override']['spec'])
                require(item['model_override']==dict(provider='claude',spec=raw), 'recorded raw pair changed')
                resolution=item['model_resolution']
                if label.startswith('skip-'):
                    require(resolution==dict(status='unchecked',reason='validation_skipped',validation_scope='local',
                        plugin=None,description_schema=None,description=None,diagnostics=[],provenance=None),
                        'skip manufactured a validation result')
                elif label in host_only:
                    ambiguous=label=='approved-ambiguous'
                    reason='provider_ambiguous' if ambiguous else 'provider_untrusted'
                    require((resolution['status'],resolution['reason'])==
                            ('plugin_error' if ambiguous else 'unvalidated',reason), 'wrong host failure')
                    require(all(resolution[key] is None for key in ('plugin','description_schema','description')),
                            'host failure manufactured plugin values')
                    require(resolution['provenance']['worker'] is None and
                            resolution['provenance']['execution_requested'] is False, 'host failure executed provider')
                    require(resolution['diagnostics']==[dict(code=reason if ambiguous else 'binding_untrusted',
                        severity='error' if ambiguous else 'warning',
                        message='Provider resolution did not complete: provider_ambiguous' if ambiguous else
                                'The requested provider is not available for validation.')], 'host diagnostic changed')
                elif resolution is not None:
                    provenance = resolution['provenance']
                    pid = provenance['worker']['pid']
                    cached = label.startswith('resolved-') and pid in executions
                    check_resolution(item,raw,config,source='file' if label=='external-approved' else 'bundled',
                                     cached=cached)
                    if cached:
                        original = executions[pid]
                        require(provenance['worker']==original['worker'], 'cache invented a worker observation')
                        for key in ('id','cache_key','snapshot_fingerprint'):
                            require(provenance['invocation'][key]==original['invocation'][key],
                                    'cache escaped its original invocation')
                    else:
                        executions[pid] = provenance
                    yield pid
            for child in item.values():yield from walk(child)
        elif isinstance(item,list):
            for child in item:yield from walk(child)
    return set(walk(value))


def validate_probe(data):
    require(data['identity']==dict(provider_id='claude',plugin_version='1.0.0',description_schema='queuetie.claude.model.v1'),
            'wrong direct probe identity')
    require(data['examples']==list(PLUGIN_EXAMPLES), 'plugin example drift')
    expected={c['id']:c for c in CASES}
    require(Counter(c['id'] for c in data['cases'])==Counter(expected.keys()), 'incomplete direct corpus')
    for row in data['cases']:
        case=expected[row['id']]
        require(row['passed'] is True and row['accepted'] is case['accepted'], 'direct outcome mismatch')
        if case['accepted']:
            require(row['actual']==case['expected'],'direct positive JSON changed')
        else:
            exp=case['expected'];actual=row['actual']
            require(actual==dict(error_kind=exp['error_kind'],code=exp['code'],message=MESSAGES[exp['code']],
                diagnostic_message=MESSAGES[exp['code']]), 'direct error values changed')
    folder=ROOT/'src/queuetie/provider_plugins'
    expected_files=('claude.py','claude.provider.json','claude_data/capabilities.json',
                    'claude_data/description-schema.json','claude_data/sources.json')
    expected_data={name:dict(sha256=hashlib.sha256((folder/name).read_bytes()).hexdigest(),size=(folder/name).stat().st_size)
                   for name in expected_files}
    require(data['package_data']==expected_data,'packaged provider/data bytes differ from delivered source')


def expected_exit(raw,config=None):
    try: interpret_spec(raw,config={} if config is None else config)
    except ContractViolation: return 2
    return 0


def resolution_row(data, error=False, authoring=False):
    if error: data=data['details']
    if authoring:
        result=data['model_validation']['results'][0]
        # Authoring attaches the raw pair within its common per-result fields.
        return result
    return data


def validate_conformance(data, suite_path):
    report=data['conformance']
    suite=json.loads(Path(suite_path).read_text())
    require(report['passed'] and report['complete'] and report['stopped_reason'] is None, 'incomplete conformance')
    require(report['repeats']==2 and report['expected_cases']==len(suite['cases']), 'conformance plan mismatch')
    require(report['executed_attempts']==2*len(suite['cases']), 'missing worker attempts')
    require(report['expected_identity']==suite['identity'] and report['scope']=='finite_offline_corpus_not_a_purity_proof'
            and report['persistent_changes'] is False, 'wrong corpus identity/scope')
    expected_suite_hash=hashlib.sha256(json.dumps(suite,sort_keys=True,ensure_ascii=True,separators=(',',':')).encode()).hexdigest()
    require(report['suite_sha256']==expected_suite_hash, 'suite fingerprint mismatch')
    expected={c['id']:c for c in suite['cases']}
    require(Counter(c['id'] for c in report['cases'])==Counter(expected.keys()), 'missing/duplicate conformance cases')
    pids=[]
    for case in report['cases']:
        require(case['passed'] and case['complete'] and not case['issues'], 'failed conformance case')
        require(len(case['runs'])==2 and len({r['result_sha256'] for r in case['runs']})==1, 'non-deterministic result')
        case_expected=expected[case['id']]
        wire=dict(model_override=dict(provider='claude',spec=case_expected['spec']),model_resolution=dict(
            **case_expected['expect'], validation_scope='local',
            plugin=dict(provider='claude',api_version=1,version='1.0.0'),description_schema='queuetie.claude.model.v1'))
        expected_digest=hashlib.sha256(json.dumps(wire,sort_keys=True,ensure_ascii=True,separators=(',',':')).encode()).hexdigest()
        for index,row in enumerate(case['runs'],1):
            require(row['repetition']==index and row['identity']==suite['identity'], 'wrong repetition or identity')
            require((row['status'],row['reason'])==(case_expected['expect']['status'],case_expected['expect']['reason']),
                    'wrong recorded outcome')
            require(row['result_sha256']==expected_digest, 'recorded result hash does not match full expected JSON')
            require(row['matched'] and not row['mismatch_fields'], 'worker JSON mismatch')
            require(row['stdout_bytes']==row['stderr_bytes']==row['worker_returncode']==0, 'worker chatter/failure')
            pids.append(row['worker_pid'])
    require(len(pids)==len(set(pids)), 'worker reused in public conformance')
    return pids


def run_scenario(command, root, *, env=None, python=None, startup_directory=None, report_path=None):
    w=ClaudeWorkflow(command,root,env=env,python=python,startup_directory=startup_directory,report_path=report_path)
    run=w.run
    def describe(raw, *, config=None, strict=True, project=True, **kwargs):
        code=expected_exit(raw,config) if strict else 0
        data=run('model','describe','--provider','claude','--spec',raw,*(['--strict'] if strict else []),
                 expected=code,project=project,readonly=True,**kwargs)
        row=resolution_row(data,error=bool(code))
        check_resolution(row,raw,config)
        return row
    try:
        w.phase='standalone'
        w.control('network','import socket; socket.getaddrinfo("localhost",80)')
        for name,raw in EXAMPLES:
            first=describe(raw,project=False,label='standalone-'+name)
            second=describe(raw,strict=False,project=False,label='repeat-'+name)
            # Volatile worker IDs/timing/provenance are not semantic descriptions.
            for field in ('status','reason','plugin','description_schema','description','diagnostics'):
                require(first['model_resolution'][field]==second['model_resolution'][field], 'unstable repeated '+field)
            w.report['example_ids'].append(name)
        w.check('documented-examples')
        inline=describe(RAW,project=False,label='inline-exact')
        path=w.cwd/'request Ω.txt';path.write_bytes(RAW.encode('utf-8'))
        for label,arg in (('file-exact',path),('stdin-exact','-')):
            result=run('model','describe','--provider','claude','--spec-file',arg,'--strict',project=False,
                       raw=RAW.encode() if arg=='-' else None,readonly=True,label=label)
            check_resolution(result,RAW)
            require(result['model_resolution']['description']==inline['model_resolution']['description'], 'input forms differ')
        w.check('exact-inline-file-stdin')
        require(not (w.cwd/'TASKS.md').exists() and not (w.project/'TASKS.md').exists(), 'standalone initialized tracker')
        w.check('standalone-no-tracker');w.phase_done()

        w.phase='authoring'
        # init sees the explicit config-only root; it does not run a provider.
        run('init',ordinary=True,label='init')
        rejected=0
        for n,(name,raw) in enumerate(EXAMPLES):
            task=f'01.{n+1:02d}'
            code=expected_exit(raw)
            before=w.tracker()
            data=run('add',task,'--title','Claude '+name,'--model-provider','claude','--model-spec',raw,
                     '--model-validation','required',expected=code,label='author-'+name)
            check_resolution(resolution_row(data,error=bool(code),authoring=True),raw)
            if code:
                require(before==w.tracker(), 'rejected authoring published files');rejected+=1
                # Explicit skip preserves even malformed provider syntax; ordinary
                # raw inspection is deliberately independent of interpretation.
                run('add',task,'--title','Unchecked '+name,'--model-provider','claude','--model-spec',raw,
                    '--model-validation','skip',ordinary=True,label='skip-'+name)
            raw_view=run('status',task,ordinary=True,readonly=True,label='raw-'+name)
            require(raw_view['model_override']==dict(provider='claude',spec=raw), 'raw task changed')
            inspected=run('status',task,'--resolve-model',readonly=True,label='resolved-'+name)
            check_resolution(inspected,raw)
        w.check('task-authoring-inspection');w.check('rejected-authoring-unchanged',rejected==sum(bool(expected_exit(raw)) for _,raw in EXAMPLES))
        w.check('skipped-raw-invalid');w.phase_done()

        w.phase='configuration'
        config={'unknown_model_policy':'reject'};w.configure(settings=config)
        describe(UNKNOWN,config=config,label='unknown-reject')
        describe(EXAMPLES[0][1],config=config,label='known-under-reject')
        describe(UNKNOWN,project=False,label='standalone-ignores-project')
        before=w.tracker()
        error=run('edit','01.01','--model-provider','claude','--model-spec',UNKNOWN,
                  '--model-validation','required',expected=2,label='unknown-edit-rejected')
        check_resolution(resolution_row(error,error=True,authoring=True),UNKNOWN,config)
        require(before==w.tracker(),'rejected policy edit changed tracker')
        w.check('unknown-policy');w.check('explicit-root-only')
        for name,settings in [('wrong-policy',{'unknown_model_policy':'bad'}),('wrong-type',{'unknown_model_policy':1}),
                              ('unknown-setting',{'model':'bad'})]:
            w.configure(settings=settings)
            describe('claude-opus-4-6',config=settings,label='config-'+name)
            before=w.tracker()
            error=run('edit','01.01','--model-provider','claude','--model-spec',RAW,
                      '--model-validation','required',expected=2,label='config-edit-'+name)
            check_resolution(resolution_row(error,error=True,authoring=True),RAW,settings)
            require(before==w.tracker(),'invalid configuration published an edit')
        w.configure(malformed=True)
        error=run('model','describe','--provider','claude','--spec','claude-opus-4-6','--strict',
                  expected=2,readonly=True,label='malformed-toml')
        require(error['code']=='invalid_data',
                'malformed config had wrong error')
        w.configure();w.check('malformed-config');w.phase_done()

        w.phase='bindings'
        inventory=run('providers','list','--provider','claude',metadata=True,readonly=True,label='bundled-inventory')
        candidates=inventory['candidates']
        require(len(candidates)==1 and inventory['metadata_only'], 'bundled discovery not unique/metadata-only')
        bundled=candidates[0]['candidate']['candidate_id']
        package=Path(w.report['package'])/'provider_plugins'
        for relative in ('claude.py','claude.provider.json','claude_data'):
            target=w.plugins/relative
            if (package/relative).is_dir():shutil.copytree(package/relative,target)
            else:shutil.copyfile(package/relative,target)
        inventory=run('providers','list','--provider','claude',metadata=True,readonly=True,label='duplicate-inventory')
        external=next(c['candidate']['candidate_id'] for c in inventory['candidates'] if c['candidate']['source']=='file')
        data=run('model','describe','--provider','claude','--spec','claude-opus-4-6',readonly=True,label='untrusted-copy-not-selected')
        check_resolution(data,'claude-opus-4-6')
        w.configure(binding=bundled)
        describe(RAW,label='bundled-binding')
        w.check('explicit-bundled-binding')
        w.configure(binding=external)
        data=run('model','describe','--provider','claude','--spec',RAW,readonly=True,label='external-untrusted')
        require(data['model_resolution']['reason']=='provider_untrusted', 'external copy inherited bundled trust')
        before=w.tracker()
        error=run('edit','01.01','--model-provider','claude','--model-spec',RAW,
                  '--model-validation','required',expected=2,label='external-required-untrusted')
        require(error['code']=='model_validation_failed' and before==w.tracker(),'untrusted edit published')
        review=run('providers','show','claude','--candidate',external,'--review',metadata=True,readonly=True,label='external-review')['artifact']
        run('providers','approve','claude','--candidate',external,'--fingerprint',review['fingerprint'],
            metadata=True,label='external-approve')
        w.check('external-trust')
        w.configure()
        ambiguous=run('model','describe','--provider','claude','--spec',RAW,readonly=True,label='approved-ambiguous')
        require(ambiguous['model_resolution']['reason']=='provider_ambiguous', 'trusted duplicates were silently prioritized')
        w.configure(binding=external)
        result=run('model','describe','--provider','claude','--spec',RAW,'--strict',readonly=True,label='external-approved')
        check_resolution(result,RAW,source='file')
        w.check('explicit-external-binding')
        # An invocation override remains distinct from the project-selected copy.
        result=run('model','describe','--provider','claude','--candidate',bundled,'--spec',RAW,'--strict',
                   readonly=True,label='invocation-bundled')
        check_resolution(result,RAW)
        run('providers','revoke','claude','--candidate',external,metadata=True,label='external-revoke')
        data=run('model','describe','--provider','claude','--spec',RAW,readonly=True,label='external-revoked')
        require(data['model_resolution']['reason']=='provider_untrusted','revoked candidate still trusted')
        w.check('revocation')
        w.configure(binding=bundled)
        w.phase_done()

        w.phase='corpus'
        probe=w.probe(Path(__file__).with_name('claude_corpus_probe.py'))
        require(Counter(c['id'] for c in probe['cases'])==Counter(c['id'] for c in CASES) and
                all(c['passed'] for c in probe['cases']), 'incomplete direct corpus')
        w.check('complete-sdk-corpus');w.check('package-data')
        pids=[]
        for suite in SUITES:
            data=run('providers','check','claude','--suite',suite,'--timeout','300',readonly=True,label=suite.stem)
            workers=validate_conformance(data,suite);pids+=workers
            receipts=w.report['commands'][-1]['claude_workers']
            require(set(workers)=={r['pid'] for r in receipts}, 'corpus worker audits missing')
            w.report['corpus'].append(dict(suite=suite.name,cases=data['conformance']['expected_cases'],
                attempts=len(workers),worker_pids=workers))
        expected_attempts=2*sum(len(json.loads(suite.read_text())['cases']) for suite in SUITES)
        require(len(pids)==expected_attempts and len(set(pids))==expected_attempts,'incomplete corpus execution')
        w.check('complete-worker-corpus');w.phase_done()

        w.phase='ordinary'
        # Broken plugin/config must not make ordinary tracking depend on a model.
        (w.plugins/'claude.py').write_text('raise RuntimeError("must not execute")\n')
        w.configure(settings={'unknown_model_policy':'bad'},binding=external)
        run('status','01.01',ordinary=True,readonly=True,label='ordinary-status')
        run('status','--all',ordinary=True,readonly=True,label='ordinary-list')
        run('edit','01.01','--title','Still tracked',ordinary=True,label='ordinary-edit')
        run('done','01.01','-m','Local test evidence; no model ran.',ordinary=True,label='ordinary-done')
        run('check','--generated','--strict-evidence',ordinary=True,readonly=True,label='ordinary-check')
        w.check('ordinary-plugin-free');w.phase_done()
        w.report.update(passed=True,status='passed')
    except Exception as error:
        w.report.update(passed=False,status='failed',message=str(error),traceback=traceback.format_exc())
        raise
    finally:
        w.close()
    validate_completed_report(w)
    return w.report


def validate_completed_report(workflow):
    # Validation runs after cleanup so the actual guard-removal receipt is final.
    # Never leave a persisted success flag when receipt validation itself fails.
    try:
        require(scenario_passed(workflow.report), 'incomplete Claude scenario receipts')
    except Exception as error:
        workflow.report.update(passed=False,status='failed',message=str(error),traceback=traceback.format_exc())
        workflow.save()
        raise


def scenario_passed(report):
    """Fail closed on missing, duplicated, malformed or unsuccessful execution."""
    try:
        if type(report.get('schema_version')) is not int or report['schema_version']!=1:return False
        if report.get('task')!='18.03' or report.get('passed') is not True or report.get('status')!='passed':return False
        if report['phases']!=list(PHASES) or Counter(report['checks'])!=Counter(CHECKS):return False
        if report['example_ids']!=[name for name,_ in EXAMPLES] or report['guard_removed'] is not True:return False
        commands=report['commands'];labels=[r['label'] for r in commands]
        plan=command_plan()
        if labels!=[label for phase in PHASES for label in plan[phase]]:return False
        if [r['phase'] for r in commands]!=[phase for phase in PHASES for _ in plan[phase]]:return False
        if len(labels)!=len(set(labels)):return False
        if report['barriers'] or [r['control'] for r in report['controls']]!=list(CONTROLS):return False
        tokens=[]
        for row in commands+report['controls']:
            g=row['guard']
            if type(row['exit_code']) is not int or type(row['expected']) is not int:return False
            if not g or g['pid']!=row['pid'] or not g['active'] or not g['network_blocked']:return False
            tokens.append(g['token'])
            if g['ordinary'] is not row['ordinary'] or g['metadata_only'] is not row['metadata_only']:return False
            if g['package']!=report['package'] or row['exit_code']!=row['expected']:return False
            if row.get('control'):
                if not any(a['kind']==row['control'] and a['pid']==row['pid'] and a['token']==g['token'] for a in row['attempts']):return False
                continue
            if row['attempts'] or row['phase'] not in PHASES:return False
            if row.get('readonly') and row.get('readonly_preserved') is not True:return False
            if (row['ordinary'] or row['metadata_only']) and (row.get('provider_free_verified') is not True or row['claude_workers']):return False
            text=row['stderr' if row['exit_code'] else 'stdout']
            if row['stdout' if row['exit_code'] else 'stderr'] or not text.endswith('\n') or text.endswith('\n\n'):return False
            if any(ord(c)<32 and c not in '\r\n' or ord(c)>126 for c in text):return False
            doc=json.loads(text)
            key='error' if row['exit_code'] else 'data'
            if set(doc)!={'schema_version','command','ok','exit_code',key}:return False
            if doc['schema_version']!=1 or type(doc['schema_version']) is not int or doc['command']!=row['command']:return False
            if doc['ok'] is not (row['exit_code']==0) or doc['exit_code']!=row['exit_code']:return False
            if row['exit_code'] and doc['error']['code']!=('invalid_data' if row['label']=='malformed-toml' else 'model_validation_failed'):return False
            observed_workers=semantic_document(row['label'],doc)
            if not observed_workers<={r['pid'] for r in row['claude_workers']}:return False
            if not (row['ordinary'] or row['metadata_only']) and row['label'].startswith(('standalone-','repeat-','author-','resolved-')):
                # These are all provider attempts, not transport/config failures.
                if not observed_workers:return False
            for worker in row['claude_workers']:
                if worker['controls']!=list(WORKER_CONTROLS) or worker['active'] is not True or worker['token']!=g['token']:return False
        if len(tokens)!=len(set(tokens)):return False
        if len(report['probes'])!=1:return False
        probe=report['probes'][0]
        if probe['exit_code']!=0 or probe['stderr'] or probe['attempts'] or not probe['guard']['active']:return False
        if probe['guard']['pid']!=probe['pid'] or probe['guard']['package']!=report['package'] or not probe['guard']['network_blocked']:return False
        data=probe['result']
        if data!=json.loads(probe['stdout']) or not data['passed'] or data['package']!=report['package']:return False
        if Counter(c['id'] for c in data['cases'])!=Counter(c['id'] for c in CASES) or not all(c['passed'] for c in data['cases']):return False
        validate_probe(data)
        if [r['suite'] for r in report['corpus']]!=[p.name for p in SUITES]:return False
        for entry,suite in zip(report['corpus'],SUITES):
            row=next(r for r in commands if r['label']==suite.stem)
            pids=validate_conformance(json.loads(row['stdout'])['data'],suite)
            if pids!=entry['worker_pids'] or set(pids)!={r['pid'] for r in row['claude_workers']}:return False
        return True
    except (KeyError,ValueError,TypeError,AttributeError,StopIteration):
        return False
