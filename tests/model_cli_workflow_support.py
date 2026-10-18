"""Test-only, fail-closed command/audit support for task 16.08.

Hooks live only in disposable scenario directories or disposable wrapper copies.
They observe the public CLI, never replace provider decisions or publication.
Python auditing is an execution check, NOT a sandbox for hostile native code.
"""
from __future__ import annotations

from contextlib import contextmanager
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import signal
import subprocess
import sys
import time
import uuid

from model_cli_contract_scenario import document

PROVIDER = 'workflow_demo'
RAW = '\ufeff  café 🧠\r\n<!-- task: {} -->\t${HOME} $(not-a-command) \x1b[31m\u202e  '
TRACKER_FILES = ('TASKS.md', 'TODO.md', 'DONE.md', 'task-state.json', 'task-policy.json', 'queuetie.toml')
SAFE_ENV = frozenset({'PATH', 'LANG', 'LC_ALL', 'LC_CTYPE', 'TZ', 'SYSTEMROOT', 'WINDIR',
                      'PYTHONPATH', 'QUEUETIE_PYTHON'})


def require(condition, message):
    if not condition:
        raise ValueError(message)


def offline_environment(env=None):
    """An allowlist, rather than an incomplete blacklist of provider credentials."""
    supplied = os.environ if env is None else env
    result = {k: v for k, v in supplied.items() if k in SAFE_ENV}
    result.setdefault('PATH', os.defpath)
    result.update(PIP_NO_INDEX='1', PIP_DISABLE_PIP_VERSION_CHECK='1',
                  PIP_CONFIG_FILE=os.devnull, PYTHONNOUSERSITE='1',
                  PYTHONDONTWRITEBYTECODE='1', GIT_CONFIG_NOSYSTEM='1',
                  GIT_CONFIG_GLOBAL=os.devnull)
    return result


def save_json(path, value):
    path = Path(path)
    temporary = path.with_name('.'+path.name+'.tmp')
    temporary.write_text(json.dumps(value, indent=2, ensure_ascii=True)+'\n', encoding='utf-8')
    os.replace(temporary, path)


def snapshot(root):
    """Capture tracker/provider/config regular files, excluding advisory lock mtimes."""
    root = Path(root)
    if not root.exists():
        return {}
    return {p.relative_to(root).as_posix(): (hashlib.sha256(p.read_bytes()).hexdigest(),
            p.stat().st_mode & 0o777, p.stat().st_mtime_ns)
            for p in root.rglob('*') if p.is_file() and not p.name.endswith('.lock')}


