"""16.07: real CLI handoff/worker barriers in source, wrapper and installed wheel.

A test-only startup shim announces the existing unlocked validation handoff; it
never changes a decision or report. Actual local workers, writers, editors and
trust administration still execute through normal public commands.
"""
from __future__ import annotations
import json
import os
from pathlib import Path
import shlex
import signal
import subprocess
import sys
import time

from model_cli_contract_scenario import document
from queuetie import __version__

STARTUP = '''import os
if os.environ.get('QT_STALE_READY'):
    import time
    from pathlib import Path
    from queuetie.model_validation import ModelAuthoringValidation
    _original = ModelAuthoringValidation.__call__
    def _barrier(self, proposal):
        receipt = _original(self, proposal)
        assert self.report['accepted']
        Path(os.environ['QT_STALE_READY']).write_text(str(os.getpid()))
        deadline = time.monotonic() + 30
        while not Path(os.environ['QT_STALE_RELEASE']).exists():
            if time.monotonic() > deadline: raise TimeoutError('test handoff not released')
            time.sleep(0.01)
        return receipt
    ModelAuthoringValidation.__call__ = _barrier
'''
PLUGIN = '''import fcntl, os, time
from pathlib import Path
from queuetie.provider_api import ModelSpecResult
print("PRIVATE-IMPORT")
class Plugin:
 api_version=1
 provider_id="example"
 plugin_version="1.0"
 description_schema="example.publication.v1"
 def parse_model_spec(self, raw_spec, *, config):
  if raw_spec == "pause-worker":
   # A real plugin verifies that neither reader nor writer lock surrounds it.
   fd = os.open(LOCK, os.O_RDWR)
   try: fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
   finally: os.close(fd)
   Path(READY).write_text(str(os.getpid()))
   while not Path(RELEASE).exists(): time.sleep(0.01)
  return ModelSpecResult({"raw":raw_spec})
plugin=Plugin()
'''


