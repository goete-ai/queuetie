"""17.03 public-CLI qualification support; disposable audit hooks, never runtime policy."""
from __future__ import annotations

import json
from pathlib import Path
import subprocess

from codex_provider_support import WORKER_GUARD, MESSAGES
from model_cli_workflow_support import Workflow, STARTUP, require
from codex_grammar_contract import interpret_spec, ContractViolation, validate_description

EXAMPLES = (
    ('bare', 'gpt-5.2-codex'),
    ('effort', '{"model":"gpt-5.2-codex","model_reasoning_effort":"high"}'),
    ('unverified', '{"model":"gpt-5.2","model_reasoning_summary":"none","model_verbosity":"low"}'),
    ('unknown', 'vendor/future-model:revision-7'),
    ('invalid-token', 'bad!'),
    ('duplicate', '{"model":"gpt-5.2-codex","model":"gpt-5.2"}'),
    ('unsupported', '{"model":"gpt-5.2-codex","model_reasoning_effort":"none"}'),
    ('wrong-type', '{"model":"gpt-5.2-codex","model_verbosity":null}'),
)
RAW = ' \r\n' + EXAMPLES[1][1] + '\t '
WORKER_CONTROLS = ('environment', 'network', 'file', 'process')

# Positive controls run in the actual -I -S worker before importing the real,
# captured Codex plugin. The receipt is written with the guard briefly inactive,
# not to plugin stdout/stderr. Source and captured provider/data bytes are intact.
# This is finite test instrumentation, not an operating-system sandbox.
def worker_hook(folder: Path, token: str) -> str:
    replacement = '''_guard_active = False
        _receipt = _gp.Path(RECEIPT_FOLDER) / (RECEIPT_TOKEN+'-'+str(_go.getpid())+'-worker.json')
        _receipt.write_text(__import__('json').dumps(dict(pid=_go.getpid(), token=RECEIPT_TOKEN,
            controls=['environment','network','file','process'], active=True)))
        _guard_active = True'''
    replacement = replacement.replace('RECEIPT_FOLDER', repr(str(folder))).replace('RECEIPT_TOKEN', repr(token))
    old = "_go.write(2, b'codex-offline-controls:environment,network,file,process\\n')"
    require(WORKER_GUARD.count(old)==1, 'worker guard instrumentation boundary changed')
    return WORKER_GUARD.replace(old, replacement)


def check_resolution(value: dict, raw: str, config: dict | None = None, *, source='bundled') -> None:
    """Independently compare every semantic description field, not just status."""
    config = {} if config is None else config
    require(value['model_override']==dict(provider='codex', spec=raw), 'raw model pair changed')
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
    require(resolution['plugin']==dict(provider='codex',api_version=1,version='1.0.0') and
            resolution['description_schema']=='queuetie.codex.model.v1' and resolution['validation_scope']=='local',
            'incorrect plugin identity or scope')
    for diagnostic in resolution['diagnostics']:
        if diagnostic['code'].startswith('codex.'):
            require(diagnostic==dict(code=diagnostic['code'],message=MESSAGES[diagnostic['code']],
                    severity='warning' if resolution['status']=='valid' else 'error'), 'incorrect diagnostic value')
    # Successful and expected-error workers both retain identity/provenance.
    provenance = resolution['provenance']
    require(provenance['source']==source, 'wrong selected source')
    worker=provenance['worker']
    require(type(worker['pid']) is int and worker['pid']>0 and worker['returncode']==0, 'worker missing or failed')
    require(worker['cleanup']['leader_reaped'] and not worker['cleanup']['errors'], 'worker cleanup incomplete')
    authorization = provenance['authorization']
    require(authorization['provider']=='codex' and authorization['trusted'] is True,
            'provider authorization missing')
    require(authorization['scope']==('bundled_installation' if source=='bundled' else 'pinned_artifact'),
            'wrong authorization scope')
    require(authorization['candidate_id'].startswith('bundled:' if source=='bundled' else 'file:'),
            'wrong authorized candidate')
    # Host return values must be plain finite, round-trippable JSON as well.
    require(json.loads(json.dumps(value,ensure_ascii=True,allow_nan=False))==value, 'non-JSON result')


class CodexWorkflow(Workflow):
    """Reuse real command receipts/cleanup; remove the generic synthetic provider."""
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for path in self.plugins.iterdir():
            path.unlink()
        self.user_config.write_text('schema=1\n[providers.limits]\ntimeout_seconds=60\n')
        self.configure()
        self.report.update(task='17.03', probes=[], corpus=[], example_ids=[])
        # The callback is host-side instrumentation only. The production provider
        # continues to be loaded from the authorized immutable captured artifact.
        suffix = '''
if 'QT_WORKFLOW_POLICY' in os.environ and _policy.get('codex_worker_guard'):
    from queuetie import provider_worker as _cw
    _cw_command = _cw._worker_command
    def _codex_command(*args):
        result = _cw_command(*args)
        i = result.index('-c')+1
        marker = 'from queuetie.provider_worker_process import main\\n'
        if result[i].count(marker)!=1: raise RuntimeError('worker bootstrap changed')
        result[i] = result[i].replace(marker, marker + _policy['codex_worker_code'] + '\\n')
        return result
    _cw._worker_command = _codex_command
'''
        self.hook.write_text(STARTUP+suffix)
        self.save()

    def configure(self, *, settings=None, binding=None, malformed=False):
        text='schema=1\n[providers.discovery]\ninclude_user=false\ninclude_entry_points=false\ndirectories=["plugins"]\n'
        if binding is not None:
            text+='[providers.bindings]\ncodex='+json.dumps(binding)+'\n'
        if settings is not None:
            text+='[providers.settings.codex]\n'
            for k,v in settings.items():
                text+=k+'='+json.dumps(v)+'\n'
        self.config.write_text('schema=1\n[providers\n' if malformed else text)

    def policy(self, **kwargs):
        result=super().policy(**kwargs)
        active=not result['ordinary'] and not result['metadata_only']
        result.update(codex_worker_guard=active)
        if active:
            result['codex_worker_code']=worker_hook(self.audit,result['token'])
        return result

    def finish(self, *args, **kwargs):
        result=super().finish(*args, **kwargs)
        target='controls' if kwargs.get('control') else 'commands'
        row=self.report[target][-1]
        token=kwargs['policy']['token']
        receipts=[json.loads(p.read_text()) for p in sorted(self.audit.glob(token+'-*-worker.json'))]
        row['codex_workers']=receipts
        require(all(r['token']==token and r['controls']==list(WORKER_CONTROLS) and r['active'] is True for r in receipts),
                'incomplete Codex worker controls')
        if row['ordinary'] or row['metadata_only']:
            require(not receipts, 'metadata/ordinary command started a Codex worker')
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
