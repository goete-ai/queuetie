"""20.03 public-CLI qualification support; disposable audit hooks, never runtime policy."""
from __future__ import annotations

import json
import hashlib
import math
from pathlib import Path
import subprocess

from kimi_provider_support import WORKER_GUARD, MESSAGES, ROOT
from model_cli_workflow_support import Workflow, STARTUP, SAFE_ENV, require
from kimi_grammar_contract import interpret_spec, ContractViolation, validate_description

# The first seven entries are exactly the provider's public author examples.
# The rest qualify surface-specific controls, missing versus explicit null,
# documented conflicts and strict nested JSON failures in the workflow guide.
EXAMPLES = (
    ('bare', 'kimi-k3'),
    ('effort', '{"model":"kimi-k3","surface":"chat-completions","reasoning_effort":"max"}'),
    ('keep-null', '{"model":"kimi-k2.6","surface":"chat-completions","thinking":{"keep":null}}'),
    ('full-thinking', '{"model":"kimi-k2.7-code","surface":"chat-completions","thinking":{"type":"enabled","keep":"all"}}'),
    ('partial-thinking', '{"model":"kimi-k2.7-code","surface":"chat-completions","thinking":{"type":"enabled"}}'),
    ('symbolic', '{"model":"kimi-for-coding","surface":"code-messages","reasoning_effort":"high"}'),
    ('unknown', 'kimi-future-2099'),
    ('chat-only', '{"model":"kimi-k3","surface":"chat-completions"}'),
    ('responses-effort', '{"model":"kimi-k3","surface":"responses","reasoning_effort":"max"}'),
    ('messages-thinking', '{"model":"kimi-k3","surface":"messages","thinking":{"type":"disabled"}}'),
    ('code-chat', '{"model":"k3","surface":"code-chat-completions","reasoning_effort":"high"}'),
    ('messages-conflict', '{"model":"kimi-k2.6","surface":"messages","reasoning_effort":"high"}'),
    ('uncertain-combination', '{"model":"kimi-k2.6","surface":"chat-completions","thinking":{"type":"disabled","keep":"all"}}'),
    ('keep-only-conflict', '{"model":"kimi-k2.7-code","surface":"chat-completions","thinking":{"keep":"all"}}'),
    ('unknown-controls', '{"model":"kimi-future-2099","surface":"chat-completions","reasoning_effort":"max","thinking":{"type":"disabled","keep":null}}'),
    ('invalid-token', 'bad!'),
    ('duplicate', '{"model":"kimi-k3","model":"kimi-k2.6"}'),
    ('escaped-duplicate', r'{"model":"kimi-k3","mo\u0064el":"kimi-k3"}'),
    ('nested-duplicate', '{"model":"kimi-k2.6","surface":"chat-completions","thinking":{"keep":null,"keep":"all"}}'),
    ('nested-escaped-duplicate', r'{"model":"kimi-k2.6","surface":"chat-completions","thinking":{"type":"enabled","ty\u0070e":"enabled"}}'),
    ('unsupported', '{"model":"kimi-k2.6","surface":"chat-completions","reasoning_effort":"max"}'),
    ('unsupported-surface', '{"model":"kimi-k2.6","surface":"responses"}'),
    ('unsupported-thinking', '{"model":"kimi-k3","surface":"chat-completions","thinking":{"type":"enabled"}}'),
    ('unsupported-keep', '{"model":"kimi-k2.7-code","surface":"chat-completions","thinking":{"type":"enabled","keep":null}}'),
    ('missing-surface', '{"model":"kimi-k3","reasoning_effort":"high"}'),
    ('wrong-type', '{"model":"kimi-k2.6","surface":"chat-completions","thinking":null}'),
    ('empty-thinking', '{"model":"kimi-k2.6","surface":"chat-completions","thinking":{}}'),
    ('wrong-keep', '{"model":"kimi-k2.6","surface":"chat-completions","thinking":{"keep":"null"}}'),
    ('boolean-keep', '{"model":"kimi-k2.6","surface":"chat-completions","thinking":{"keep":false}}'),
    ('unknown-setting', '{"model":"kimi-k3","temperature":0}'),
    ('unknown-thinking', '{"model":"kimi-k2.6","surface":"chat-completions","thinking":{"budget_tokens":1024}}'),
    ('nonfinite', '{"model":"kimi-k2.6","surface":"chat-completions","thinking":{"keep":Infinity}}'),
    ('trailing-json', '{"model":"kimi-k3"} {}'),
    ('effort-alias', '{"model":"kimi-k3","surface":"chat-completions","reasoning_effort":"xhigh"}'),
    ('thinking-type', '{"model":"kimi-k2.6","surface":"chat-completions","thinking":{"type":"auto"}}'),
)
PLUGIN_EXAMPLES = tuple(raw for _, raw in EXAMPLES[:7])
UNKNOWN = dict(EXAMPLES)['unknown']
# Deliberately preserve escaped nested keys, explicit null, reverse order,
# CRLF and tab without inserting an omitted thinking.type/default value.
RAW = ' \r\n' + r'{"thinking":{"ke\u0065p":null},"surface":"chat-completions","mo\u0064el":"kimi-k2.6"}' + '\t '
WORKER_CONTROLS = ('environment', 'network', 'file', 'process')
# macOS adds __CF_USER_TEXT_ENCODING to every process, even under env -i; it
# carries no credential and the worker allowlist cannot withhold it.
WORKER_ENV_KEYS = frozenset({'HOME', 'TMPDIR', 'PATH', 'LANG', 'LC_CTYPE', '__CF_USER_TEXT_ENCODING'})
HOST_ENV_KEYS = SAFE_ENV | frozenset({
    '__CF_USER_TEXT_ENCODING',  # macOS-injected, see WORKER_ENV_KEYS
    'HOME', 'XDG_CONFIG_HOME', 'XDG_STATE_HOME', 'PIP_NO_INDEX',
    'PIP_DISABLE_PIP_VERSION_CHECK', 'PIP_CONFIG_FILE', 'PYTHONNOUSERSITE',
    'PYTHONDONTWRITEBYTECODE', 'GIT_CONFIG_NOSYSTEM', 'GIT_CONFIG_GLOBAL',
    'QT_WORKFLOW_POLICY', 'VIRTUAL_ENV', 'PWD', 'SHLVL', '_',
})


