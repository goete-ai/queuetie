"""16.05 public commands and real Bash asset, shared across installation modes."""
from __future__ import annotations

import json
import os
import shlex
from pathlib import Path
import subprocess

PLUGIN = '''import os, sys
from queuetie.provider_api import ModelSpecResult, Diagnostic
print("PRIVATE-PLUGIN-CHATTER")
print("PRIVATE-PLUGIN-STDERR", file=sys.stderr)
class Plugin:
 api_version=1
 provider_id="display"
 plugin_version="1.0"
 description_schema="display.presentation.v1"
 def parse_model_spec(self, raw_spec, *, config):
  if raw_spec == "crash": raise RuntimeError("PRIVATE-EXCEPTION-TEXT")
  return ModelSpecResult({"raw":raw_spec,"ambient_credential_present":"OPENAI_API_KEY" in os.environ},
    diagnostics=(Diagnostic("notice","warning \\x1b[31m\\x85\\u202e\\u2028","warning"),))
plugin=Plugin()
'''
RAW = '  café\r\n\t\x1b[31m\x85\u202e\u2028$(touch NEVER) `**[x](y)` ' + 'x'*130
PRIVATE = ('PRIVATE-AMBIENT-CREDENTIAL','PRIVATE-PLUGIN-CHATTER','PRIVATE-PLUGIN-STDERR','PRIVATE-EXCEPTION-TEXT')


def snapshot(root):
    return {str(p.relative_to(root)): (p.lstat().st_mode,p.lstat().st_mtime_ns,
            p.read_bytes() if p.is_file() else None) for p in [root,*root.rglob('*')]}


