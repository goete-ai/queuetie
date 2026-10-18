"""15.08 shared public discovery workflow. Only disposable installs are modified.

Fixtures are injected BEFORE building the application sdist/editable/wheel. The
same assertions and audited public commands run in every installation mode.
"""
from __future__ import annotations

from collections import Counter
import hashlib
import json
import os
from pathlib import Path
import subprocess
import time

NAMES = ('qt1508_chosen', 'qt1508_disabled', 'qt1508_broken', 'qt1508_missingdep')
MISSING = 'queuetie_1508_nonexistent_dependency'
PHASES = (
    'standalone_bundled', 'layered_origins', 'disabled_bundled', 'optional_switches',
    'forbidden_bundled_configuration', 'untrusted_binding', 'reviewed_replacement',
    'ambiguity_and_explicit_replacement', 'failed_bindings', 'revocation',
    'missing_and_unsafe_roots', 'missing_bundled_no_substitution',
    'ordinary_tracker_independence',
)
PHASE_COUNTS = dict(zip(PHASES, (2, 1, 2, 2, 3, 1, 3, 3, 2, 3, 2, 2, 5)))
CONTROLS = ('source_read', 'package_import', 'entry_import', 'direct_exec', 'worker', 'network')


def digest(data):
    return hashlib.sha256(data).hexdigest()


def files(root):
    """Content/mode snapshot; directory access times are not task state."""
    root = Path(root)
    return {str(p.relative_to(root)): (digest(p.read_bytes()), p.stat().st_mode & 0o777)
            for p in sorted(root.rglob('*')) if p.is_file() and '__pycache__' not in p.parts}


def inject_fixtures(source):
    """Write test-only package files into an exclusively owned source copy."""
    package = Path(source)/'src/queuetie/provider_plugins'
    initializer = package/'__init__.py'
    if not initializer.is_file():
        raise ValueError('the shipped bundled package is missing')
    sources = {
        NAMES[0]: 'raise RuntimeError("bundled provider must not execute")\n',
        NAMES[1]: 'print("UNEXPECTED PROVIDER OUTPUT")\nraise RuntimeError("disabled")\n',
        NAMES[2]: 'this is deliberately invalid Python !!!\n',
        NAMES[3]: f'import {MISSING}\n',
    }
    # Preflight all destinations before changing anything, including __init__.
    if any((package/(name+'.py')).exists() for name in NAMES):
        raise ValueError('qualification fixture would overwrite a provider')
    original = initializer.read_bytes()
    initializer.write_bytes(original+b'\nraise RuntimeError("bundled initializer must not execute")\n')
    for name, text in sources.items():
        (package/(name+'.py')).write_text(text, encoding='utf-8')
    return {str(p.relative_to(Path(source)/'src')): digest(p.read_bytes())
            for p in (initializer, *(package/(name+'.py') for name in NAMES))}


