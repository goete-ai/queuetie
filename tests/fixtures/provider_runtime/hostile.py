"""14.08 disposable test template. Never discover/install this as a provider.

The test renderer substitutes two literal string tokens; no candidate is loaded
in the host. Blocking actions are bounded by the selected worker's real policy.
"""
import os
import time
from queuetie.provider_api import ModelSpecResult, InvalidModelSpecError, InvalidProviderConfigError

ACTION = '__ACTION__'
PROVIDER = '__PROVIDER__'
if ACTION == 'import_error':
    raise RuntimeError('private import fault text')
if ACTION == 'missing_dependency':
    import queuetie_1408_deliberately_missing_dependency
if ACTION == 'import_hang':
    time.sleep(60)
if ACTION == 'noise':
    os.write(1, b'IMPORT\x00\xff\n')

class Plugin:
    api_version = 99 if ACTION == 'bad_api' else 1
    provider_id = 'wrong_identity' if ACTION == 'bad_identity' else PROVIDER
    plugin_version = '1.0.0'
    description_schema = 'qt1408.fault.v1'

    def parse_model_spec(self, raw_spec, *, config):
        if ACTION in ('untrusted', 'disabled'):
            raise RuntimeError('forbidden parser was reached')
        if ACTION == 'exception':
            raise RuntimeError('private exception must not become CLI output')
        if ACTION == 'reject_spec':
            raise InvalidModelSpecError('fixture specification rejection')
        if ACTION == 'reject_config':
            raise InvalidProviderConfigError('fixture configuration rejection')
        if ACTION == 'wrong_result':
            return {'not': 'an SDK result'}
        if ACTION == 'nonfinite':
            return ModelSpecResult({'value': float('nan')})
        if ACTION == 'cycle':
            value = {}; value['self'] = value
            return ModelSpecResult(value)
        if ACTION == 'deep':
            value = {}; cursor = value
            for _ in range(35):
                cursor['next'] = {}; cursor = cursor['next']
            return ModelSpecResult(value)
        if ACTION == 'oversize':
            return ModelSpecResult({'text': 'x' * (1024 * 1024)})
        if ACTION == 'parse_hang':
            time.sleep(60)
        if ACTION == 'cancel_parse':
            with open(config['barrier'], 'w') as stream:
                stream.write('ready')
            time.sleep(60)
        if ACTION == 'exit_parse':
            os._exit(19)
        if ACTION in ('flood_stdout', 'flood_stderr'):
            fd = 1 if ACTION == 'flood_stdout' else 2
            while True:
                os.write(fd, b'x' * 65536)
        if ACTION == 'noise':
            os.write(2, b'PARSE\x1b[31m\x00\xff\n')
        return ModelSpecResult({'raw': raw_spec})

if ACTION == 'bad_signature':
    Plugin.parse_model_spec = lambda self: None
if ACTION != 'missing_export':
    plugin = Plugin()
