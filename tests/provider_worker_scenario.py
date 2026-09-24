"""One real host/worker scenario for source, wrapper and installed-wheel use."""
from __future__ import annotations

import json
import os
from pathlib import Path
import subprocess

DRIVER = r'''
import hashlib,json,os,sys
from pathlib import Path
from queuetie import provider_worker,provider_worker_protocol
from queuetie.provider_worker import WorkerTarget,execute_provider
root=Path.cwd()
pair={'provider':'fixture','spec':'\ufeff  café 🧠\r\n\t${HOME}\x1b\u202e'}
code="""import os,sys
from queuetie.provider_api import ModelSpecResult,InvalidModelSpecError,InvalidProviderConfigError
print('IMPORT STDOUT')
os.write(2,b'IMPORT STDERR\\xff')
class Plugin:
    api_version=1
    provider_id='fixture'
    plugin_version='scenario.1'
    description_schema='fixture.model.v1'
    def parse_model_spec(self,raw_spec,*,config):
        from queuetie import provider_worker_process
        print('PARSE STDOUT')
        os.write(2,b'PARSE STDERR')
        if config.get('action')=='reject': raise InvalidModelSpecError('bad model')
        if config.get('action')=='config': raise InvalidProviderConfigError('bad config')
        if config.get('action')=='exit': os._exit(19)
        return ModelSpecResult({'raw':raw_spec,'config':config,'pid':os.getpid(),
            'cwd':os.getcwd(),'isolated':sys.flags.isolated,'origin':provider_worker_process.__file__,
            'secret':os.environ.get('FIXTURE_SECRET')})
plugin=Plugin()
"""
def file_target(name,source):
    p=root/name
    p.write_text(source,encoding='utf-8')
    return WorkerTarget('fixture','file',str(p),hashlib.sha256(p.read_bytes()).hexdigest())
target=file_target('selected file.py',code)
(root/'unrelated.py').write_text("raise RuntimeError('UNRELATED PROVIDER')")
(root/'sitecustomize.py').write_text("raise RuntimeError('SITE POISON')")
(root/'json.py').write_text("raise RuntimeError('CWD POISON')")
os.environ['PYTHONPATH']=str(root)
os.environ['FIXTURE_SECRET']='not a provider setting'
report=execute_provider(target,model_override=pair,config={'mode':'exact'},approved=True)
assert report.resolution.status=='valid',report
assert report.stdout==b'IMPORT STDOUT\nPARSE STDOUT\n'
assert report.stderr==b'IMPORT STDERR\xffPARSE STDERR'
data=report.resolution.description
assert data['pid']==report.pid and data['pid']!=os.getpid()
assert data['raw']==pair['spec'] and data['config']=={'mode':'exact'}
assert data['isolated']==1 and data['secret'] is None
assert not Path(data['cwd']).exists()
origin=data['origin']
statuses=['valid']
for action,status,reason in [('reject','invalid','invalid_model_spec'),('config','plugin_error','invalid_provider_config'),
                            ('exit','plugin_error','worker_terminated')]:
    item=execute_provider(target,model_override=pair,config={'action':action},approved=True)
    assert (item.resolution.status,item.resolution.reason)==(status,reason),item
    assert item.resolution.model_override==pair and item.resolution.description is None
    statuses.append(reason)
missing=file_target('missing dependency.py','import fixture_missing_dependency_1403')
item=execute_provider(missing,model_override=pair,config={},approved=True)
assert item.resolution.reason=='missing_dependency'
wrong=file_target('wrong identity.py',code.replace("provider_id='fixture'","provider_id='other'"))
item=execute_provider(wrong,model_override=pair,config={},approved=True)
assert item.resolution.reason=='provider_identity_mismatch'
assert item.stdout==b'IMPORT STDOUT\n'
Path(target.target).write_text("raise RuntimeError('CHANGED AFTER REVIEW')")
item=execute_provider(target,model_override=pair,config={},approved=True)
assert item.resolution.reason=='import_failed' and item.resolution.diagnostics[0].code=='candidate_changed'
assert item.stdout==b'' and item.stderr==b''
unapproved=execute_provider(target,model_override=pair,config={},approved=False)
assert unapproved.resolution.reason=='provider_untrusted' and unapproved.pid is None
installation=root/'explicit installation'; package=installation/'registered_fixture'
package.mkdir(parents=True)
(package/'__init__.py').write_text("print('PACKAGE INIT')")
(package/'helper.py').write_text("VALUE='relative'")
(package/'provider.py').write_text(code.replace('import os,sys','import os,sys\nfrom .helper import VALUE'))
(installation/'ignored.pth').write_text("import sys; raise RuntimeError('PTH POISON')\n")
entry=WorkerTarget('fixture','entry_point','registered_fixture.provider:plugin',import_root=str(installation))
item=execute_provider(entry,model_override=pair,config={},approved=True)
assert item.resolution.status=='valid',item
assert item.stdout==b'PACKAGE INIT\nIMPORT STDOUT\nPARSE STDOUT\n'
assert item.resolution.description['origin']==origin
assert 'registered_fixture' not in sys.modules
assert not any(name.startswith('_queuetie_selected_') for name in sys.modules)
print(json.dumps({'passed':True,'host_pid':os.getpid(),'worker_pid':report.pid,
    'isolated':True,'separate_binary_streams':True,'selected_file_and_entry_point':True,
    'no_ambient_imports':True,'typed_failures':statuses,'ordinary_cli_unchanged':True,
    'origins':{'host':provider_worker.__file__,'protocol':provider_worker_protocol.__file__,'child':origin}}))
'''


def run_scenario(python, root, *, env=None):
    root=Path(root);root.mkdir(parents=True,exist_ok=False)
    driver=root/'worker_driver.py';driver.write_text(DRIVER,encoding='utf-8')
    environment=dict(os.environ if env is None else env)
    result=subprocess.run([str(python),'-B',str(driver)],cwd=root,env=environment,
                          text=True,encoding='utf-8',capture_output=True,timeout=60)
    assert result.returncode==0, result.stdout+result.stderr
    assert not result.stderr, result.stderr
    report=json.loads(result.stdout)  # Exactly one host JSON document; no plugin chatter.
    assert report['passed'] and report['separate_binary_streams'],report
    assert report['host_pid']!=report['worker_pid'],report
    return report
