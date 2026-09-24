"""Same strict result boundary in source, wrapper interpreter and installed wheel."""
from __future__ import annotations

import json
import os
from pathlib import Path
import subprocess

DRIVER = r'''
import json
import sys
from queuetie import provider_json, provider_results, provider_transport
from queuetie.provider_api import Diagnostic, ModelSpecResult, InvalidModelSpecError, InvalidProviderConfigError
from queuetie.provider_contract import PluginIdentity
from queuetie.provider_results import ModelResolution, result_from_plugin, result_from_exception, render_resolution
from queuetie.provider_transport import encode_worker_reply, decode_worker_reply, accept_worker_reply
pair = {'provider':'fixture', 'spec':'\ufeff  café 🧠\r\n\t${HOME}\x1b\u202e'}
identity = PluginIdentity(1, 'fixture', '7.3+fixture', 'fixture.model.v2')
diagnostic = Diagnostic('fixture.warning', '\x1b]52;c;payload\x07\u202e', 'warning', 0, 1)
raw_result = ModelSpecResult({'raw':pair['spec'], 'options':{'boolean':True}}, (diagnostic,))
result = result_from_plugin(pair, identity, raw_result)
assert result.status == 'valid' and result.validation_scope == 'local'
payload = encode_worker_reply(result, request_id='fixture:14.02')
assert payload.isascii() and b'\x1b' not in payload
assert decode_worker_reply(payload, request_id='fixture:14.02', model_override=pair, expected_plugin=identity) == result
shown = render_resolution(result)
assert all(32 <= ord(c) <= 126 for c in shown)
assert json.loads(shown) == result.to_dict()
raw_result.description['options']['boolean'] = False
assert result.description['options']['boolean'] is True
report = result.to_dict(); report['model_override']['spec'] = 'tampered'
assert result.model_override == pair
states = {'valid'}
for status, reason, request in [('not_applicable','no_override',None), ('unchecked','not_requested',pair),
                              ('unvalidated','provider_missing',pair)]:
    item = ModelResolution(model_override=request, status=status, reason=reason)
    assert item.description is None and item.model_override == request
    states.add(item.status)
for error, status, reason in [(InvalidModelSpecError('bad'),'invalid','invalid_model_spec'),
                             (InvalidProviderConfigError('config'),'plugin_error','invalid_provider_config'),
                             (RuntimeError('secret'),'plugin_error','plugin_exception')]:
    item = result_from_exception(pair, identity, error)
    assert item.status == status and item.reason == reason and item.model_override == pair and item.description is None
    states.add(item.status)
for invalid in ({'number':float('nan')}, {'value':object()}):
    item = result_from_plugin(pair, identity, ModelSpecResult(invalid))
    assert item.reason == 'invalid_plugin_result' and item.model_override == pair
for bad in (b'{"x":1,"x":2}', b'{}', payload.replace(b'"protocol_version":1',b'"protocol_version":true')):
    item = accept_worker_reply(bad, request_id='fixture:14.02', model_override=pair)
    assert item.status == 'plugin_error' and item.reason == 'worker_protocol_error'
    assert item.model_override == pair and item.description is None
assert states == {'not_applicable','unchecked','valid','unvalidated','invalid','plugin_error'}
assert 'queuetie.provider_plugins' not in sys.modules
print(json.dumps({'passed':True,'statuses':sorted(states),'bound_reply':True,'detached':True,
    'safe_display':True,'no_provider_execution':True,'interpreter':sys.executable,
    'origins':{m.__name__:m.__file__ for m in (provider_json,provider_results,provider_transport)}}))
'''


def run_scenario(python, root, *, env=None):
    root = Path(root); root.mkdir(parents=True, exist_ok=False)
    driver = root/'results_driver.py'; driver.write_text(DRIVER, encoding='utf-8')
    environment = dict(os.environ if env is None else env)
    result = subprocess.run([str(python), '-B', str(driver)], cwd=root, env=environment,
                            text=True, encoding='utf-8', capture_output=True, timeout=30)
    assert result.returncode == 0, result.stdout + result.stderr
    assert not result.stderr, result.stderr
    report = json.loads(result.stdout)
    assert report['passed'] and report['safe_display'] and report['bound_reply'], report
    return report