def strict_json(value):
    """Canonical, finite JSON with exact types and valid scalar Unicode only."""
    def check(item):
        if item is None or type(item) in (bool, int):
            return
        if type(item) is float:
            require(math.isfinite(item), 'nonfinite JSON number')
        elif type(item) is str:
            require(not any(0xD800 <= ord(c) <= 0xDFFF for c in item), 'surrogate JSON string')
        elif type(item) is list:
            for child in item: check(child)
        elif type(item) is dict:
            for key, child in item.items():
                require(type(key) is str, 'non-string JSON key')
                check(key); check(child)
        else:
            raise ValueError('non-JSON value')
    check(value)
    return json.dumps(value, ensure_ascii=True, sort_keys=True, separators=(',', ':'), allow_nan=False)


def strict_json_loads(text):
    """Do not let duplicate members or nonfinite literals vanish in evidence."""
    def pairs(items):
        result = {}
        for key, value in items:
            require(key not in result, 'duplicate JSON member')
            result[key] = value
        return result
    def nonfinite(value):
        raise ValueError('nonfinite JSON literal: '+value)
    value = json.loads(text, object_pairs_hook=pairs, parse_constant=nonfinite)
    strict_json(value)
    return value


def same_json(actual, expected):
    """Python equality alone equates false/0 and integer/float values."""
    return strict_json(actual) == strict_json(expected)


