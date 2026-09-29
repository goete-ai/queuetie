"""18.03 public-CLI qualification support; disposable audit hooks, never runtime policy."""
from __future__ import annotations

import json
import hashlib
from pathlib import Path
import subprocess

from claude_provider_support import WORKER_GUARD, MESSAGES, ROOT
from model_cli_workflow_support import Workflow, STARTUP, require
from claude_grammar_contract import interpret_spec, ContractViolation, validate_description

# The first six entries are exactly the provider's public author examples.
# Additional cases cover every syntax example in PROVIDER-CLAUDE.md and the
# important Claude-only omission/mode/budget/combination distinctions.
EXAMPLES = (
    ('bare', 'claude-opus-4-6'),
    ('adaptive', '{"model":"claude-opus-4-6","effort":"high","thinking":{"type":"adaptive"}}'),
    ('manual', '{"model":"claude-haiku-4-5-20251001","thinking":{"type":"enabled","budget_tokens":4096}}'),
    ('default', 'default'),
    ('plan', 'opusplan'),
    ('unknown', 'vendor/future-model@revision-7'),
    ('effort', '{"model":"claude-opus-4-6","effort":"high"}'),
    ('disabled', '{"model":"claude-opus-4-6","thinking":{"type":"disabled"}}'),
    ('between-tools', '{"model":"claude-sonnet-5-5","effort":"high","thinking":{"type":"between_tools"}}'),
    ('deprecated', '{"model":"claude-opus-4-6","thinking":{"type":"enabled","budget_tokens":4096}}'),
    ('alias-controls', '{"model":"opus[1m]","effort":"xhigh","thinking":{"type":"adaptive"}}'),
    ('budget-maximum', '{"model":"claude-haiku-4-5-20251001","thinking":{"type":"enabled","budget_tokens":9007199254740991}}'),
    ('unknown-controls', '{"model":"vendor/future-model@revision-7","effort":"max","thinking":{"type":"disabled"}}'),
    ('invalid-token', 'bad!'),
    ('duplicate', '{"model":"claude-opus-4-6","model":"claude-sonnet-4-6"}'),
    ('unsupported', '{"model":"claude-opus-4-6","effort":"xhigh"}'),
    ('wrong-type', '{"model":"claude-opus-4-6","thinking":null}'),
    ('missing-budget', '{"model":"claude-opus-4-6","thinking":{"type":"enabled"}}'),
    ('unexpected-budget', '{"model":"claude-opus-4-6","thinking":{"type":"adaptive","budget_tokens":4096}}'),
    ('unsupported-combination', '{"model":"claude-opus-5","effort":"max","thinking":{"type":"disabled"}}'),
    ('fractional-budget', '{"model":"claude-haiku-4-5-20251001","thinking":{"type":"enabled","budget_tokens":1024.0}}'),
    ('nested-duplicate', '{"model":"claude-opus-4-6","thinking":{"type":"adaptive","type":"disabled"}}'),
    ('unknown-setting', '{"model":"claude-opus-4-6","max_tokens":4096}'),
    ('nonfinite', '{"model":"claude-opus-4-6","thinking":{"type":"enabled","budget_tokens":Infinity}}'),
    ('trailing-json', '{"model":"claude-opus-4-6"} {}'),
)
PLUGIN_EXAMPLES = tuple(raw for _, raw in EXAMPLES[:6])
UNKNOWN = dict(EXAMPLES)['unknown']
# Deliberately preserve escaped keys/values, reverse property order, CRLF and tab.
RAW = ' \r\n' + r'{"thinking":{"type":"adapti\u0076e"},"effort":"high","mo\u0064el":"claude-opus-4-6"}' + '\t '
WORKER_CONTROLS = ('environment', 'network', 'file', 'process')

# Positive controls run in the actual -I -S worker before importing the real,
# captured Claude plugin. The receipt is written with the guard briefly inactive,
# not to plugin stdout/stderr. Source and captured provider/data bytes are intact.
# This is finite test instrumentation, not an operating-system sandbox.
def worker_hook(folder: Path, token: str) -> str:
    replacement = '''_guard_active = False
        _receipt = _gp.Path(RECEIPT_FOLDER) / (RECEIPT_TOKEN+'-'+str(_go.getpid())+'-worker.json')
        _receipt.write_text(__import__('json').dumps(dict(pid=_go.getpid(), token=RECEIPT_TOKEN,
            controls=['environment','network','file','process'], active=True)))
        _guard_active = True'''
    replacement = replacement.replace('RECEIPT_FOLDER', repr(str(folder))).replace('RECEIPT_TOKEN', repr(token))
    old = "_go.write(2, b'claude-offline-controls:environment,network,file,process\\n')"
    require(WORKER_GUARD.count(old)==1, 'worker guard instrumentation boundary changed')
    return WORKER_GUARD.replace(old, replacement)


