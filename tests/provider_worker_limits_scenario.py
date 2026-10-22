"""Same process-tree/cancellation acceptance in source, wrapper and wheel installs.

Linux orphan reaping is enabled ONLY in this disposable test supervisor, never in
queuetie or a caller's application. Other POSIX systems own orphan reaping via
init; the scenario reports that narrower observation instead of claiming waitpid.
"""
from __future__ import annotations

import json
import os
from pathlib import Path
import subprocess

DRIVER = r'''
import ctypes,hashlib,json,os,signal,subprocess,sys,threading,time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from queuetie import provider_worker
from queuetie.provider_worker import WorkerTarget,WorkerLimits,CancellationToken,execute_provider
root=Path.cwd()
# A non-interactive shell starts background commands (`cmd &`) with SIGINT
# ignored, and Python keeps an inherited SIG_IGN, so the interrupt case's real
# SIGINT would be dropped (44.04). This supervisor owns its own disposition.
signal.signal(signal.SIGINT,signal.default_int_handler)
subreaper=False
if sys.platform.startswith('linux'):
    libc=ctypes.CDLL(None,use_errno=True)
    if libc.prctl(36,1,0,0,0)!=0:raise OSError(ctypes.get_errno(),'test supervisor subreaper')
    subreaper=True
child_source="""import json,os,signal,sys,time
signal.signal(signal.SIGTERM,signal.SIG_IGN)
with open(sys.argv[1],'w') as f: json.dump({'pid':os.getpid(),'group':os.getpgrp()},f)
while True: time.sleep(60)
"""
(root/'child.py').write_text(child_source)
plugin_source="""import json,os,signal,subprocess,sys,time
from queuetie.provider_api import ModelSpecResult
class Plugin:
    api_version=1
    provider_id='fixture'
    plugin_version='limits.1'
    description_schema='fixture.model.v1'
    def parse_model_spec(self,raw_spec,*,config):
        action=config['action']
        if action=='cancel':signal.signal(signal.SIGTERM,signal.SIG_IGN)
        detached=action=='escaped'
        output=subprocess.DEVNULL if action in ('success','escaped') else None
        child=subprocess.Popen([sys.executable,'-I','-S','-B',config['child_source'],config['child_marker']],
            stdin=subprocess.DEVNULL,stdout=output,stderr=output,start_new_session=detached)
        while not os.path.exists(config['child_marker']):time.sleep(0.005)
        with open(config['worker_marker'],'w') as f:json.dump({'pid':os.getpid(),'group':os.getpgrp()},f)
        if action=='exit':os._exit(0)
        if action=='flood':
            while True:os.write(1,b'x'*65536)
        if action in ('cancel','interrupt'):
            while True:time.sleep(60)
        return ModelSpecResult({'child':child.pid,'raw':raw_spec,'cwd':os.getcwd()})
plugin=Plugin()
"""
plugin=root/'selected.py';plugin.write_text(plugin_source)
target=WorkerTarget('fixture','file',str(plugin),hashlib.sha256(plugin.read_bytes()).hexdigest())
pair={'provider':'fixture','spec':'  exact é🧠\r\n'}
rows=[]

def wait_record(path):
    stop=time.monotonic()+20
    while True:
        try:return json.loads(path.read_text())
        except (FileNotFoundError,json.JSONDecodeError):pass
        if time.monotonic()>=stop:raise AssertionError('fixture barrier not reached')
        time.sleep(0.005)

def no_running_child(pid):
    stop=time.monotonic()+5
    while time.monotonic()<stop:
        try:
            actual,status=os.waitpid(pid,os.WNOHANG)
            if actual==pid:return {'pid':pid,'reaped_by_supervisor':True,'exit_code':os.waitstatus_to_exitcode(status)}
        except ChildProcessError:
            try:os.kill(pid,0)
            except ProcessLookupError:return {'pid':pid,'reaped_by_supervisor':False,'gone':True}
            state=subprocess.run(['ps','-o','stat=','-p',str(pid)],capture_output=True,text=True,timeout=5).stdout.strip()
            if not state or state.startswith('Z'):
                return {'pid':pid,'reaped_by_supervisor':False,'nonrunning_state':state}
        time.sleep(0.01)
    raise AssertionError('supported descendant still running')

def leader_reaped(pid):
    try:os.waitpid(pid,os.WNOHANG)
    except ChildProcessError:return True
    raise AssertionError('worker leader was not already reaped by queuetie')

for action in ('cancel','exit','success','flood','interrupt','escaped'):
    child_marker=root/(action+'.child');worker_marker=root/(action+'.worker')
    config={'action':action,'child_source':str(root/'child.py'),'child_marker':str(child_marker),'worker_marker':str(worker_marker)}
    token=CancellationToken();report=None
    try:
        if action=='cancel':
            with ThreadPoolExecutor(1) as pool:
                future=pool.submit(execute_provider,target,model_override=pair,config=config,approved=True,
                    cancellation=token,user_limits=WorkerLimits(timeout_seconds=30),project_limits={'capture_max_bytes':4096})
                try:wait_record(worker_marker)
                finally:token.cancel()
                report=future.result(timeout=15)
            assert report.resolution.reason=='worker_cancelled',report
            assert report.returncode==-signal.SIGKILL,report
            assert report.cleanup.kill_sent and report.cleanup.term_sent,report
        elif action=='interrupt':
            barrier=[]
            def interrupt():
                # A slow worker is reported as such, never as a lost interrupt.
                try:wait_record(worker_marker)
                except AssertionError as error:barrier.append(error);return
                os.kill(os.getpid(),signal.SIGINT)
            t=threading.Thread(target=interrupt);t.start()
            try:
                execute_provider(target,model_override=pair,config=config,approved=True,
                                 user_limits=WorkerLimits(timeout_seconds=30))
            except KeyboardInterrupt:interrupted=True
            else:interrupted=False
            t.join(timeout=15)
            assert not t.is_alive()
            if barrier:raise barrier[0]
            if not interrupted:raise AssertionError('host interrupt did not propagate')
        else:
            report=execute_provider(target,model_override=pair,config=config,approved=True,
                user_limits=WorkerLimits(timeout_seconds=2),project_limits={'capture_max_bytes':4096})
            if action=='exit':
                assert report.returncode==0 and report.resolution.reason=='worker_timeout',report
                assert not report.stdout_complete and not report.stderr_complete
            elif action=='flood':
                assert report.resolution.reason=='worker_output_limit' and len(report.stdout)==4096,report
                assert report.stdout_truncated
            else:
                assert report.resolution.status=='valid',report
                assert report.stdout_complete and report.stderr_complete
                assert report.resolution.description['raw']==pair['spec']
                assert not Path(report.resolution.description['cwd']).exists()
        child=wait_record(child_marker);worker=wait_record(worker_marker)
        assert worker['group']==worker['pid'] and worker['group']!=os.getpgrp()
        assert leader_reaped(worker['pid'])
        if report:
            assert report.pid==worker['pid'] and report.cleanup.leader_reaped
            assert not report.cleanup.errors,report.cleanup
        if action=='escaped':
            assert child['group']==child['pid'] and child['group']!=worker['group']
            os.kill(child['pid'],0) # Positive control: not claimed as supported cleanup.
            os.kill(child['pid'],signal.SIGKILL)
        else:assert child['group']==worker['group']
        observation=no_running_child(child['pid'])
        if subreaper:assert observation['reaped_by_supervisor'],observation
        rows.append({'case':action,'leader_reaped':True,'child':observation,
            'reason':'KeyboardInterrupt' if report is None else report.resolution.reason,
            'escaped_child_cleaned_by_test_only':action=='escaped'})
    finally:
        # Assertion failures must never leave the test's intentionally bad children.
        for path,is_group in ((worker_marker,True),(child_marker,False)):
            try:pid=json.loads(path.read_text())['pid']
            except (FileNotFoundError,json.JSONDecodeError):continue
            try:
                if is_group:os.killpg(pid,signal.SIGKILL)
                else:os.kill(pid,signal.SIGKILL)
            # macOS reports EPERM for a group whose members exited but are unreaped.
            except (ProcessLookupError,PermissionError):pass
        try:
            pid=json.loads(child_marker.read_text())['pid']
            no_running_child(pid)
        except (FileNotFoundError,json.JSONDecodeError):pass
print(json.dumps({'passed':True,'rows':rows,'test_supervisor_subreaper':subreaper,
    'separate_clean_host_json':True,'origin':provider_worker.__file__}))
'''


def run_scenario(python, root, *, env=None):
    root=Path(root);root.mkdir(parents=True,exist_ok=False)
    driver=root/'limits_driver.py';driver.write_text(DRIVER,encoding='utf-8')
    environment=dict(os.environ if env is None else env)
    environment.update(PYTHONDONTWRITEBYTECODE='1',PYTHONNOUSERSITE='1')
    result=subprocess.run([str(python),'-B',str(driver)],cwd=root,env=environment,
                          text=True,encoding='utf-8',capture_output=True,timeout=120)
    if result.returncode:
        raise AssertionError(f'worker limits scenario failed ({result.returncode}): {result.stderr}')
    if result.stderr:
        raise AssertionError(f'worker limits leaked host stderr: {result.stderr}')
    report=json.loads(result.stdout)
    if not report['passed'] or len(report['rows'])!=6:raise AssertionError(report)
    return report