# Activated only for an individual CLI invocation, never during builds/pip.
# Audit records and an actual-PID receipt make swallowed hook errors fail closed.
GUARD = r'''
import json, os, sys
if 'QT_DISCOVERY_GUARD' in os.environ:
    _policy=json.loads(os.environ['QT_DISCOVERY_GUARD'])
    _folder=_policy['folder']; _token=_policy['token']
    sys.dont_write_bytecode=True
    # Canonical identities: the product uses resolved paths (macOS /private/var).
    _guarded=[os.path.realpath(p) for p in _policy['protected']]
    def _path(value):
        if not isinstance(value,(str,bytes,os.PathLike)):return False
        path=os.path.realpath(os.fsdecode(value))
        return any(path==p or path.startswith(p+os.sep) for p in _guarded) or os.path.basename(path) in _policy['basenames']
    def _reject(kind):
        with open(os.path.join(_folder,_token+'-attempts.jsonl'),'a',encoding='utf-8') as f:
            f.write(json.dumps({'kind':kind,'pid':os.getpid(),'token':_token})+'\n')
        raise RuntimeError('discovery qualification forbids '+kind)
    def _audit(event,args):
        if event=='open' and args and _path(args[0]) and not _policy['read_source']:
            flags=args[2] if len(args)>2 and isinstance(args[2],int) else 0
            if not flags & getattr(os,'O_DIRECTORY',0):_reject('source_read')
        if event=='import' and args and (args[0]=='queuetie.provider_plugins' or args[0].startswith('queuetie.provider_plugins.') or args[0]=='qt1508_entry' or args[0].startswith('qt1508_entry.')):
            _reject('provider_import')
        if event in ('compile','exec'):
            name=args[1] if event=='compile' else getattr(args[0],'co_filename',None)
            if _path(name):_reject('provider_exec')
        if event=='subprocess.Popen' and _policy.get('git_project'):
            argv=args[1]
            if (isinstance(argv,list) and len(argv)==6 and argv[:2]==['git','-C'] and argv[3:]==['rev-parse','--verify','HEAD']
                    and os.path.realpath(argv[2])==os.path.realpath(_policy['git_project'])):return
        if event in ('subprocess.Popen','os.system','os.fork','os.forkpty','os.posix_spawn'):_reject('worker')
        if event in ('socket.connect','socket.getaddrinfo'):_reject('network')
    sys.addaudithook(_audit)
    import queuetie
    with open(os.path.join(_folder,_token+'-'+str(os.getpid())+'.json'),'x',encoding='utf-8') as f:
        f.write(json.dumps({'token':_token,'pid':os.getpid(),'active':True,'read_source':_policy['read_source'],
                           'package':os.path.dirname(os.path.realpath(queuetie.__file__)),
                           'executable':sys.executable,'prefix':sys.prefix}))
'''


def validate_report(report):
    """Reject partial, duplicated, unaudited or incorrectly scoped evidence."""
    if (not isinstance(report, dict) or report.get('passed') is not True
            or type(report.get('schema_version')) is not int or report['schema_version']!=1
            or not isinstance(report.get('package'),str) or not report['package']):
        return False
    if report.get('phases') != list(PHASES) or report.get('controls') != list(CONTROLS):
        return False
    if any(report.get(k) is not True for k in ('fixtures_unchanged', 'tracker_unchanged',
            'guard_removed', 'missing_dependency', 'outside_installation', 'packaged_fixtures_verified')):
        return False
    records = report.get('commands')
    if not isinstance(records, list) or not records:
        return False
    phases, tokens = set(), set()
    for row in records:
        if not isinstance(row, dict) or row.get('phase') not in PHASES:
            return False
        phases.add(row['phase'])
        g = row.get('guard', {})
        if (type(row.get('pid')) is not int or type(row.get('expected')) is not int
                or type(row.get('exit_code')) is not int or row['exit_code'] != row['expected']
                or not isinstance(row.get('argv'),list) or not row['argv'] or not all(type(v) is str for v in row['argv']) or not isinstance(g, dict) or g.get('active') is not True
                or g.get('pid') != row['pid'] or g.get('package') != report.get('package')
                or type(g.get('token')) is not str or not g['token'] or g['token'] in tokens or row.get('attempts') != []
                or g.get('read_source') != row.get('read_source')):
            return False
        tokens.add(g['token'])
        if type(row.get('read_source')) is not bool:
            return False
        if row['read_source'] and not (row['phase']=='reviewed_replacement' and ('--review' in row['argv'] or 'approve' in row['argv'])):
            return False
        if type(row.get('ordinary')) is not bool or row['ordinary'] and row['phase']!='ordinary_tracker_independence':
            return False
        try:
            text = row['stdout' if row['expected']==0 else 'stderr']
            envelope = json.loads(text)
            if (row['stderr' if row['expected']==0 else 'stdout'] or envelope['schema_version']!=1
                    or envelope['exit_code']!=row['expected'] or envelope['ok'] is not (row['expected']==0)):
                return False
        except (KeyError,TypeError,ValueError):return False
    if Counter(r['phase'] for r in records)!=PHASE_COUNTS or sum(r['read_source'] for r in records)!=2:
        return False
    controls = report.get('control_records')
    if not isinstance(controls, list) or not all(isinstance(r,dict) for r in controls) or [r.get('control') for r in controls] != list(CONTROLS):
        return False
    for row in controls:
        g = row.get('guard', {})
        if (type(row.get('exit_code')) is not int or row['exit_code'] != 1
                or not isinstance(g,dict) or type(row.get('pid')) is not int or not row.get('attempts') or g.get('active') is not True
                or g.get('pid') != row.get('pid') or g.get('package') != report.get('package')
                or type(g.get('token')) is not str or not g['token'] or g['token'] in tokens):
            return False
        tokens.add(g['token'])
        if not isinstance(row['attempts'],list) or not all(isinstance(a,dict) for a in row['attempts']):
            return False
        if any(a.get('pid') != row['pid'] or a.get('token') != g['token'] for a in row['attempts']):
            return False
        expected = {'source_read': {'source_read'}, 'package_import': {'provider_import','source_read'},
                    'entry_import': {'provider_import','source_read'}, 'direct_exec': {'provider_exec'},
                    'worker': {'worker'}, 'network': {'network'}}[row['control']]
        if not any(a.get('kind') in expected for a in row['attempts']):
            return False
    return phases == set(PHASES)