# Parent command receipts bind the guard to the actual child PID and a unique token.
# Offline controls are denied before socket I/O/DNS, even when a caller catches it.
# Strict ordinary policy additionally forbids provider imports, scans and workers.
STARTUP = r'''
import json, os, sys
if 'QT_WORKFLOW_POLICY' in os.environ:
    _policy = json.loads(os.environ['QT_WORKFLOW_POLICY'])
    _folder, _token = _policy['folder'], _policy['token']
    def _emit(suffix, value):
        with open(os.path.join(_folder, _token+suffix), 'a', encoding='utf-8') as f:
            f.write(json.dumps(value)+'\n')
    def _reject(kind):
        _emit('-attempts.jsonl', dict(kind=kind, pid=os.getpid(), token=_token))
        raise RuntimeError('workflow qualification forbids '+kind)
    # Compare canonical identities: the product opens canonical paths, while a
    # fixture may spell the same location through an alias such as macOS /var.
    _canonical = os.path.realpath
    _guarded = [_canonical(p) for p in _policy['protected']]
    _project = _canonical(_policy['project'])
    def _protected(value):
        if not isinstance(value, (str, bytes, os.PathLike)): return False
        path = _canonical(os.fsdecode(value))
        return any(path==p or path.startswith(p+os.sep) for p in _guarded)
    def _git_probe(argv):
        return (isinstance(argv, list) and len(argv)==6 and argv[:2]==['git','-C']
                and argv[3:]==['rev-parse','--verify','HEAD'] and _canonical(argv[2])==_project)
    def _audit(event, args):
        if event=='subprocess.Popen' and _git_probe(args[1]):
            return  # Existing read-only repository probe, not a provider worker.
        if event in ('socket.connect', 'socket.connect_ex', 'socket.getaddrinfo',
                     'socket.gethostbyname', 'socket.gethostbyaddr', 'socket.sendto', 'socket.bind'):
            _reject('network')
        if _policy['ordinary']:
            if event=='import' and args and args[0].startswith(('queuetie.provider_', 'queuetie.provider_plugins')):
                _reject('provider_import')
            if event in ('os.scandir', 'os.listdir') and args and _protected(args[0]):
                _reject('discovery')
            if event=='open' and args and _protected(args[0]):
                _reject('provider_read')
        if _policy['ordinary'] or _policy['metadata_only']:
            if event in ('subprocess.Popen', 'os.system', 'os.fork', 'os.forkpty', 'os.posix_spawn'):
                _reject('worker')
            if event in ('compile', 'exec'):
                name=args[1] if event=='compile' else getattr(args[0], 'co_filename', None)
                if _protected(name): _reject('provider_exec')
    sys.addaudithook(_audit)
    import queuetie
    _emit('-'+str(os.getpid())+'.json', dict(pid=os.getpid(), token=_token, active=True,
        network_blocked=True, ordinary=_policy['ordinary'], metadata_only=_policy['metadata_only'],
        package=os.path.dirname(os.path.realpath(queuetie.__file__)), executable=sys.executable,
        prefix=sys.prefix, sys_path=list(sys.path), environment_keys=sorted(os.environ)))
    if _policy.get('handoff'):
        import time
        from pathlib import Path
        from queuetie.model_validation import ModelAuthoringValidation
        _original = ModelAuthoringValidation.__call__
        def _barrier(self, proposal):
            receipt = _original(self, proposal)
            if not self.report['accepted']: raise RuntimeError('unaccepted handoff')
            Path(_policy['ready']).write_text(str(os.getpid()))
            deadline=time.monotonic()+30
            while not Path(_policy['release']).exists():
                if time.monotonic()>deadline: raise TimeoutError('handoff not released')
                time.sleep(0.01)
            return receipt
        ModelAuthoringValidation.__call__ = _barrier
'''

# The real worker uses -I -S, intentionally bypassing parent startup hooks.
# Therefore its *local synthetic fixture* has its own positively controlled
# network guard. No application safety boundary is weakened to instrument it.
PLUGIN = r'''
import fcntl, json, os, sys, time
from pathlib import Path
from queuetie.provider_api import ModelSpecResult, Diagnostic, InvalidModelSpecError

def record(kind, **extra):
    with open(EVENTS, 'a', encoding='utf-8') as f:
        f.write(json.dumps(dict(kind=kind, pid=os.getpid(), **extra))+'\n')
def audit(event, args):
    if event in ('socket.connect', 'socket.getaddrinfo', 'socket.gethostbyname',
                 'socket.gethostbyaddr', 'socket.sendto', 'socket.bind'):
        record('network_denied')
        raise RuntimeError('local fixture forbids network')
sys.addaudithook(audit)
# macOS adds __CF_USER_TEXT_ENCODING to every process, even under env -i; it
# carries no credential and cannot be withheld by the worker's allowlist.
credential_free=set(os.environ)<= {'HOME', 'TMPDIR', 'PATH', 'LANG', 'LC_CTYPE', '__CF_USER_TEXT_ENCODING'}
record('import', credential_free=credential_free)
if not credential_free: raise RuntimeError('unexpected worker environment')
print('PRIVATE-IMPORT')
class Plugin:
    api_version=1
    provider_id='workflow_demo'
    plugin_version='1.0'
    description_schema='workflow_demo.integration.v1'
    def parse_model_spec(self, raw_spec, *, config):
        record('parse', spec=raw_spec)
        print('PRIVATE-PARSE')
        if raw_spec=='invalid':
            raise InvalidModelSpecError('local invalid \x1b[31m\u202e specification',
                diagnostics=(Diagnostic('bad_spec', 'local rejection', 'error'),))
        if raw_spec=='crash': raise RuntimeError('PRIVATE-EXCEPTION')
        if raw_spec=='network-probe':
            import socket
            socket.getaddrinfo('localhost', 80)
        if raw_spec=='worker-barrier':
            fd=os.open(LOCK, os.O_RDWR)
            try: fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
            finally: os.close(fd)
            Path(WORKER_READY).write_text(str(os.getpid()))
            deadline=time.monotonic()+30
            while not Path(WORKER_RELEASE).exists():
                if time.monotonic()>deadline: raise TimeoutError('worker not released')
                time.sleep(0.01)
        return ModelSpecResult({'raw':raw_spec, 'credential_free':credential_free,
            'helper':Path(__file__).with_name('workflow-helper.txt').read_text(),
            'mode':config.get('mode')}, diagnostics=(Diagnostic('notice', 'local warning', 'warning'),))
plugin=Plugin()
'''