def run_scenario(command, root, *, env=None, startup_directory=None):
    root = Path(root); root.mkdir(mode=0o700, parents=True, exist_ok=False)
    root.chmod(0o700)
    project = root/'project'; project.mkdir(mode=0o700)
    home = root/'home'; home.mkdir(mode=0o700)
    guard = root/'startup'; guard.mkdir(mode=0o700)
    hook = (Path(startup_directory) if startup_directory else guard)/'sitecustomize.py'
    assert not hook.exists(), 'do not overwrite existing startup instrumentation'
    hook.write_text(STARTUP)
    environment = dict(os.environ if env is None else env, HOME=str(home),
        XDG_CONFIG_HOME=str(home/'config'), XDG_STATE_HOME=str(home/'state'),
        PYTHONDONTWRITEBYTECODE='1')
    if startup_directory is None:
        environment['PYTHONPATH'] = str(guard) + (os.pathsep+environment['PYTHONPATH'] if environment.get('PYTHONPATH') else '')
    config_dir = home/'config/queuetie'; config_dir.mkdir(mode=0o700, parents=True)
    user_config = config_dir/'queuetie.toml'
    user_config.write_text('schema=1\n[providers.limits]\ntimeout_seconds=30\n'); user_config.chmod(0o600)
    ready, release = root/'handoff-ready', root/'handoff-release'
    worker_ready, worker_release = root/'worker-ready', root/'worker-release'
    records, checks = [], []

    def argv(args):
        return [*map(str,command),'--root',str(project),*map(str,args),'--json']

    def record(args, proc, expected):
        row = dict(argv=argv(args), exit_code=proc.returncode, expected=expected,
                   stdout=proc.stdout.decode(), stderr=proc.stderr.decode())
        records.append(row); assert proc.returncode==expected, row
        return document(proc.stdout,proc.stderr,code=expected,command=args[0])

    def run(*args, code=0):
        return record(args,subprocess.run(argv(args),cwd=root,env=environment,capture_output=True,timeout=90),code)

    def managed():
        return {p.name:(p.read_bytes(),p.stat().st_mode,p.stat().st_mtime_ns)
                for p in project.iterdir() if p.name in
                {'TASKS.md','TODO.md','DONE.md','task-state.json','queuetie.toml','task-policy.json'}}

    def wait(marker, proc):
        deadline = time.monotonic()+30
        while not marker.exists():
            assert proc.poll() is None, proc.communicate()
            assert time.monotonic()<deadline, 'barrier was not reached'
            time.sleep(0.01)

    pair_flags = ('--model-provider','example','--model-spec','reviewed','--model-validation','required')

    def delayed(change, *, code=2, args=None, stale=True, interrupt=False):
        ready.unlink(missing_ok=True); release.unlink(missing_ok=True)
        args = args or ('edit','first',*pair_flags)
        process = subprocess.Popen(argv(args),cwd=root,env=dict(environment,
            QT_STALE_READY=str(ready),QT_STALE_RELEASE=str(release)), stdout=subprocess.PIPE,stderr=subprocess.PIPE)
        try:
            wait(ready,process)
            change(); before=managed()
            if interrupt: process.send_signal(signal.SIGINT)
            else: release.write_text('release')
            out,err=process.communicate(timeout=30)
            result = record(args,subprocess.CompletedProcess(argv(args),process.returncode,out,err),code)
            if code:
                assert managed()==before, 'failed authoring published tracker inputs'
                assert result['code']==('interrupted' if interrupt else 'conflict'),result
                if stale:
                    assert result['details']['reason']=='model_validation_stale',result
                    assert result['details']['publication']=='not-started',result
                    assert result['details']['model_validation']['accepted'],result
            return result
        finally:
            if process.poll() is None: process.kill();process.communicate(timeout=10)

    try:
        run('init')
        config=project/'queuetie.toml'
        config.write_text(config.read_text()+'\n[providers.discovery]\ninclude_user=false\ninclude_entry_points=false\ndirectories=["plugins"]\n')
        plugins=project/'plugins';plugins.mkdir(mode=0o700)
        plugin=plugins/'example.py'
        text='LOCK='+repr(str(project/'.task-state.lock'))+'\nREADY='+repr(str(worker_ready))+'\nRELEASE='+repr(str(worker_release))+'\n'+PLUGIN
        plugin.write_text(text)
        helper=plugins/'helper.py';helper.write_text('VALUE="reviewed"\n')
        (plugins/'example.provider.json').write_text('{"schema_version":1,"files":["helper.py"]}')
        run('add','01.01','--title','First','--aliases','first')
        run('add','01.02','--title','Second')

        def approve():
            artifact=run('providers','show','example','--review')['artifact']
            run('providers','approve','example','--candidate',artifact['identity']['candidate_id'],'--fingerprint',artifact['fingerprint'])
            return artifact
        artifact=approve()
        delayed(lambda: run('edit','first','--title','Concurrent independent title'),code=0)
        assert run('status','first')['title']=='Concurrent independent title'
        checks.append('independent-writer-after-validation')

        delayed(lambda: helper.write_text('VALUE="replaced after validation"\n'))
        checks.append('declared-helper-replacement')
        approve()
        delayed(lambda: run('providers','revoke','example','--candidate',artifact['identity']['candidate_id']))
        checks.append('explicit-revocation')
        approve()

        # User configuration does not share the tracker lock; pin its generation.
        user_original=user_config.read_text()
        delayed(lambda: user_config.write_text(user_original+'\n[providers.bindings]\nexample="'+artifact['identity']['candidate_id']+'"\n'))
        checks.append('user-binding-change')
        user_config.write_text(user_original)

        def retarget():
            run('edit','01.01','--aliases')
            run('edit','01.02','--aliases','first')
        delayed(retarget,stale=False)
        checks.append('alias-retargeting')
        run('edit','01.02','--aliases');run('edit','01.01','--aliases','first')
        delayed(lambda: run('add','--title','Independent add'),args=('add','--title','Validated add',*pair_flags),stale=False)
        assert run('status','01.03')['title']=='Independent add'
        checks.append('automatic-candidate-conflict')

        delayed(lambda: None,code=130,stale=False,interrupt=True)
        checks.append('handoff-interruption')

        # Description editor success followed by stale validation retains its draft.
        editor=root/'editor.py';editor.write_text('from pathlib import Path\nimport sys\nPath(sys.argv[-1]).write_text("Retained editor draft.")\n')
        environment.update(EDITOR=shlex.join([sys.executable,str(editor)]),VISUAL='')
        rejected=delayed(lambda: helper.write_text('VALUE="editor race"\n'),args=('edit','first','--editor',*pair_flags))
        assert Path(rejected['details']['draft_path']).read_text()=='Retained editor draft.'
        checks.append('editor-draft-retained-on-conflict')
        approve()

        # A real worker stays alive while a separate command writes the target.
        args=('edit','first','--model-provider','example','--model-spec','pause-worker','--model-validation','required')
        proc=subprocess.Popen(argv(args),cwd=root,env=environment,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
        try:
            wait(worker_ready,proc)
            run('edit','first','--title','Writer while plugin is running')
            worker_release.write_text('release')
            out,err=proc.communicate(timeout=30)
            result=record(args,subprocess.CompletedProcess(argv(args),proc.returncode,out,err),0)
            assert result['title']=='Writer while plugin is running'
            assert result['model_validation']['results'][0]['model_resolution']['status']=='valid'
            checks.append('worker-lock-free-with-concurrent-writer')
        finally:
            if proc.poll() is None:proc.kill();proc.communicate(timeout=10)

        # Final unchanged validation is still a byte/mode/mtime no-op.
        before=managed();run(*args);assert managed()==before
        checks.append('same-request-fresh-validation-noop')
        run('check','--generated','--strict-evidence')
        return dict(passed=True,commands=len(records),barrier_checks=len(checks)-1,scenario_checks=len(checks),checks=checks,records=records,
                    worker_lock_free=True,stale_conflicts=True,editor_draft_preserved=True,version=__version__)
    finally:
        hook.unlink(missing_ok=True)