def run_scenario(command, root, *, completion_asset, python, env=None):
    root=Path(root);root.mkdir(parents=True,exist_ok=False)
    project=root/'project';project.mkdir(mode=0o700)
    home=root/'home';home.mkdir(mode=0o700)
    outside=root/'outside';outside.mkdir(mode=0o700)
    sentinel=root/'PLUGIN-MUST-NOT-RUN'
    environment=dict(os.environ if env is None else env, HOME=str(home),
        XDG_CONFIG_HOME=str(home/'config'), XDG_STATE_HOME=str(home/'state'),
        PYTHONDONTWRITEBYTECODE='1',OPENAI_API_KEY=PRIVATE[0],
        QUEUETIE_COMPLETION_PYTHON=str(python))
    environment.pop('BASH_ENV',None); environment.pop('ENV',None)
    records=[]

    def execute(argv, *, expected=0, readonly=True, kind='cli'):
        before=snapshot(root) if readonly else None
        proc=subprocess.run([str(a) for a in argv],cwd=outside,env=environment,capture_output=True,timeout=90)
        record=dict(kind=kind,argv=list(map(str,argv)),exit_code=proc.returncode,expected=expected,
                    stdout=proc.stdout.decode(),stderr=proc.stderr.decode(),readonly=readonly)
        records.append(record)
        assert proc.returncode==expected,record
        assert not (proc.stderr if expected==0 else proc.stdout),record
        assert not sentinel.exists(),record
        if readonly:assert snapshot(root)==before,record
        text=record['stdout'] if expected==0 else record['stderr']
        assert all(secret not in text for secret in PRIVATE),record
        assert not any(c in text for c in ('\x1b','\x85','\u202e','\u2028')),record
        return text

    def run(*args,expected=0,readonly=True,human=False):
        text=execute([*command,'--root',str(project),*args,*([] if human else ['--json'])],
                     expected=expected,readonly=readonly)
        if human:return text
        data=json.loads(text)
        assert data['schema_version']==1 and data['command']==args[0] and data['ok']==(expected==0),data
        return data['data'] if not expected else data['error']

    def complete(*words):
        script='source "$1"; shift; COMP_WORDS=("$@"); COMP_CWORD=$((${#COMP_WORDS[@]}-1)); _queuetie_complete; printf "%s\\0" "${COMPREPLY[@]}"'
        text=execute(['bash','--noprofile','--norc','-c',script,'qt-presentation',completion_asset,
                      'queuetie','--root',project,*words],kind='bash')
        return [v for v in text.split('\0') if v]

    def readline(tail):
        line='queuetie --root='+shlex.quote(str(project))+' '+tail
        script=('source "$1"; COMP_LINE=$2; COMP_POINT=$3; '
                'before=$COMP_WORDBREAKS; _queuetie_complete; '
                '[[ $COMP_WORDBREAKS == "$before" ]] || exit 3; '
                'printf "%s\\0" "${COMPREPLY[@]}"')
        text=execute(['bash','--noprofile','--norc','-c',script,'qt-readline',completion_asset,
                      line,str(len(line.encode('utf-8')))],kind='bash')
        return [v for v in text.split('\0') if v]

    run('init',readonly=False)
    config=project/'queuetie.toml'
    config.write_text(config.read_text()+'\n[providers]\nauthoring_policy="skip"\n'
        '[providers.discovery]\ninclude_user=false\ninclude_entry_points=false\ndirectories=["plugins"]\n')
    plugins=project/'plugins';plugins.mkdir(mode=0o700)
    (plugins/'display.py').write_text(PLUGIN)
    (plugins/'sentinel.py').write_text(f'from pathlib import Path\nPath({str(sentinel)!r}).write_text("EXECUTED")\nraise RuntimeError("bad")\n')
    run('add','01.01','--title','Requested','--labels','core','--model-provider','display','--model-spec',RAW,readonly=False)
    run('add','01.02','--title','Child','--parent','01.01','--labels','core',readonly=False)
    run('add','02.01','--title','Archived','--model-provider','uninstalled','--model-spec','legacy',readonly=False)
    run('remove','02.01',readonly=False)
    run('done','01.01','-m','Definition completion; no model-execution claim.',readonly=False)
    run('sync',readonly=False)
    plan=run('plan')
    for args in [('--version',),('--help',),('status','--help'),('model','describe','--help'),('providers','show','--help')]:
        run(*args,human=True)
    row=run('status','01.01');assert row['model_override']=={'provider':'display','spec':RAW}
    full=run('status','01.01',human=True);assert json.dumps(RAW,ensure_ascii=True) in full
    compact=run('status','--has-model',human=True);assert '(truncated)' in compact
    tree=run('status','--tree',human=True);assert '01.02' in tree and '[model: display' in tree
    first=run('status','--has-model','--sort','id','--limit','1')
    assert first['matched']==2 and first['next_offset']==1
    assert run('status','--has-model','--sort','id','--limit','1','--offset','1')['items'][0]['task']=='02.01'
    assert run('status','--has-model','--label','core','--model-provider','display')['matched']==1
    assert run('status','--no-model','--label','core')['items'][0]['task']=='01.02'
    assert run('status','--model-provider','uninstalled','--state','removed')['matched']==1
    assert run('status','--model-provider','unknown')['matched']==0
    for args in [('status','--tree','--has-model'),('status','--no-model','--model-provider','display')]:
        assert run(*args,expected=2)['code']=='invalid_arguments'
    run('status','--bad=\x1b[31m\u202e\rforged',expected=2,human=True)
    for words in [('providers','show',''),('providers','list','--provider',''),('model','describe','--provider',''),('add','--model-provider','')]:
        assert complete(*words)==['claude','codex','deepseek','display','grok','kimi','sentinel']
    assert complete('status','--model-provider','')==['claude','codex','deepseek','display','grok','kimi','sentinel','uninstalled']
    assert complete('status','--model-provider','display','--model-provider','')==['claude','codex','deepseek','grok','kimi','sentinel','uninstalled']
    assert complete('model','describe','--provider=d')==['--provider=deepseek','--provider=display']
    metadata_candidate=complete('model','describe','--provider','display','--candidate','')[0]
    assert metadata_candidate.startswith('file:')
    assert '--spec-file' in complete('model','describe','--s')
    assert complete('edit','01.01','--model-validation','')==['auto','required','skip']
    assert complete('check','--model-scope','')==['live','archived','all']
    spec=outside/'spec with spaces.txt';spec.write_text('model\n')
    assert complete('model','describe','--spec-file','spec ')==['spec with spaces.txt']
    assert complete('model','describe','--spec-file=spec ')==['--spec-file=spec with spaces.txt']
    assert readline('model describe --provider=di')==['display']
    assert readline('model describe --provider=display --candidate '+metadata_candidate[:15])==[metadata_candidate.split(':',1)[1]]
    assert readline('model describe --spec-file="spec ')==['spec with spaces.txt']
    assert readline('model describe --spec : --provider=di')==['display']
    assert not (home/'state').exists()
    assert run('plan')==plan
    review=run('providers','show','display','--review')
    candidate=review['artifact']['identity']['candidate_id'];fingerprint=review['artifact']['fingerprint']
    run('providers','approve','display','--candidate',candidate,'--fingerprint',fingerprint,readonly=False)
    resolved=run('status','01.01','--resolve-model')['model_resolution']
    assert resolved['status']=='valid' and resolved['description']['raw']==RAW
    assert resolved['description']['ambient_credential_present'] is False
    assert '\x1b' in resolved['diagnostics'][0]['message']
    human=run('status','01.01','--resolve-model',human=True)
    assert '\\u001b' in human and '\\u202e' in human and 'notice' in human
    crash=run('model','describe','--provider','display','--spec','crash')['model_resolution']
    assert crash['status']=='plugin_error' and crash['reason']=='plugin_exception'
    run('check','--generated','--strict-evidence')
    # Known credential-bearing native settings fail without echoing rejected data.
    config.write_text(config.read_text()+'\n[providers.settings.display]\napi_key="'+PRIVATE[0]+'"\n')
    run('status',expected=2,human=True); run('status',expected=2)
    assert complete('model','describe','--provider','')==[]
    return dict(passed=True,commands=sum(r['kind']=='cli' for r in records),
                bash_checks=sum(r['kind']=='bash' for r in records),records=records,
                reads_preserved_bytes_modes_mtimes=True,plugins_not_executed_by_completion=True,
                raw_data_lossless=True,credential_and_chatter_guards=True,scheduling_unchanged=True)