# Positive controls run in the actual -I -S worker before importing the real,
# captured Kimi plugin. The receipt is written with the guard briefly inactive,
# not to plugin stdout/stderr. Source and captured provider/data bytes are intact.
# This is finite test instrumentation, not an operating-system sandbox.
def worker_hook(folder: Path, token: str) -> str:
    replacement = '''_guard_active = False
        _receipt = _gp.Path(RECEIPT_FOLDER) / (RECEIPT_TOKEN+'-'+str(_go.getpid())+'-worker.json')
        _receipt.write_text(__import__('json').dumps(dict(pid=_go.getpid(), token=RECEIPT_TOKEN,
            controls=['environment','network','file','process'], active=True,
            environment_keys=sorted(_go.environ))))
        _guard_active = True'''
    replacement = replacement.replace('RECEIPT_FOLDER', repr(str(folder))).replace('RECEIPT_TOKEN', repr(token))
    old = "_go.write(2, b'kimi-offline-controls:environment,network,file,process\\n')"
    require(WORKER_GUARD.count(old)==1, 'worker guard instrumentation boundary changed')
    return WORKER_GUARD.replace(old, replacement)


def check_resolution(value: dict, raw: str, config: dict | None = None, *, source='bundled', cached=False) -> None:
    """Independently compare every semantic description field, not just status."""
    config = {} if config is None else config
    strict_json(value)
    require(same_json(value['model_override'],dict(provider='kimi', spec=raw)), 'raw model pair changed')
    resolution = value['model_resolution']
    try:
        expected = interpret_spec(raw, config=config)
    except ContractViolation as error:
        status = 'invalid' if error.kind=='model_spec' else 'plugin_error'
        reason = 'invalid_model_spec' if error.kind=='model_spec' else 'invalid_provider_config'
        require((resolution['status'],resolution['reason'])==(status,reason), 'wrong error classification')
        require(resolution['description'] is None, 'failure manufactured a description')
        expected_diagnostics = [dict(code=code, message=MESSAGES[error.code], severity='error')
                                for code in (reason,error.code)]
    else:
        require(resolution['status']=='valid' and resolution['reason'] is None, 'valid specification failed')
        require(same_json(resolution['description'],expected.description), 'description differs from frozen contract')
        validate_description(resolution['description'])
        expected_diagnostics = [dict(code=code,message=MESSAGES[code],severity='warning')
                                for code in expected.diagnostic_codes]
    require(same_json(resolution['diagnostics'],expected_diagnostics), 'diagnostic fields or order changed')
    require(same_json(resolution['plugin'],dict(provider='kimi',api_version=1,version='1.0.0')) and
            resolution['description_schema']=='queuetie.kimi.model.v1' and resolution['validation_scope']=='local',
            'incorrect plugin identity or scope')
    # Successful and expected-error workers both retain identity/provenance.
    provenance = resolution['provenance']
    require(provenance['source']==source, 'wrong selected source')
    settings_fingerprint=hashlib.sha256(strict_json(dict(schema_version=1,provider='kimi',settings=config)).encode()).hexdigest()
    require(provenance['configuration']['provider_settings_fingerprint']==settings_fingerprint,
            'provider configuration fingerprint does not identify explicit settings')
    worker=provenance['worker']
    require(type(worker['pid']) is int and worker['pid']>0 and type(worker['returncode']) is int
            and worker['returncode']==0, 'worker missing or failed')
    require(worker['cleanup']['leader_reaped'] is True and worker['cleanup']['errors']==[], 'worker cleanup incomplete')
    authorization = provenance['authorization']
    require(authorization['provider']=='kimi' and authorization['trusted'] is True,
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
        'kimi.py','kimi.provider.json','kimi_data/capabilities.json',
        'kimi_data/description-schema.json','kimi_data/sources.json'))]
    require(same_json(artifact['files'],expected_files), 'captured artifact bytes differ from delivered provider')
    fingerprint = hashlib.sha256(json.dumps(dict(identity=artifact['identity'], files=artifact['files']),
        sort_keys=True, ensure_ascii=True, separators=(',',':')).encode()).hexdigest()
    require(artifact['fingerprint']==authorization['artifact_fingerprint']==fingerprint,
            'artifact/authorization fingerprint mismatch')
    selection = provenance['selection']
    candidate = selection['selected']['candidate']
    require(candidate['candidate_id']==authorization['candidate_id']==artifact['identity']['candidate_id']
            and candidate['source']==artifact['identity']['source']==source
            and candidate['provider_id']==artifact['identity']['provider']=='kimi',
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
        require(same_json(worker[stream],dict(complete=True, retained_bytes=0, truncated=False)), 'worker stream not silent')
    require(provenance['runtime']['runtime_content_verified'] is False,
            'local runtime evidence overstated')
    # Host return values must be plain finite, round-trippable JSON as well.
    require(same_json(strict_json_loads(strict_json(value)),value), 'non-JSON result')


class KimiWorkflow(Workflow):
    """Reuse real command receipts/cleanup; remove the generic synthetic provider."""
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for path in self.plugins.iterdir():
            path.unlink()
        self.user_config.write_text('schema=1\n[providers.limits]\ntimeout_seconds=60\n')
        self.configure()
        self.report.update(task='20.03', probes=[], corpus=[], example_ids=[])
        # The callback is host-side instrumentation only. The production provider
        # continues to be loaded from the authorized immutable captured artifact.
        suffix = '''
if 'QT_WORKFLOW_POLICY' in os.environ and _policy.get('kimi_worker_guard'):
    from queuetie import provider_worker as _cw
    _cw_command = _cw._worker_command
    def _kimi_command(*args):
        result = _cw_command(*args)
        i = result.index('-c')+1
        marker = 'from queuetie.provider_worker_process import main\\n'
        if result[i].count(marker)!=1: raise RuntimeError('worker bootstrap changed')
        result[i] = result[i].replace(marker, marker + _policy['kimi_worker_code'] + '\\n')
        return result
    _cw._worker_command = _kimi_command
'''
        self.hook.write_text(STARTUP+suffix)
        self.save()

    def configure(self, *, settings=None, binding=None, disabled=(), malformed=False):
        text='schema=1\n[providers]\ndisabled_candidates='+json.dumps(list(disabled))+'\n'
        text+='[providers.discovery]\ninclude_user=false\ninclude_entry_points=false\ndirectories=["plugins"]\n'
        if binding is not None:
            text+='[providers.bindings]\nkimi='+json.dumps(binding)+'\n'
        if settings is not None:
            text+='[providers.settings.kimi]\n'
            for k,v in settings.items():
                text+=k+'='+json.dumps(v)+'\n'
        self.config.write_text('schema=1\n[providers\n' if malformed else text)

    def policy(self, **kwargs):
        result=super().policy(**kwargs)
        active=not result['ordinary'] and not result['metadata_only']
        result.update(kimi_worker_guard=active)
        if active:
            result['kimi_worker_code']=worker_hook(self.audit,result['token'])
        return result

    def finish(self, *args, **kwargs):
        result=super().finish(*args, **kwargs)
        target='controls' if kwargs.get('control') else 'commands'
        row=self.report[target][-1]
        token=kwargs['policy']['token']
        receipts=[strict_json_loads(p.read_text()) for p in sorted(self.audit.glob(token+'-*-worker.json'))]
        row['kimi_workers']=receipts
        require(all(r['token']==token and r['controls']==list(WORKER_CONTROLS) and r['active'] is True
                    and set(r['environment_keys'])<=WORKER_ENV_KEYS for r in receipts),
                'incomplete Kimi worker controls')
        if row['ordinary'] or row['metadata_only']:
            require(not receipts, 'metadata/ordinary command started a Kimi worker')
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
        data=strict_json_loads(out)
        require(data['package']==self.report['package'], 'direct corpus used the wrong installation')
        row['result']=data; self.save()
        return data