def harness_timeout(args, default=90, margin=30):
    """Wait at least as long as a command's own --timeout allowance, plus a margin.

    Corpus checks pass --timeout 300; a fixed 90 s harness limit killed them
    under parallel load while the command itself was still within its budget.
    """
    args = [str(a) for a in args]
    if '--timeout' in args[:-1]:
        try:
            return max(default, float(args[args.index('--timeout') + 1]) + margin)
        except ValueError:
            pass
    return default


class Workflow:
    def __init__(self, command, root, *, env=None, python=None, startup_directory=None, report_path=None):
        self.root = Path(root)
        self.root.mkdir(parents=True, exist_ok=False, mode=0o700)
        self.root.chmod(0o700)
        self.project, self.home, self.cwd, self.audit = (self.root/n for n in ('project Ω', 'home', 'outside', 'audit'))
        for p in (self.project, self.home, self.cwd, self.audit):
            p.mkdir(mode=0o700)
        self.command = list(map(str, command))
        self.python = str(python or sys.executable)
        self.environment = offline_environment(env)
        self.environment.update(HOME=str(self.home), XDG_CONFIG_HOME=str(self.home/'config'),
            XDG_STATE_HOME=str(self.home/'state'))
        config = self.home/'config/queuetie'
        config.mkdir(parents=True, mode=0o700)
        self.user_config=config/'queuetie.toml'
        self.user_config.write_text('schema=1\n[providers.limits]\ntimeout_seconds=30\n')
        self.config = self.project/'queuetie.toml'
        self.config.write_text('schema=1\n[providers.discovery]\ninclude_user=false\n'
            'include_entry_points=false\ndirectories=["plugins"]\n[providers.settings.workflow_demo]\nmode="project"\n')
        self.plugins = self.project/'plugins'; self.plugins.mkdir(mode=0o700)
        self.events = self.audit/'worker-events.jsonl'
        self.worker_ready, self.worker_release = self.audit/'worker-ready', self.audit/'worker-release'
        self.plugin = self.plugins/(PROVIDER+'.py')
        self.helper = self.plugins/'workflow-helper.txt'; self.helper.write_text('original helper')
        self.plugin.write_text('EVENTS='+repr(str(self.events))+'\nLOCK='+repr(str(self.project/'.task-state.lock'))+
            '\nWORKER_READY='+repr(str(self.worker_ready))+'\nWORKER_RELEASE='+repr(str(self.worker_release))+'\n'+PLUGIN)
        (self.plugins/(PROVIDER+'.provider.json')).write_text('{"schema_version":1,"files":["workflow-helper.txt"]}\n')
        self.hook = (Path(startup_directory) if startup_directory is not None else self.audit)/'sitecustomize.py'
        require(not self.hook.exists(), 'never overwrite existing startup instrumentation')
        self.report_path = Path(report_path) if report_path else None
        if self.report_path:
            require(not self.report_path.exists(), 'never overwrite scenario evidence')
        # Exclusive open also rejects dangling symlinks; cleanup owns only this file.
        with self.hook.open('x', encoding='utf-8') as f:
            f.write(STARTUP)
        # The wrapper replaces PYTHONPATH for its CLI. Direct positive-control
        # interpreter calls must still load the same disposable startup hook.
        old = self.environment.get('PYTHONPATH')
        self.environment['PYTHONPATH'] = str(self.hook.parent)+(os.pathsep+old if old else '')
        self.report = dict(schema_version=1, task='16.08', passed=False, status='running',
            phases=[], commands=[], controls=[], checks=[], barriers=[], started_at=datetime.now(timezone.utc).isoformat(),
            environment_keys=sorted(self.environment), package=None, guard_removed=False)
        self.phase = 'setup'
        self.save()

    def save(self):
        if self.report_path:
            save_json(self.report_path, self.report)

    def close(self):
        self.hook.unlink()
        self.report['guard_removed'] = not self.hook.exists()
        self.report['worker_events'] = self.worker_events()
        self.report['finished_at'] = datetime.now(timezone.utc).isoformat()
        self.save()

    def worker_events(self):
        return [json.loads(s) for s in self.events.read_text().splitlines()] if self.events.exists() else []

    def tracker(self):
        return {n: (p.read_bytes(), p.stat().st_mode & 0o777, p.stat().st_mtime_ns)
                for n in TRACKER_FILES if (p := self.project/n).exists()}

    def policy(self, *, ordinary=False, metadata=False, handoff=False):
        token = uuid.uuid4().hex
        return dict(folder=str(self.audit), project=str(self.project), token=token, ordinary=ordinary, metadata_only=metadata,
            protected=[str(self.plugins), str(self.home/'config/queuetie/providers')],
            handoff=handoff, ready=str(self.audit/(token+'-ready')), release=str(self.audit/(token+'-release')))

    def argv(self, args, *, project=True, human=False):
        return [*self.command, *(['--root', str(self.project)] if project else []),
                *map(str, args), *([] if human else ['--json'])]

    def environment_for(self, policy):
        return dict(self.environment, QT_WORKFLOW_POLICY=json.dumps(policy))

    def finish(self, proc, out, err, *, args, policy, expected, argv, human=False, control=None):
        row = dict(phase=self.phase, argv=argv, cwd=str(self.cwd), pid=proc.pid,
            exit_code=proc.returncode, expected=expected, stdout=out.decode('utf-8'), stderr=err.decode('utf-8'),
            ordinary=policy['ordinary'], metadata_only=policy['metadata_only'], command=args[0] if args else None,
            human=human, control=control)
        target = self.audit/(policy['token']+'-'+str(proc.pid)+'.json')
        attempts = self.audit/(policy['token']+'-attempts.jsonl')
        row['guard'] = json.loads(target.read_text()) if target.exists() else None
        row['attempts'] = [json.loads(s) for s in attempts.read_text().splitlines()] if attempts.exists() else []
        self.report['controls' if control else 'commands'].append(row); self.save()
        require(row['guard'] is not None, 'guard missing from real child '+str(proc.pid))
        g = row['guard']
        require(g['pid']==proc.pid and g['token']==policy['token'] and g['active'] is True,
                'guard receipt does not identify real command')
        if self.report['package'] is None: self.report['package'] = g['package']
        require(g['package']==self.report['package'], 'commands used different application packages')
        require(proc.returncode==expected, 'command outcome mismatch: '+repr(row))
        if control:
            require(any(a['kind']==control and a['pid']==proc.pid and a['token']==g['token']
                        for a in row['attempts']), 'negative control did not exercise its guard')
            return row
        require(not row['attempts'], 'guard intercepted command work: '+repr(row))
        if human:
            require(not (err if expected==0 else out), 'human output used wrong stream')
            text=(out if expected==0 else err).decode('utf-8')
            require('\x1b' not in text and '\u202e' not in text and 'PRIVATE-' not in text, 'unsafe human stream')
            return text
        return document(out, err, code=expected, command=args[0])

    def run(self, *args, expected=0, project=True, human=False, ordinary=False, metadata=False,
            raw=None, readonly=False):
        policy=self.policy(ordinary=ordinary, metadata=metadata)
        argv=self.argv(args, project=project, human=human)
        before = (snapshot(self.project), snapshot(self.home)) if readonly else None
        events=self.worker_events()
        with subprocess.Popen(argv, cwd=self.cwd, env=self.environment_for(policy), stdin=subprocess.PIPE,
                stdout=subprocess.PIPE, stderr=subprocess.PIPE, start_new_session=True) as p:
            try:
                out, err=p.communicate(raw, timeout=harness_timeout(args))
            except BaseException:
                self.kill(p); raise
            result=self.finish(p, out, err, args=args, policy=policy, expected=expected, argv=argv, human=human)
        row=self.report['commands'][-1]
        row['readonly']=readonly
        if readonly:
            after=(snapshot(self.project),snapshot(self.home))
            row['readonly_preserved']=before==after
            row['input_sha256']=hashlib.sha256(json.dumps(before,sort_keys=True).encode()).hexdigest()
            require(before==after, 'read-only command changed project or trust/config')
        if ordinary or metadata:
            row['provider_free_verified']=self.worker_events()==events
            require(row['provider_free_verified'], 'provider-free command executed fixture code')
        self.save()
        return result

    @staticmethod
    def kill(process):
        if process.poll() is None:
            try: os.killpg(process.pid, signal.SIGKILL)
            except ProcessLookupError: pass
        process.communicate(timeout=10)

    def wait(self, path, process):
        deadline=time.monotonic()+30
        while not path.exists():
            if process.poll() is not None:
                raise ValueError('barrier command exited early: '+repr(process.communicate()))
            require(time.monotonic()<deadline, 'barrier not reached')
            time.sleep(0.01)

    def control(self, name, code, *, ordinary=False, metadata=False):
        policy=self.policy(ordinary=ordinary, metadata=metadata)
        argv=[self.python,'-B','-c',code]
        with subprocess.Popen(argv, cwd=self.cwd, env=self.environment_for(policy), stdout=subprocess.PIPE,
                stderr=subprocess.PIPE, start_new_session=True) as p:
            try: out,err=p.communicate(timeout=30)
            except BaseException: self.kill(p); raise
            return self.finish(p,out,err,args=(),policy=policy,expected=1,argv=argv,control=name)

    def approve(self):
        artifact=self.run('providers','show',PROVIDER,'--review',metadata=True,readonly=True)['artifact']
        self.run('providers','approve',PROVIDER,'--candidate',artifact['identity']['candidate_id'],
                 '--fingerprint',artifact['fingerprint'],metadata=True)
        return artifact

    def handoff(self, name, change, *, expected=2, stale=True):
        args=('edit','first','--model-provider',PROVIDER,'--model-spec','candidate-'+name,'--model-validation','required')
        policy=self.policy(handoff=True); argv=self.argv(args)
        with subprocess.Popen(argv,cwd=self.cwd,env=self.environment_for(policy),stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,start_new_session=True) as p:
            try:
                self.wait(Path(policy['ready']),p)
                change(); before=self.tracker()
                Path(policy['release']).write_text('release')
                out,err=p.communicate(timeout=45)
                result=self.finish(p,out,err,args=args,policy=policy,expected=expected,argv=argv)
                if expected:
                    require(result['code']=='conflict', 'stale publication did not conflict')
                    require(before==self.tracker(), 'rejected publication changed tracker files')
                    if stale:
                        require(result['details']['reason']=='model_validation_stale' and
                            result['details']['publication']=='not-started' and
                            result['details']['model_validation']['accepted'], 'missing original accepted validation')
                self.report['barriers'].append(dict(name=name, ready=True, expected=expected,
                    pid=p.pid, token=policy['token'], preserved_on_conflict=before==self.tracker() if expected else None))
                self.save(); return result
            finally:
                if p.poll() is None: self.kill(p)

    def check(self, name, condition=True):
        require(condition, 'workflow check failed: '+name)
        require(name not in self.report['checks'], 'duplicate workflow assertion name: '+name)
        self.report['checks'].append(name); self.save()

    def phase_done(self):
        require(self.phase not in self.report['phases'], 'duplicate completed phase')
        self.report['phases'].append(self.phase); self.save()
