"""21.03: replay documented DeepSeek examples, bindings, errors and the complete corpus."""
from __future__ import annotations

from collections import Counter
import json
import hashlib
from pathlib import Path
import shutil
import traceback

from deepseek_provider_support import CASES, SUITES, ROOT, MESSAGES
from deepseek_grammar_contract import interpret_spec, ContractViolation
from deepseek_cli_support import (DeepSeekWorkflow, EXAMPLES, PLUGIN_EXAMPLES, UNKNOWN, RAW,
    WORKER_CONTROLS, WORKER_ENV_KEYS, HOST_ENV_KEYS, check_resolution,
    strict_json, strict_json_loads, same_json)
from model_cli_workflow_support import require

PHASES=('standalone','authoring','configuration','bindings','corpus','ordinary')
CHECKS=('standalone-no-tracker','documented-examples','exact-inline-file-stdin',
        'task-authoring-inspection','rejected-authoring-unchanged','skipped-raw-invalid',
        'unknown-policy','malformed-config','explicit-root-only','external-trust',
        'explicit-bundled-binding','explicit-external-binding','disabled-binding','stale-artifact','revocation',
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
    configuration=['unknown-reject','known-under-reject','alias-under-reject','unverified-under-reject',
                   'historical-under-reject','standalone-ignores-project','unknown-edit-rejected']
    configuration+=[prefix+name for name in ('wrong-policy','wrong-type','unknown-setting')
                    for prefix in ('config-','config-edit-')]
    configuration+=['malformed-toml']
    bindings=['bundled-inventory','duplicate-inventory','untrusted-copy-not-selected','bundled-binding',
        'external-untrusted','external-required-untrusted','external-review','external-approve',
        'approved-ambiguous','external-approved','invocation-bundled','disabled-inventory','disabled-bundled',
        'disabled-required','external-stale','external-stale-required','external-restored',
        'external-revoke','external-revoked']
    ordinary=['ordinary-status','ordinary-list','ordinary-edit','ordinary-done','ordinary-check']
    return dict(zip(PHASES,(standalone,authoring,configuration,bindings,[p.stem for p in SUITES],ordinary)))


def command_expectations():
    """Require the planned public command and exit, not self-reported success.

    Example outcomes come from the independent frozen grammar. The fixed
    configuration and binding failures are host/CLI contracts, including the
    distinction between descriptive outcomes and required authoring rejection.
    Keep this table complete so adding a scenario step requires an expectation.
    """
    expected = {}

    def add(command, code, *labels):
        for label in labels:
            require(label not in expected, 'duplicate command expectation: '+label)
            expected[label] = (command, code)

    for name, raw in EXAMPLES:
        code = expected_exit(raw)
        add('model', code, 'standalone-'+name)
        add('model', 0, 'repeat-'+name)
        add('add', code, 'author-'+name)
        if code:
            add('add', 0, 'skip-'+name)
        add('status', 0, 'raw-'+name, 'resolved-'+name)
    add('model', 0, 'inline-exact', 'file-exact', 'stdin-exact')
    add('init', 0, 'init')
    add('model', 2, 'unknown-reject', 'historical-under-reject', 'malformed-toml')
    add('model', 0, 'known-under-reject', 'alias-under-reject',
        'unverified-under-reject', 'standalone-ignores-project')
    add('edit', 2, 'unknown-edit-rejected')
    for name in ('wrong-policy', 'wrong-type', 'unknown-setting'):
        add('model', 2, 'config-'+name)
        add('edit', 2, 'config-edit-'+name)
    add('providers', 0, 'bundled-inventory', 'duplicate-inventory', 'external-review',
        'external-approve', 'disabled-inventory', 'external-revoke')
    add('model', 0, 'untrusted-copy-not-selected', 'bundled-binding', 'external-untrusted',
        'approved-ambiguous', 'external-approved', 'invocation-bundled', 'disabled-bundled',
        'external-stale', 'external-restored', 'external-revoked')
    add('edit', 2, 'external-required-untrusted', 'disabled-required', 'external-stale-required')
    add('providers', 0, *(path.stem for path in SUITES))
    add('status', 0, 'ordinary-status', 'ordinary-list')
    add('edit', 0, 'ordinary-edit')
    add('done', 0, 'ordinary-done')
    add('check', 0, 'ordinary-check')
    require(set(expected)=={label for labels in command_plan().values() for label in labels},
            'command expectations do not cover exactly the scenario plan')
    return expected


def semantic_document(label, value, guard=None):
    """Recheck recorded values independently of the scenario's success flags."""
    configurations={'wrong-policy':{'unknown_model_policy':'bad'},'wrong-type':{'unknown_model_policy':1},
                    'unknown-setting':{'model':'bad'}}
    config={}
    if label in ('unknown-reject','known-under-reject','alias-under-reject','unverified-under-reject',
                 'historical-under-reject','unknown-edit-rejected'):config={'unknown_model_policy':'reject'}
    for name,settings in configurations.items():
        if label in ('config-'+name,'config-edit-'+name):config=settings
    expected_raw = {prefix+name: raw for name,raw in EXAMPLES
                    for prefix in ('standalone-','repeat-','author-','skip-','raw-','resolved-')}
    expected_raw.update({label: RAW for label in ('inline-exact','file-exact','stdin-exact',
        'bundled-binding','external-untrusted','external-required-untrusted','approved-ambiguous',
        'external-approved','invocation-bundled','external-revoked','disabled-bundled','disabled-required',
        'external-stale','external-stale-required','external-restored')})
    expected_raw.update({label: UNKNOWN for label in
                        ('unknown-reject','unknown-edit-rejected','standalone-ignores-project')})
    expected_raw['known-under-reject']=EXAMPLES[0][1]
    expected_raw['alias-under-reject']=dict(EXAMPLES)['aliases']
    expected_raw['unverified-under-reject']=dict(EXAMPLES)['ultra']
    expected_raw['historical-under-reject']=dict(EXAMPLES)['historical']
    expected_raw['untrusted-copy-not-selected']=EXAMPLES[0][1]
    for name in configurations:
        expected_raw['config-'+name]=EXAMPLES[0][1]
        expected_raw['config-edit-'+name]=RAW
    host_only = ('external-untrusted','external-required-untrusted','external-revoked','approved-ambiguous',
                 'disabled-bundled','disabled-required','external-stale','external-stale-required')
    executions = {}
    def walk(item):
        if isinstance(item,dict):
            if 'model_override' in item and label in expected_raw:
                require(item['model_override']==dict(provider='deepseek',spec=expected_raw[label]), 'recorded raw pair changed')
            if 'model_override' in item and 'model_resolution' in item and item['model_override'] is not None:
                raw = expected_raw.get(label, item['model_override']['spec'])
                require(item['model_override']==dict(provider='deepseek',spec=raw), 'recorded raw pair changed')
                resolution=item['model_resolution']
                if resolution is not None:
                    require(set(resolution)=={'status','reason','validation_scope','plugin','description_schema',
                                             'description','diagnostics','provenance'}, 'resolution schema drift')
                    if guard is not None and resolution['provenance'] is not None:
                        runtime=resolution['provenance']['runtime']
                        require(runtime['package_directory']==guard['package'] and
                                runtime['executable']==guard['executable'] and runtime['prefix']==guard['prefix'],
                                'resolution provenance came from a different package/interpreter')
                if label.startswith('skip-'):
                    require(same_json(resolution,dict(status='unchecked',reason='validation_skipped',validation_scope='local',
                        plugin=None,description_schema=None,description=None,diagnostics=[],provenance=None)),
                        'skip manufactured a validation result')
                elif label in host_only:
                    ambiguous=label=='approved-ambiguous'
                    disabled=label in ('disabled-bundled','disabled-required')
                    stale=label in ('external-stale','external-stale-required')
                    reason=('provider_ambiguous' if ambiguous else 'provider_disabled' if disabled else
                            'provider_artifact_error' if stale else 'provider_untrusted')
                    require((resolution['status'],resolution['reason'])==
                            ('plugin_error' if ambiguous or stale else 'unvalidated',reason), 'wrong host failure')
                    require(all(resolution[key] is None for key in ('plugin','description_schema','description')),
                            'host failure manufactured plugin values')
                    require(resolution['provenance']['worker'] is None and
                            resolution['provenance']['execution_requested'] is False, 'host failure executed provider')
                    code=reason if ambiguous else 'artifact_changed' if stale else 'binding_disabled' if disabled else 'binding_untrusted'
                    require(same_json(resolution['diagnostics'],[dict(code=code,
                        severity='error' if ambiguous or stale else 'warning',
                        message='Provider resolution did not complete: '+reason if ambiguous or stale else
                                'The requested provider is not available for validation.')]), 'host diagnostic changed')
                    require(resolution['validation_scope']=='local', 'host failure scope changed')
                    if disabled or stale:
                        require(all(resolution['provenance'][key] is None
                                    for key in ('source','artifact','authorization')), 'failed selection invented authority')
                    if stale:
                        require(resolution['provenance']['failure']==dict(stage='artifact',code='artifact_changed'),
                                'stale-artifact failure changed')
                elif resolution is not None:
                    provenance = resolution['provenance']
                    pid = provenance['worker']['pid']
                    cached = label.startswith('resolved-') and pid in executions
                    check_resolution(item,raw,config,source='file' if label in ('external-approved','external-restored') else 'bundled',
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
    strict_json(data)
    require(set(data)=={'schema_version','passed','package','executable','prefix','sys_path',
                        'identity','package_data','cases','examples','vendor_sdk_present'},
            'direct probe envelope fields changed')
    require(type(data['schema_version']) is int and data['schema_version']==1 and data['passed'] is True,
            'invalid direct probe envelope')
    require(all(type(data[key]) is str and data[key] for key in ('package','executable','prefix'))
            and type(data['sys_path']) is list and all(type(path) is str for path in data['sys_path']),
            'invalid direct probe runtime observations')
    require(same_json(data['identity'],dict(provider_id='deepseek',api_version=1,plugin_version='1.0.0',description_schema='queuetie.deepseek.model.v1')),
            'wrong direct probe identity')
    require(data['examples']==list(PLUGIN_EXAMPLES), 'plugin example drift')
    expected={c['id']:c for c in CASES}
    require(Counter(c['id'] for c in data['cases'])==Counter(expected.keys()), 'incomplete direct corpus')
    for row in data['cases']:
        case=expected[row['id']]
        require(set(row)=={'id','passed','accepted','actual','diagnostics'}, 'direct case fields changed')
        require(row['passed'] is True and row['accepted'] is case['accepted'], 'direct outcome mismatch')
        if case['accepted']:
            require(same_json(row['actual'],case['expected']),'direct positive JSON changed')
            expected_diagnostics = [dict(code=code,message=MESSAGES[code],severity='warning')
                                    for code in case['expected']['diagnostic_codes']]
        else:
            exp=case['expected'];actual=row['actual']
            require(same_json(actual,dict(error_kind=exp['error_kind'],code=exp['code'],message=MESSAGES[exp['code']],
                diagnostic_message=MESSAGES[exp['code']])), 'direct error values changed')
            expected_diagnostics = [dict(code=exp['code'],message=MESSAGES[exp['code']],severity='error')]
        require(same_json(row['diagnostics'],expected_diagnostics), 'direct diagnostic values changed')
    folder=ROOT/'src/queuetie/provider_plugins'
    expected_files=('__init__.py','deepseek.py','deepseek.provider.json','deepseek_data/capabilities.json',
                    'deepseek_data/description-schema.json','deepseek_data/sources.json')
    expected_data={name:dict(sha256=hashlib.sha256((folder/name).read_bytes()).hexdigest(),size=(folder/name).stat().st_size)
                   for name in expected_files}
    require(same_json(data['package_data'],expected_data),'packaged provider/data bytes differ from delivered source')
    require(set(data['vendor_sdk_present'])=={'deepseek','deepseek_sdk','openai','anthropic','litellm'} and
            all(type(v) is bool for v in data['vendor_sdk_present'].values()), 'invalid vendor SDK observations')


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
    strict_json(data)
    report=data['conformance']
    suite=json.loads(Path(suite_path).read_text())
    require(report['passed'] is True and report['complete'] is True and report['stopped_reason'] is None, 'incomplete conformance')
    require(same_json([report['repeats'],report['expected_cases']],[2,len(suite['cases'])]), 'conformance plan mismatch')
    require(same_json(report['executed_attempts'],2*len(suite['cases'])), 'missing worker attempts')
    require(same_json(report['expected_identity'],suite['identity']) and report['scope']=='finite_offline_corpus_not_a_purity_proof'
            and report['persistent_changes'] is False, 'wrong corpus identity/scope')
    expected_suite_hash=hashlib.sha256(json.dumps(suite,sort_keys=True,ensure_ascii=True,separators=(',',':')).encode()).hexdigest()
    require(report['suite_sha256']==expected_suite_hash, 'suite fingerprint mismatch')
    expected={c['id']:c for c in suite['cases']}
    require(Counter(c['id'] for c in report['cases'])==Counter(expected.keys()), 'missing/duplicate conformance cases')
    pids=[]
    for case in report['cases']:
        require(case['passed'] is True and case['complete'] is True and case['issues']==[], 'failed conformance case')
        require(len(case['runs'])==2 and len({r['result_sha256'] for r in case['runs']})==1, 'non-deterministic result')
        case_expected=expected[case['id']]
        wire=dict(model_override=dict(provider='deepseek',spec=case_expected['spec']),model_resolution=dict(
            **case_expected['expect'], validation_scope='local',
            plugin=dict(provider='deepseek',api_version=1,version='1.0.0'),description_schema='queuetie.deepseek.model.v1'))
        expected_digest=hashlib.sha256(json.dumps(wire,sort_keys=True,ensure_ascii=True,separators=(',',':')).encode()).hexdigest()
        for index,row in enumerate(case['runs'],1):
            require(same_json(row['repetition'],index) and same_json(row['identity'],suite['identity']), 'wrong repetition or identity')
            require((row['status'],row['reason'])==(case_expected['expect']['status'],case_expected['expect']['reason']),
                    'wrong recorded outcome')
            require(row['result_sha256']==expected_digest, 'recorded result hash does not match full expected JSON')
            require(row['matched'] is True and row['mismatch_fields']==[], 'worker JSON mismatch')
            require(same_json([row['stdout_bytes'],row['stderr_bytes'],row['worker_returncode']],[0,0,0]), 'worker chatter/failure')
            require(type(row['worker_pid']) is int and row['worker_pid']>0, 'invalid worker PID')
            pids.append(row['worker_pid'])
    require(len(pids)==len(set(pids)), 'worker reused in public conformance')
    return pids


def run_scenario(command, root, *, env=None, python=None, startup_directory=None, report_path=None):
    w=DeepSeekWorkflow(command,root,env=env,python=python,startup_directory=startup_directory,report_path=report_path)
    run=w.run
    def describe(raw, *, config=None, strict=True, project=True, **kwargs):
        code=expected_exit(raw,config) if strict else 0
        data=run('model','describe','--provider','deepseek','--spec',raw,*(['--strict'] if strict else []),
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
                require(same_json(first['model_resolution'][field],second['model_resolution'][field]), 'unstable repeated '+field)
            w.report['example_ids'].append(name)
        w.check('documented-examples')
        inline=describe(RAW,project=False,label='inline-exact')
        path=w.cwd/'request Ω.txt';path.write_bytes(RAW.encode('utf-8'))
        for label,arg in (('file-exact',path),('stdin-exact','-')):
            result=run('model','describe','--provider','deepseek','--spec-file',arg,'--strict',project=False,
                       raw=RAW.encode() if arg=='-' else None,readonly=True,label=label)
            check_resolution(result,RAW)
            require(same_json(result['model_resolution']['description'],inline['model_resolution']['description']), 'input forms differ')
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
            data=run('add',task,'--title','DeepSeek '+name,'--model-provider','deepseek','--model-spec',raw,
                     '--model-validation','required',expected=code,label='author-'+name)
            check_resolution(resolution_row(data,error=bool(code),authoring=True),raw)
            if code:
                require(before==w.tracker(), 'rejected authoring published files');rejected+=1
                # Explicit skip preserves even malformed provider syntax; ordinary
                # raw inspection is deliberately independent of interpretation.
                run('add',task,'--title','Unchecked '+name,'--model-provider','deepseek','--model-spec',raw,
                    '--model-validation','skip',ordinary=True,label='skip-'+name)
            raw_view=run('status',task,ordinary=True,readonly=True,label='raw-'+name)
            require(raw_view['model_override']==dict(provider='deepseek',spec=raw), 'raw task changed')
            inspected=run('status',task,'--resolve-model',readonly=True,label='resolved-'+name)
            check_resolution(inspected,raw)
        w.check('task-authoring-inspection');w.check('rejected-authoring-unchanged',rejected==sum(bool(expected_exit(raw)) for _,raw in EXAMPLES))
        w.check('skipped-raw-invalid');w.phase_done()

        w.phase='configuration'
        config={'unknown_model_policy':'reject'};w.configure(settings=config)
        describe(UNKNOWN,config=config,label='unknown-reject')
        describe(EXAMPLES[0][1],config=config,label='known-under-reject')
        describe(dict(EXAMPLES)['aliases'],config=config,label='alias-under-reject')
        describe(dict(EXAMPLES)['ultra'],config=config,label='unverified-under-reject')
        describe(dict(EXAMPLES)['historical'],config=config,label='historical-under-reject')
        describe(UNKNOWN,project=False,label='standalone-ignores-project')
        before=w.tracker()
        error=run('edit','01.01','--model-provider','deepseek','--model-spec',UNKNOWN,
                  '--model-validation','required',expected=2,label='unknown-edit-rejected')
        check_resolution(resolution_row(error,error=True,authoring=True),UNKNOWN,config)
        require(before==w.tracker(),'rejected policy edit changed tracker')
        w.check('unknown-policy');w.check('explicit-root-only')
        for name,settings in [('wrong-policy',{'unknown_model_policy':'bad'}),('wrong-type',{'unknown_model_policy':1}),
                              ('unknown-setting',{'model':'bad'})]:
            w.configure(settings=settings)
            describe(EXAMPLES[0][1],config=settings,label='config-'+name)
            before=w.tracker()
            error=run('edit','01.01','--model-provider','deepseek','--model-spec',RAW,
                      '--model-validation','required',expected=2,label='config-edit-'+name)
            check_resolution(resolution_row(error,error=True,authoring=True),RAW,settings)
            require(before==w.tracker(),'invalid configuration published an edit')
        w.configure(malformed=True)
        error=run('model','describe','--provider','deepseek','--spec',EXAMPLES[0][1],'--strict',
                  expected=2,readonly=True,label='malformed-toml')
        require(error['code']=='invalid_data',
                'malformed config had wrong error')
        w.configure();w.check('malformed-config');w.phase_done()

        w.phase='bindings'
        inventory=run('providers','list','--provider','deepseek',metadata=True,readonly=True,label='bundled-inventory')
        candidates=inventory['candidates']
        require(len(candidates)==1 and inventory['metadata_only'], 'bundled discovery not unique/metadata-only')
        bundled=candidates[0]['candidate']['candidate_id']
        package=Path(w.report['package'])/'provider_plugins'
        for relative in ('deepseek.py','deepseek.provider.json','deepseek_data'):
            target=w.plugins/relative
            if (package/relative).is_dir():shutil.copytree(package/relative,target)
            else:shutil.copyfile(package/relative,target)
        inventory=run('providers','list','--provider','deepseek',metadata=True,readonly=True,label='duplicate-inventory')
        external=next(c['candidate']['candidate_id'] for c in inventory['candidates'] if c['candidate']['source']=='file')
        data=run('model','describe','--provider','deepseek','--spec',EXAMPLES[0][1],readonly=True,label='untrusted-copy-not-selected')
        check_resolution(data,EXAMPLES[0][1])
        w.configure(binding=bundled)
        describe(RAW,label='bundled-binding')
        w.check('explicit-bundled-binding')
        w.configure(binding=external)
        data=run('model','describe','--provider','deepseek','--spec',RAW,readonly=True,label='external-untrusted')
        require(data['model_resolution']['reason']=='provider_untrusted', 'external copy inherited bundled trust')
        before=w.tracker()
        error=run('edit','01.01','--model-provider','deepseek','--model-spec',RAW,
                  '--model-validation','required',expected=2,label='external-required-untrusted')
        require(error['code']=='model_validation_failed' and before==w.tracker(),'untrusted edit published')
        review=run('providers','show','deepseek','--candidate',external,'--review',metadata=True,readonly=True,label='external-review')['artifact']
        run('providers','approve','deepseek','--candidate',external,'--fingerprint',review['fingerprint'],
            metadata=True,label='external-approve')
        w.check('external-trust')
        w.configure()
        ambiguous=run('model','describe','--provider','deepseek','--spec',RAW,readonly=True,label='approved-ambiguous')
        require(ambiguous['model_resolution']['reason']=='provider_ambiguous', 'trusted duplicates were silently prioritized')
        w.configure(binding=external)
        result=run('model','describe','--provider','deepseek','--spec',RAW,'--strict',readonly=True,label='external-approved')
        check_resolution(result,RAW,source='file')
        w.check('explicit-external-binding')
        # An invocation override remains distinct from the project-selected copy.
        result=run('model','describe','--provider','deepseek','--candidate',bundled,'--spec',RAW,'--strict',
                   readonly=True,label='invocation-bundled')
        check_resolution(result,RAW)
        w.configure(binding=bundled,disabled=(bundled,))
        inventory=run('providers','list','--provider','deepseek',metadata=True,readonly=True,label='disabled-inventory')
        disabled=next(c for c in inventory['candidates'] if c['candidate']['candidate_id']==bundled)
        require(disabled['disabled'] is True and disabled['eligible'] is False, 'disabled bundled candidate disappeared or stayed eligible')
        data=run('model','describe','--provider','deepseek','--spec',RAW,readonly=True,label='disabled-bundled')
        require(data['model_resolution']['reason']=='provider_disabled','disabled binding silently fell back')
        before=w.tracker()
        error=run('edit','01.01','--model-provider','deepseek','--model-spec',RAW,
                  '--model-validation','required',expected=2,label='disabled-required')
        require(error['code']=='model_validation_failed' and before==w.tracker(),'disabled edit published')
        w.check('disabled-binding')
        w.configure(binding=external)
        resource=w.plugins/'deepseek_data/capabilities.json'
        original=resource.read_bytes()
        resource.write_bytes(original+b'\n')
        data=run('model','describe','--provider','deepseek','--spec',RAW,readonly=True,label='external-stale')
        require(data['model_resolution']['reason']=='provider_artifact_error','changed external bytes retained approval')
        before=w.tracker()
        error=run('edit','01.01','--model-provider','deepseek','--model-spec',RAW,
                  '--model-validation','required',expected=2,label='external-stale-required')
        require(error['code']=='model_validation_failed' and before==w.tracker(),'stale artifact edit published')
        resource.write_bytes(original)
        result=run('model','describe','--provider','deepseek','--spec',RAW,'--strict',readonly=True,label='external-restored')
        check_resolution(result,RAW,source='file')
        w.check('stale-artifact')
        run('providers','revoke','deepseek','--candidate',external,metadata=True,label='external-revoke')
        data=run('model','describe','--provider','deepseek','--spec',RAW,readonly=True,label='external-revoked')
        require(data['model_resolution']['reason']=='provider_untrusted','revoked candidate still trusted')
        w.check('revocation')
        w.configure(binding=bundled)
        w.phase_done()

        w.phase='corpus'
        probe=w.probe(Path(__file__).with_name('deepseek_corpus_probe.py'))
        require(Counter(c['id'] for c in probe['cases'])==Counter(c['id'] for c in CASES) and
                all(c['passed'] for c in probe['cases']), 'incomplete direct corpus')
        w.check('complete-sdk-corpus');w.check('package-data')
        pids=[]
        for suite in SUITES:
            data=run('providers','check','deepseek','--suite',suite,'--timeout','300',readonly=True,label=suite.stem)
            workers=validate_conformance(data,suite);pids+=workers
            receipts=w.report['commands'][-1]['deepseek_workers']
            require(set(workers)=={r['pid'] for r in receipts}, 'corpus worker audits missing')
            w.report['corpus'].append(dict(suite=suite.name,cases=data['conformance']['expected_cases'],
                attempts=len(workers),worker_pids=workers))
        expected_attempts=2*sum(len(json.loads(suite.read_text())['cases']) for suite in SUITES)
        require(len(pids)==expected_attempts and len(set(pids))==expected_attempts,'incomplete corpus execution')
        w.check('complete-worker-corpus');w.phase_done()

        w.phase='ordinary'
        # Broken plugin/config must not make ordinary tracking depend on a model.
        (w.plugins/'deepseek.py').write_text('raise RuntimeError("must not execute")\n')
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
    # A valid in-memory object does not establish that the delivered file is
    # complete. Publish it again after validation and verify the exact readback.
    # Never leave a success flag when either receipt validation fails.
    try:
        require(scenario_passed(workflow.report), 'incomplete DeepSeek scenario receipts')
        workflow.save()
        if getattr(workflow, 'report_path', None) is not None:
            persisted=strict_json_loads(Path(workflow.report_path).read_bytes())
            require(same_json(persisted,workflow.report),
                    'persisted DeepSeek scenario differs from validated report')
            require(scenario_passed(persisted), 'incomplete persisted DeepSeek scenario receipts')
    except Exception as error:
        workflow.report.update(passed=False,status='failed',message=str(error),traceback=traceback.format_exc())
        workflow.save()
        raise


def scenario_passed(report):
    """Fail closed on missing, duplicated, malformed or unsuccessful execution."""
    try:
        strict_json(report)
        if type(report.get('schema_version')) is not int or report['schema_version']!=1:return False
        if report.get('task')!='21.03' or report.get('passed') is not True or report.get('status')!='passed':return False
        if report['phases']!=list(PHASES) or Counter(report['checks'])!=Counter(CHECKS):return False
        if report['example_ids']!=[name for name,_ in EXAMPLES] or report['guard_removed'] is not True:return False
        commands=report['commands'];labels=[r['label'] for r in commands]
        plan=command_plan();expectations=command_expectations()
        if labels!=[label for phase in PHASES for label in plan[phase]]:return False
        if [r['phase'] for r in commands]!=[phase for phase in PHASES for _ in plan[phase]]:return False
        if len(labels)!=len(set(labels)):return False
        if report['barriers'] or [r['control'] for r in report['controls']]!=list(CONTROLS):return False
        if not set(report['environment_keys'])<=HOST_ENV_KEYS:return False
        tokens=[]
        for row in commands+report['controls']:
            g=row['guard']
            if type(row['exit_code']) is not int or type(row['expected']) is not int:return False
            if not g or g['pid']!=row['pid'] or g['active'] is not True or g['network_blocked'] is not True:return False
            if type(row['pid']) is not int or row['pid']<=0 or type(g['pid']) is not int:return False
            if type(g['token']) is not str or not g['token']:return False
            if not set(g['environment_keys'])<=HOST_ENV_KEYS:return False
            tokens.append(g['token'])
            if g['ordinary'] is not row['ordinary'] or g['metadata_only'] is not row['metadata_only']:return False
            if g['package']!=report['package'] or row['exit_code']!=row['expected']:return False
            if row.get('control'):
                if row['command'] is not None or row['expected']!=1:return False
                if not any(a['kind']==row['control'] and a['pid']==row['pid'] and a['token']==g['token'] for a in row['attempts']):return False
                continue
            if (row['command'],row['expected'])!=expectations[row['label']]:return False
            if row['attempts'] or row['phase'] not in PHASES:return False
            if row.get('readonly') and row.get('readonly_preserved') is not True:return False
            if (row['ordinary'] or row['metadata_only']) and (row.get('provider_free_verified') is not True or row['deepseek_workers']):return False
            text=row['stderr' if row['exit_code'] else 'stdout']
            if row['stdout' if row['exit_code'] else 'stderr'] or not text.endswith('\n') or text.endswith('\n\n'):return False
            if any(ord(c)<32 and c not in '\r\n' or ord(c)>126 for c in text):return False
            doc=strict_json_loads(text)
            key='error' if row['exit_code'] else 'data'
            if set(doc)!={'schema_version','command','ok','exit_code',key}:return False
            if doc['schema_version']!=1 or type(doc['schema_version']) is not int or doc['command']!=row['command']:return False
            if doc['ok'] is not (row['exit_code']==0) or type(doc['exit_code']) is not int or doc['exit_code']!=row['exit_code']:return False
            if row['exit_code'] and doc['error']['code']!=('invalid_data' if row['label']=='malformed-toml' else 'model_validation_failed'):return False
            observed_workers=semantic_document(row['label'],doc,g)
            receipt_pids=[r['pid'] for r in row['deepseek_workers']]
            if len(receipt_pids)!=len(set(receipt_pids)):return False
            if row['phase']!='corpus' and observed_workers!=set(receipt_pids):return False
            if not (row['ordinary'] or row['metadata_only']) and row['label'].startswith(('standalone-','repeat-','author-','resolved-')):
                # These are all provider attempts, not transport/config failures.
                if not observed_workers:return False
            for worker in row['deepseek_workers']:
                if worker['controls']!=list(WORKER_CONTROLS) or worker['active'] is not True or worker['token']!=g['token']:return False
                if type(worker['pid']) is not int or worker['pid']<=0 or not set(worker['environment_keys'])<=WORKER_ENV_KEYS:return False
        if len(tokens)!=len(set(tokens)):return False
        if len(report['probes'])!=1:return False
        probe=report['probes'][0]
        if type(probe['exit_code']) is not int or probe['exit_code']!=0 or probe['stderr'] or probe['attempts'] or probe['guard']['active'] is not True:return False
        if type(probe['pid']) is not int or probe['pid']<=0 or type(probe['guard']['pid']) is not int:return False
        if probe['guard']['pid']!=probe['pid'] or probe['guard']['package']!=report['package'] or probe['guard']['network_blocked'] is not True:return False
        if type(probe['guard']['token']) is not str or not probe['guard']['token'] or probe['guard']['token'] in tokens:return False
        if probe['guard']['ordinary'] is not False or probe['guard']['metadata_only'] is not False:return False
        if not set(probe['guard']['environment_keys'])<=HOST_ENV_KEYS:return False
        data=probe['result']
        if not same_json(data,strict_json_loads(probe['stdout'])) or data['passed'] is not True or data['package']!=report['package']:return False
        if data['executable']!=probe['guard']['executable'] or data['prefix']!=probe['guard']['prefix']:return False
        if Counter(c['id'] for c in data['cases'])!=Counter(c['id'] for c in CASES) or not all(c['passed'] for c in data['cases']):return False
        validate_probe(data)
        if [r['suite'] for r in report['corpus']]!=[p.name for p in SUITES]:return False
        all_corpus_pids=[]
        for entry,suite in zip(report['corpus'],SUITES):
            row=next(r for r in commands if r['label']==suite.stem)
            pids=validate_conformance(strict_json_loads(row['stdout'])['data'],suite)
            if pids!=entry['worker_pids'] or set(pids)!={r['pid'] for r in row['deepseek_workers']}:return False
            if not same_json([entry['cases'],entry['attempts']],[len(pids)//2,len(pids)]):return False
            all_corpus_pids.extend(pids)
        if len(all_corpus_pids)!=len(set(all_corpus_pids)):return False
        return True
    except (KeyError,ValueError,TypeError,AttributeError,StopIteration,RecursionError):
        return False
