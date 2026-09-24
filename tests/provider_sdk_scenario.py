"""SDK acceptance in source, wrapper interpreter and isolated installed wheel.

File/entry-point objects are explicitly loaded trusted fixtures. This does not
implement queuetie's future discovery/worker/approval system or call a model.
"""
from __future__ import annotations

import json
import os
from pathlib import Path
import shutil
import subprocess

FIXTURE = Path(__file__).resolve().parent/'fixtures/provider_sdk/fixture_plugin.py'

DRIVER = r'''
from importlib import metadata, util
import json
from pathlib import Path
import sys
from queuetie import provider_api, provider_contract
from queuetie.provider_api import InvalidModelSpecError, InvalidProviderConfigError, ModelSpecResult

path = Path(__file__).with_name('fixture_provider.py')
spec = util.spec_from_file_location('sdk_file_fixture', path)
module = util.module_from_spec(spec)
spec.loader.exec_module(module)
file_binding = provider_contract.validate_plugin_module(module, provider_id='sdk_fixture')
# Explicit standard-library EntryPoint.load, not registry discovery/selection.
point = metadata.EntryPoint(name='sdk_fixture', value='fixture_provider:plugin', group='queuetie.providers')
point_binding = provider_contract.validate_plugin(point.load(), provider_id=point.name)
raw = '\ufeff  literal café 🧠\r\n\t${HOME}<!-- task: -->\x1b\u202e'
configuration = {'dialect': 'literal'}
for binding in (file_binding, point_binding):
    result = binding.parse_model_spec(raw, config=configuration)
    assert isinstance(result, ModelSpecResult)
    assert result.description == {'raw':raw, 'dialect':'literal'}
    assert result.diagnostics[0].severity == 'info'
    assert binding.identity.api_version == 1
    assert binding.identity.plugin_version == '7.2.0+fixture'
    assert binding.identity.description_schema == 'sdk_fixture.model.v3'
    for text, config, kind in (('!bad', {}, InvalidModelSpecError),
                              ('ok', {'credentials':'not-passed-to-a-service'}, InvalidProviderConfigError),
                              ('unexpected', {}, RuntimeError)):
        try:
            binding.parse_model_spec(text, config=config)
        except kind as error:
            if kind is not RuntimeError:
                assert isinstance(error.diagnostics, tuple) and len(error.diagnostics) == 1
        else:
            raise AssertionError('fixture failure was not raised')
assert configuration == {'dialect':'literal'}
assert file_binding.identity == point_binding.identity
assert 'queuetie.provider_plugins' not in sys.modules
marker = Path(provider_api.__file__).with_name('py.typed')
assert marker.is_file()
print(json.dumps({'passed':True, 'api_version':1, 'file_and_entrypoint_objects':True,
                  'expected_and_unexpected_errors':True, 'exact_raw_text':True,
                  'api_origin':provider_api.__file__, 'contract_origin':provider_contract.__file__,
                  'interpreter':sys.executable, 'typing_marker':str(marker)}))
'''


def run_scenario(python, root, *, env=None):
    root = Path(root)
    root.mkdir(parents=True, exist_ok=False)
    shutil.copy2(FIXTURE, root/'fixture_provider.py')
    driver = root/'sdk_driver.py'
    driver.write_text(DRIVER, encoding='utf-8')
    environment = dict(os.environ if env is None else env)
    result = subprocess.run([str(python), '-B', str(driver)], cwd=root, env=environment,
                            text=True, encoding='utf-8', capture_output=True, timeout=30)
    assert result.returncode == 0, result.stdout + result.stderr
    assert not result.stderr, result.stderr
    report = json.loads(result.stdout)
    assert report['passed'] and report['file_and_entrypoint_objects'] and report['exact_raw_text'], report
    return report