def check_resolution(value: dict, raw: str, config: dict | None = None, *, source='bundled', cached=False) -> None:
    """Independently compare every semantic description field, not just status."""
    config = {} if config is None else config
    require(value['model_override']==dict(provider='claude', spec=raw), 'raw model pair changed')
    resolution = value['model_resolution']
    try:
        expected = interpret_spec(raw, config=config)
    except ContractViolation as error:
        status = 'invalid' if error.kind=='model_spec' else 'plugin_error'
        reason = 'invalid_model_spec' if error.kind=='model_spec' else 'invalid_provider_config'
        require((resolution['status'],resolution['reason'])==(status,reason), 'wrong error classification')
        require(resolution['description'] is None, 'failure manufactured a description')
        require([d['code'] for d in resolution['diagnostics']]==[reason,error.code], 'wrong diagnostic order')
    else:
        require(resolution['status']=='valid' and resolution['reason'] is None, 'valid specification failed')
        require(resolution['description']==expected.description, 'description differs from frozen contract')
        validate_description(resolution['description'])
        require([d['code'] for d in resolution['diagnostics']]==list(expected.diagnostic_codes), 'warnings changed')
        require(all(d['severity']=='warning' for d in resolution['diagnostics']), 'warning severity changed')
    require(resolution['plugin']==dict(provider='claude',api_version=1,version='1.0.0') and
            resolution['description_schema']=='queuetie.claude.model.v1' and resolution['validation_scope']=='local',
            'incorrect plugin identity or scope')
    for diagnostic in resolution['diagnostics']:
        if diagnostic['code'].startswith('claude.'):
            require(diagnostic==dict(code=diagnostic['code'],message=MESSAGES[diagnostic['code']],
                    severity='warning' if resolution['status']=='valid' else 'error'), 'incorrect diagnostic value')
    # Successful and expected-error workers both retain identity/provenance.
    provenance = resolution['provenance']
    require(provenance['source']==source, 'wrong selected source')
    worker=provenance['worker']
    require(type(worker['pid']) is int and worker['pid']>0 and worker['returncode']==0, 'worker missing or failed')
    require(worker['cleanup']['leader_reaped'] and not worker['cleanup']['errors'], 'worker cleanup incomplete')
    authorization = provenance['authorization']
    require(authorization['provider']=='claude' and authorization['trusted'] is True,
            'provider authorization missing')
    require(authorization['scope']==('bundled_installation' if source=='bundled' else 'pinned_artifact'),
            'wrong authorization scope')
    require(authorization['candidate_id'].startswith('bundled:' if source=='bundled' else 'file:'),
            'wrong authorized candidate')
    require(set(resolution)=={'status','reason','validation_scope','plugin','description_schema',
            'description','diagnostics','provenance'}, 'resolution schema drift')
    artifact = provenance['artifact']
    folder = ROOT/'src/queuetie/provider_plugins'
    expected_files = [dict(path=name, sha256=hashlib.sha256((folder/name).read_bytes()).hexdigest(),
                           size=(folder/name).stat().st_size) for name in sorted((
        'claude.py','claude.provider.json','claude_data/capabilities.json',
        'claude_data/description-schema.json','claude_data/sources.json'))]
    require(artifact['files']==expected_files, 'captured artifact bytes differ from delivered provider')
    fingerprint = hashlib.sha256(json.dumps(dict(identity=artifact['identity'], files=artifact['files']),
        sort_keys=True, ensure_ascii=True, separators=(',',':')).encode()).hexdigest()
    require(artifact['fingerprint']==authorization['artifact_fingerprint']==fingerprint,
            'artifact/authorization fingerprint mismatch')
    selection = provenance['selection']
    candidate = selection['selected']['candidate']
    require(candidate['candidate_id']==authorization['candidate_id']==artifact['identity']['candidate_id']
            and candidate['source']==artifact['identity']['source']==source
            and candidate['provider_id']==artifact['identity']['provider']=='claude',
            'candidate identity/provenance mismatch')
    require(selection['status']=='selected' and selection['selected']['eligible'] is True and
            selection['selected']['trusted'] is True and selection['selected']['disabled'] is False,
            'ineligible candidate executed')
    require(selection['explicit_external_replacement'] is (source=='file'), 'replacement provenance changed')
    require(provenance['execution_requested'] is (not cached) and worker['phase']=='parse',
            'worker parse/cache observation not recorded')
    invocation = provenance.get('invocation')
    if invocation is not None or cached:
        require(invocation is not None and invocation['cache_hit'] is cached and
                invocation['worker_observation']==('original_execution' if cached else 'current_attempt'),
                'cache observation disagrees with actual execution')
    for stream in ('stdout','stderr'):
        require(worker[stream]==dict(complete=True, retained_bytes=0, truncated=False), 'worker stream not silent')
    require(provenance['runtime']['runtime_content_verified'] is False,
            'local runtime evidence overstated')
    # Host return values must be plain finite, round-trippable JSON as well.
    require(json.loads(json.dumps(value,ensure_ascii=True,allow_nan=False))==value, 'non-JSON result')


