"""Shared 24.02 source/wrapper/wheel workflow for native storage, not transitions.

Native fields are independently inserted as existing source records. Production
commands then exercise parsing, checks, localized edits and lifecycle retention.
No disposition-authoring CLI or scheduling change is implied by this scenario.
"""
from __future__ import annotations
from copy import deepcopy
import json
import os
from pathlib import Path
import re
import stat
import subprocess


def run_scenario(command, root, *, env=None):
    root = Path(root)
    root.mkdir(parents=True, exist_ok=False)
    environment = dict(os.environ if env is None else env)
    records = []
    def run(*args, expected=0):
        argv = [*map(str,command),'--root',str(root),*args,'--json']
        result = subprocess.run(argv,cwd=root,env=environment,text=True,encoding='utf-8',
                                capture_output=True,timeout=90)
        records.append(dict(argv=argv,exit_code=result.returncode,expected=expected,
                            stdout=result.stdout,stderr=result.stderr))
        assert result.returncode==expected, records[-1]
        envelope=json.loads(result.stderr if expected else result.stdout)
        assert envelope['schema_version']==1 and envelope['command']==args[0], records[-1]
        assert envelope['ok']==(expected==0) and envelope['exit_code']==expected, records[-1]
        if expected:
            assert not result.stdout, records[-1]
        elif result.stderr:
            # Only the first fresh-wrapper invocation may report bootstrapping.
            assert len(records)==1 and result.stderr.startswith('queuetie: creating virtual environment at ') and result.stderr.count('\n')==1, records[-1]
        return envelope['error' if expected else 'data']
    def files():
        return {str(p.relative_to(root)):(p.read_bytes(),p.stat().st_mtime_ns,stat.S_IMODE(p.stat().st_mode))
                for p in root.rglob('*') if p.is_file() and p.name!='.task-state.lock'}
    path=root/'TASKS.md'
    def encode(meta):
        return json.dumps(meta,ensure_ascii=True).replace('<',r'\u003c').replace('>',r'\u003e')
    def replace(meta):
        raw=path.read_bytes().decode('utf-8')
        match=re.search(r'<!-- task: (.*?) -->',raw)
        assert match is not None
        path.write_bytes((raw[:match.start(1)]+encode(meta)+raw[match.end(1):]).encode('utf-8'))
    run('init')
    run('add','01.01','--title','Retain identity café','--aliases','idea')
    run('add','01.02','--title','Independent work')
    # Native fields are inserted as records of a project from before scope history (38.02).
    from disposition_storage_support import legacy_state
    legacy_state(root)
    meta=dict(requires=[],after=[],priority=100,unit=None,aliases=['idea'],disposition='planned',
              model_override={'provider':'not-installed','spec':'  保留\r\n<!-- task: -->\n🧠\ufeff  '})
    replace(meta)
    path.write_bytes(path.read_bytes().replace(b'\n',b'\r\n')); path.chmod(0o640)
    run('sync')
    before=files()
    assert run('status','idea')['disposition']=='planned'
    run('check','--generated')
    assert files()==before
    run('note','idea','-m','Observation preserved separately from decisions.')
    run('done','idea','-m','Original completion evidence.')
    run('reopen','idea','--reason','Deliberate existing reopen')
    journal=(root/'DONE.md').read_bytes()
    state=json.loads((root/'task-state.json').read_text())
    meta['disposition']='unplanned'; replace(meta)
    run('sync')
    row=run('status','idea')
    assert row['disposition']=='unplanned' and not row['complete']
    assert row['model_override']==meta['model_override']
    original=path.read_bytes()
    run('edit','idea','--priority','7')
    old=encode(meta);meta['priority']=7
    assert path.read_bytes()==original.replace(old.encode('ascii'),encode(meta).encode('ascii'),1)
    assert stat.S_IMODE(path.stat().st_mode)==0o640
    before=files();preview=run('remove','idea','--dry-run')
    assert files()==before and 'disposition' not in preview['fields']['01.01']
    original=path.read_bytes()
    run('remove','idea')
    row=run('status','idea')
    assert row['status']=='removed' and row['disposition']=='unplanned' and not row['selectable']
    history=run('status','idea','--history')
    capture=[r for r in history['history'] if r['operation']=='remove'][-1]
    assert capture['disposition']=='unplanned'
    run('restore','idea')
    assert path.read_bytes()==original
    meta['disposition']='rejected'; replace(meta); run('sync')
    history=run('status','idea','--history')
    assert history['disposition']=='rejected'
    assert [r['disposition'] for r in history['history'] if r['operation']=='remove']==['unplanned']
    assert all('disposition' not in r for r in history['history'] if r['operation']!='remove')
    assert (root/'DONE.md').read_bytes()==journal
    after=json.loads((root/'task-state.json').read_text())
    assert after['completions']==state['completions'] and after['notes']==state['notes']
    assert after['schema']==state['schema']==7 and 'planning_events' not in after
    assert run('status','idea')['model_override']==meta['model_override']
    run('check','--generated','--strict-evidence')
    # Defaults compare semantically, even though the editor's exact byte guard
    # intentionally remains stricter than a read-only catalogue comparison.
    meta['disposition']='planned'; replace(meta); run('sync')
    incoming=root/'incoming.md'
    normalized=deepcopy(meta); normalized.pop('disposition')
    incoming.write_bytes(path.read_bytes().replace(encode(meta).encode('ascii'),encode(normalized).encode('ascii'),1))
    comparison=run('compare',str(incoming))
    assert not any(comparison.values()), comparison
    before=files()
    run('status','idea')
    assert files()==before
    run('edit','idea','--priority','8')
    meta.pop('disposition');meta['priority']=8
    row=run('status','idea')
    assert row['disposition']=='planned' and 'disposition' not in row['metadata']
    # Invalid external edits must not let unrelated authoring partially publish.
    good=path.read_bytes();bad=deepcopy(meta);bad['disposition']=None;replace(bad)
    before=files()
    for args in (('status','idea'),('edit','01.02','--priority','9'),('sync',)):
        assert run(*args,expected=2)['code']=='invalid_data'
        assert files()==before
    path.write_bytes(good)
    run('check','--generated','--strict-evidence')
    return dict(passed=True,commands=len(records),records=records,
                captured_disposition_history=True,legacy_default_equivalence=True,
                localized_crlf_and_modes=True,preserved_notes_and_completion_evidence=True,
                malformed_input_publishes_nothing=True,provider_not_required=True)
