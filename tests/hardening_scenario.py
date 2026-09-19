"""Imported deep catalogue exercised through the real CLI, wrapper, or installed wheel."""
from pathlib import Path
import json
import subprocess
from hardening_support import definition


def run_scenario(command, root, *, env):
    root=Path(root);root.mkdir(parents=True)
    size=1300
    intro=('```markdown\n## 01 — Not a real group\n[Wrong](wrong.md)\n```\n\n'
           '## 01 — Real imported group\n\n[Contract](contract.md)\n\n')
    text=intro+''.join(definition(f'01.{i}',requires=[f'01.{i+1}'] if i<size else [],
                                description=f'Literal import criteria for item {i}.') for i in range(1,size+1))
    (root/'TASKS.md').write_text(text,encoding='utf-8')
    records=[]
    def run(*args, expected=0):
        argv=[*map(str,command),'--root',str(root),*map(str,args),'--json']
        result=subprocess.run(argv,cwd=root,env=env,capture_output=True,text=True,encoding='utf-8',timeout=120)
        records.append(dict(argv=argv,exit_code=result.returncode,stdout=result.stdout,stderr=result.stderr))
        assert result.returncode==expected,(args,result.stdout,result.stderr)
        assert 'Traceback' not in result.stderr
        envelope=json.loads(result.stdout if expected==0 else result.stderr)
        return envelope['data'] if expected==0 else envelope['error']
    def files():
        return {p.name:(p.read_bytes(),p.stat().st_mtime_ns) for p in root.iterdir()
                if p.is_file() and p.name!='.task-state.lock'}
    run('init')
    before=files()
    full=run('plan','--next',size)
    assert [row['tasks'][0] for row in full['forecast']]==[f'01.{i}' for i in range(size,0,-1)]
    assert full['after_forecast']=='complete'
    limited=run('status','--search',f'Literal import criteria for item {size}.','--limit','1')
    assert (limited['total'],limited['matched'],limited['displayed'])==(size,1,1)
    context=run('status','01.1','--context')
    assert context['group_context']=='## 01 — Real imported group\n\n[Contract](contract.md)'
    run('check','--generated','--strict-evidence')
    assert files()==before,'read-only operations changed imported data'
    error=run('edit',f'01.{size}','--requires','01.1','--dry-run',expected=2)
    assert error['code']=='invalid_data' and 'dependency cycle:' in error['message']
    assert files()==before,'cycle rejection wrote files'
    run('done',f'01.{size}','--message','Deep catalogue completion verified.')
    current=run('plan','--next','1')
    assert current['forecast'][0]['tasks']==[f'01.{size-1}']
    run('check','--generated','--strict-evidence')
    assert (root/'TASKS.md').read_text(encoding='utf-8')==text.replace(f'- [ ] **01.{size}',f'- [x] **01.{size}',1)
    return dict(passed=True, tasks=size, commands=records,
                inspections_preserved_inputs=True, deep_cycle_rejected_without_traceback=True)