class ClaudeWorkflow(Workflow):
    """Reuse real command receipts/cleanup; remove the generic synthetic provider."""
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for path in self.plugins.iterdir():
            path.unlink()
        self.user_config.write_text('schema=1\n[providers.limits]\ntimeout_seconds=60\n')
        self.configure()
        self.report.update(task='18.03', probes=[], corpus=[], example_ids=[])
        # The callback is host-side instrumentation only. The production provider
        # continues to be loaded from the authorized immutable captured artifact.
        suffix = '''
if 'QT_WORKFLOW_POLICY' in os.environ and _policy.get('claude_worker_guard'):
    from queuetie import provider_worker as _cw
    _cw_command = _cw._worker_command
    def _claude_command(*args):
        result = _cw_command(*args)
        i = result.index('-c')+1
        marker = 'from queuetie.provider_worker_process import main\\n'
        if result[i].count(marker)!=1: raise RuntimeError('worker bootstrap changed')
        result[i] = result[i].replace(marker, marker + _policy['claude_worker_code'] + '\\n')
        return result
    _cw._worker_command = _claude_command
'''
        self.hook.write_text(STARTUP+suffix)
        self.save()

    def configure(self, *, settings=None, binding=None, malformed=False):
        text='schema=1\n[providers.discovery]\ninclude_user=false\ninclude_entry_points=false\ndirectories=["plugins"]\n'
        if binding is not None:
            text+='[providers.bindings]\nclaude='+json.dumps(binding)+'\n'
        if settings is not None:
            text+='[providers.settings.claude]\n'
            for k,v in settings.items():
                text+=k+'='+json.dumps(v)+'\n'
        self.config.write_text('schema=1\n[providers\n' if malformed else text)

    def policy(self, **kwargs):
        result=super().policy(**kwargs)
        active=not result['ordinary'] and not result['metadata_only']
        result.update(claude_worker_guard=active)
        if active:
            result['claude_worker_code']=worker_hook(self.audit,result['token'])
        return result

    def finish(self, *args, **kwargs):
        result=super().finish(*args, **kwargs)
        target='controls' if kwargs.get('control') else 'commands'
        row=self.report[target][-1]
        token=kwargs['policy']['token']
        receipts=[json.loads(p.read_text()) for p in sorted(self.audit.glob(token+'-*-worker.json'))]
        row['claude_workers']=receipts
        require(all(r['token']==token and r['controls']==list(WORKER_CONTROLS) and r['active'] is True for r in receipts),
                'incomplete Claude worker controls')
        if row['ordinary'] or row['metadata_only']:
            require(not receipts, 'metadata/ordinary command started a Claude worker')
        self.save()
        return result

    def run(self, *args, label=None, **kwargs):
        result=super().run(*args, **kwargs)
        row=self.report['commands'][-1]
        row['label']=label or '/'.join(map(str,args[:2]))
        self.save()
        return result

    def probe(self, script: Path):
        """Record a direct corpus execution using the actual selected interpreter."""
        policy=self.policy()
        argv=[self.python,'-B',str(script)]
        with subprocess.Popen(argv,cwd=self.cwd,env=self.environment_for(policy),stdout=subprocess.PIPE,
                              stderr=subprocess.PIPE,start_new_session=True) as p:
            try: out,err=p.communicate(timeout=90)
            except BaseException: self.kill(p); raise
        row=dict(argv=argv,cwd=str(self.cwd),exit_code=p.returncode,stdout=out.decode(),stderr=err.decode(),pid=p.pid)
        receipt=self.audit/(policy['token']+'-'+str(p.pid)+'.json')
        row['guard']=json.loads(receipt.read_text()) if receipt.exists() else None
        attempts=self.audit/(policy['token']+'-attempts.jsonl')
        row['attempts']=[json.loads(s) for s in attempts.read_text().splitlines()] if attempts.exists() else []
        self.report['probes'].append(row); self.save()
        require(p.returncode==0 and not err, 'direct corpus probe failed: '+str(row))
        require(row['guard'] and row['guard']['pid']==p.pid and row['guard']['token']==policy['token'], 'probe guard missing')
        require(not row['attempts'], 'direct corpus attempted network')
        data=json.loads(out)
        require(data['package']==self.report['package'], 'direct corpus used the wrong installation')
        row['result']=data; self.save()
        return data