def run_scenario(python, root, *, command, env, package_directory, startup_directory,
                 entry_directory, fixture_hashes, report_path=None):
    """Run real public CLI calls; source reads allowed ONLY for explicit review/approval."""
    root, package = Path(root), Path(package_directory).resolve()
    root.mkdir(parents=True, exist_ok=False, mode=0o700)
    project, cwd, home = root/'project Ω', root/'outside cwd', root/'user home'
    for path in (project, cwd, home):path.mkdir(mode=0o700)
    plugins = project/'plugins'; plugins.mkdir()
    lookalike = project/'src/queuetie/provider_plugins';lookalike.mkdir(parents=True)
    user = home/'config/queuetie/providers';user.mkdir(parents=True)
    for location in (plugins, lookalike, user):
        (location/(NAMES[0]+'.py')).write_text('raise RuntimeError("untrusted lookalike")\n')
    (plugins/'qt1508_broken.py').write_text('deliberately invalid syntax !!!')
    (plugins/'qt1508_missingdep.py').write_text(f'import {MISSING}\n')
    config, user_config = project/'queuetie.toml', home/'config/queuetie/queuetie.toml'
    trust = home/'trust'
    bundled = package/'provider_plugins'
    guard_root = root/'receipts';guard_root.mkdir()
    hook = Path(startup_directory)/'sitecustomize.py'
    if hook.exists():raise ValueError('refusing to replace an existing startup hook')
    report = dict(schema_version=1, task='15.08', passed=False, phases=[], controls=[], commands=[],
                  control_records=[], package=str(package), interpreter=str(python))
    baseline_fixtures = {name: digest((package.parent/name).read_bytes()) for name in fixture_hashes}
    assert baseline_fixtures == fixture_hashes, 'installed fixtures differ from packaged inputs'
    report['packaged_fixtures_verified'] = True
    assert not project.is_relative_to(package) and not cwd.is_relative_to(package)
    report['outside_installation'] = True
    environment = dict(env, HOME=str(home), XDG_CONFIG_HOME=str(home/'config'), XDG_STATE_HOME=str(home/'state'),
                       QUEUETIE_PROVIDER_DIR=str(lookalike), QUEUETIE_DISABLE_BUNDLED='1',
                       PYTHONDONTWRITEBYTECODE='1', PYTHONNOUSERSITE='1', PIP_NO_INDEX='1')
    count = 0; phase = PHASES[0]

    def save():
        if report_path:
            Path(report_path).write_text(json.dumps(report, indent=2, ensure_ascii=True)+'\n', encoding='utf-8')

    def invoke(argv, *, expected=0, read_source=False, control=None, ordinary=False):
        nonlocal count
        count += 1; token=f'{count:04d}-{control or phase}'
        policy = dict(folder=str(guard_root), token=token, read_source=read_source, git_project=str(project) if ordinary else None,
                      protected=list(map(str,(bundled, plugins, lookalike, user, entry_directory))),
                      basenames=[n+'.py' for n in NAMES])
        settings = dict(environment, QT_DISCOVERY_GUARD=json.dumps(policy))
        start=time.monotonic()
        with subprocess.Popen(list(map(str,argv)), cwd=cwd, env=settings, stdout=subprocess.PIPE,
                              stderr=subprocess.PIPE, start_new_session=True) as child:
            try:out,err=child.communicate(timeout=60)
            except BaseException:
                import signal
                try:os.killpg(child.pid,signal.SIGKILL)
                except ProcessLookupError:pass
                child.wait();raise
            row=dict(phase=phase,argv=list(map(str,argv)),pid=child.pid,exit_code=child.returncode,
                     expected=expected,read_source=read_source,ordinary=ordinary,stdout=out.decode('utf-8'),stderr=err.decode('utf-8'),
                     seconds=time.monotonic()-start)
        receipt=guard_root/(token+'-'+str(row['pid'])+'.json')
        row['guard']=json.loads(receipt.read_text()) if receipt.is_file() else None
        attempt=guard_root/(token+'-attempts.jsonl')
        row['attempts']=[json.loads(line) for line in attempt.read_text().splitlines()] if attempt.exists() else []
        if control:
            row['control']=control;report['control_records'].append(row)
        else:report['commands'].append(row)
        save()
        assert row['guard'] and row['guard']['pid']==row['pid'] and row['guard']['package']==str(package),row
        assert row['exit_code']==expected,row
        if control:
            assert row['attempts'],row
            return row
        assert row['attempts']==[],row
        return row

    def cli(*args, expected=0, read_source=False, standalone=False, ordinary=False):
        argv=[*command]
        if not standalone:argv+=['--root',project]
        if not ordinary:
            argv+=['providers','--trust-store',trust]
            if standalone:argv+=['--no-project']
        argv+=list(args)+['--json']
        before=files(project)
        row=invoke(argv,expected=expected,read_source=read_source,ordinary=ordinary)
        assert not row['stderr' if expected==0 else 'stdout'],row
        doc=json.loads(row['stdout' if expected==0 else 'stderr'])
        assert doc['schema_version']==1 and doc['exit_code']==expected and doc['ok']==(expected==0),row
        assert doc['command']==(args[0] if ordinary else 'providers'),row
        if not ordinary:assert files(project)==before,'provider command wrote project data'
        return doc['data' if expected==0 else 'error']

    def write_config(*, disabled=(), binding=None, extra=(), optional=True):
        text='schema = 1\n[providers]\ndisabled_candidates = '+json.dumps(list(disabled))+'\n'
        text+='[providers.discovery]\ninclude_user = '+str(optional).lower()+'\ninclude_entry_points = '+str(optional).lower()+'\n'
        text+='directories = '+json.dumps(['plugins','src/queuetie/provider_plugins',*map(str,extra)],ensure_ascii=False)+'\n'
        if binding:text+='[providers.bindings]\n'+NAMES[0]+' = '+json.dumps(binding)+'\n'
        config.write_text(text,encoding='utf-8')

    def check_root(data):
        assert data['metadata_only'] and data['selection_is_preview'] and not data['trust_verified'],data
        discovery=data['discovery'];first=discovery['roots'][0]
        assert first['path']==str(bundled) and first['required'] and first['source']=='bundled',first
        rows=[r for r in data['candidates'] if r['candidate']['source']=='bundled' and r['candidate']['provider_id'] in NAMES]
        assert {r['candidate']['provider_id'] for r in rows}==set(NAMES),rows
        assert all(r['candidate']['root']==str(Path(bundled).resolve()) for r in rows),rows  # canonical discovery roots
        return rows

    def inspect(data):return data['providers'][NAMES[0]]
    def complete():report['phases'].append(phase);save()

    hook.write_text(GUARD,encoding='utf-8')
    try:
        # A real absence probe in the exact interpreter, not a mocked ImportError.
        probe=subprocess.run([str(python),'-B','-c','import importlib.util; assert importlib.util.find_spec('+repr(MISSING)+') is None'],
                             cwd=cwd,env=environment,capture_output=True,timeout=30)
        assert probe.returncode==0,probe.stderr
        report['missing_dependency']=True
        first=cli('list','--no-user-config','--no-user-directory','--no-entry-points',standalone=True)
        initial=check_root(first);assert inspect(first)['reason']=='only_eligible'
        assert len(first['discovery']['roots'])==1 and not trust.exists()
        shown=cli('show',NAMES[0],'--no-user-config','--no-user-directory','--no-entry-points',standalone=True)
        assert shown['metadata_only'] and not shown['trust_verified'] and len(shown['candidates'])==1
        assert shown['discovery']==first['discovery'] and inspect(shown)['selected']['candidate']['source']=='bundled'
        bundled_ids={r['candidate']['provider_id']:r['candidate']['candidate_id'] for r in initial};complete()

        phase=PHASES[1];write_config(extra=(bundled,plugins))
        user_config.write_text('schema = 1\n[providers.discovery]\ndirectories = []\ninclude_user = true\n')
        listing=cli('list');check_root(listing)
        chosen=[r for r in listing['candidates'] if r['candidate']['provider_id']==NAMES[0]]
        assert {r['candidate']['source'] for r in chosen}=={'bundled','file','entry_point'},chosen
        installed=next(r['candidate'] for r in chosen if r['candidate']['source']=='entry_point')
        assert any('queuetie-1508-nonexistent-dependency' in r for r in installed['distribution']['requires_dist'])
        assert len(chosen)==5,chosen
        assert len({r['candidate']['candidate_id'] for r in chosen})==5
        assert inspect(listing)['selected']['candidate']['source']=='bundled'
        external=next(r['candidate']['candidate_id'] for r in chosen if r['candidate']['root']==str(Path(plugins).resolve()))
        assert all(not r['trusted'] for r in chosen if r['candidate']['source']!='bundled')
        assert not trust.exists();complete()

        phase=PHASES[2]
        user_config.write_text('schema = 1\n[providers]\ndisabled_candidates = '+json.dumps(list(bundled_ids.values()))+'\n')
        disabled=cli('list');rows=check_root(disabled);assert all(r['disabled'] for r in rows)
        assert {r['candidate']['candidate_id'] for r in rows}==set(bundled_ids.values())
        standalone=cli('list','--no-entry-points','--no-user-directory',standalone=True);assert all(r['disabled'] for r in check_root(standalone));complete()

        phase=PHASES[3]
        user_config.write_text('schema = 1\n')
        optional=cli('list','--no-entry-points','--no-user-directory');check_root(optional)
        assert all(r['candidate']['source']!='entry_point' and r['candidate']['root']!=str(user) for r in optional['candidates'])
        other=root/'another cwd';other.mkdir();old_cwd=cwd;cwd=other
        repeat=cli('list','--no-entry-points','--no-user-directory');cwd=old_cwd
        assert repeat['discovery']==optional['discovery'];complete()

        phase=PHASES[4]
        for key in ('include_bundled','bundled_directory'):
            config.write_text('schema = 1\n[providers.discovery]\n'+key+' = false\n')
            cli('list',expected=2)
        write_config();check_root(cli('list'));complete()

        phase=PHASES[5];write_config(binding=external)
        untrusted=cli('list');check_root(untrusted);assert inspect(untrusted)['reason']=='binding_untrusted'
        assert not trust.exists();complete()

        phase=PHASES[6]
        review=cli('show',NAMES[0],'--candidate',external,'--review',read_source=True)
        assert not review['code_executed'] and not review['approved']
        approval=cli('approve',NAMES[0],'--candidate',external,'--fingerprint',review['artifact']['fingerprint'],read_source=True)
        assert approval['scope']=='pinned_artifact'
        bound=cli('list');check_root(bound)
        assert inspect(bound)['reason']=='explicit_binding' and inspect(bound)['explicit_external_replacement']
        assert inspect(bound)['selected']['candidate']['candidate_id']==external
        assert not bound['trust_verified'];complete()

        phase=PHASES[7];write_config()
        ambiguous=cli('list');check_root(ambiguous);assert inspect(ambiguous)['reason']=='provider_ambiguous'
        write_config(disabled=[bundled_ids[NAMES[0]]])
        no_binding=cli('list');check_root(no_binding);assert inspect(no_binding)['reason']=='external_binding_required'
        write_config(disabled=[bundled_ids[NAMES[0]]],binding=external)
        replaced=cli('list');check_root(replaced)
        assert inspect(replaced)['explicit_external_replacement'] and bundled_ids[NAMES[0]] in inspect(replaced)['replaces_bundled'];complete()

        phase=PHASES[8];write_config(disabled=[external],binding=external)
        disabled_bound=cli('list');check_root(disabled_bound);assert inspect(disabled_bound)['reason']=='binding_disabled'
        write_config(binding='file:'+'0'*64)
        stale=cli('list');check_root(stale);assert inspect(stale)['reason']=='binding_stale'
        assert inspect(stale)['selected'] is None;complete()

        phase=PHASES[9]
        revoked=cli('revoke','--approval',approval['result']['key'])
        assert revoked['result']['changed'];write_config(binding=external)
        denied=cli('list');check_root(denied);assert inspect(denied)['reason']=='binding_untrusted'
        write_config();assert inspect(cli('list'))['selected']['candidate']['source']=='bundled';complete()

        phase=PHASES[10];absent=project/'absent optional';write_config(extra=[absent])
        missing=cli('list');check_root(missing)
        assert any(r['path']==str(Path(absent).resolve()) and r['status']=='missing' and not r['required'] for r in missing['discovery']['roots'])
        assert inspect(missing)['reason']=='only_eligible'
        unsafe=project/'symlink plugins';unsafe.symlink_to(plugins,target_is_directory=True);write_config(extra=[unsafe])
        bad=cli('list');check_root(bad);assert inspect(bad)['reason']=='discovery_incomplete';unsafe.unlink();write_config();complete()

        phase=PHASES[11];backup=package/'_qt1508_saved_plugins';assert not backup.exists()
        bundled.rename(backup)
        try:
            gone=cli('list');required=gone['discovery']['roots'][0]
            assert required['required'] and required['status']=='missing' and required['path']==str(bundled)
            assert not any(r['candidate']['source']=='bundled' for r in gone['candidates'])
            assert inspect(gone)['reason']=='discovery_incomplete' and inspect(gone)['selected'] is None
        finally:backup.rename(bundled)
        check_root(cli('list'));complete()

        phase=PHASES[12]
        cli('init',ordinary=True)
        cli('add','01.01','--title','raw without validation','--model-provider','qt1508_absent','--model-spec','opaque request','--model-validation','skip',ordinary=True)
        tracked=files(project)
        assert cli('status','01.01',ordinary=True)['model_override']=={'provider':'qt1508_absent','spec':'opaque request'}
        cli('plan',ordinary=True);check_root(cli('list'));assert files(project)==tracked
        report['tracker_unchanged']=True;complete()

        # Controls deliberately fail, after all normal read-only commands pass.
        snippets={
            'source_read':'open('+repr(str(bundled/(NAMES[0]+'.py')))+').read()',
            'package_import':'import queuetie.provider_plugins',
            'entry_import':'import qt1508_entry',
            'direct_exec':'exec(compile("pass",'+repr(str(bundled/(NAMES[0]+'.py')))+',"exec"))',
            'worker':'import subprocess,sys; subprocess.run([sys.executable,"-c","pass"])',
            'network':'import socket; socket.getaddrinfo("localhost",80)',
        }
        for name in CONTROLS:
            invoke([python,'-B','-c',snippets[name]],expected=1,control=name)
            report['controls'].append(name)
        assert {name:digest((package.parent/name).read_bytes()) for name in fixture_hashes}==fixture_hashes
        report['fixtures_unchanged']=True
    finally:
        hook.unlink()
        report['guard_removed']=not hook.exists();save()
    report['passed']=True
    if not validate_report(report):
        report['passed']=False;save();raise AssertionError('incomplete discovery qualification evidence')
    save()
    return report
