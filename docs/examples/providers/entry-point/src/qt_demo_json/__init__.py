"""Teaching example: strict JSON model/profile/options, not a live provider."""
import json
import math
from queuetie.provider_api import InvalidModelSpecError, InvalidProviderConfigError, ModelSpecResult
from .profiles import PROFILES


def _object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError('duplicate key')
        result[key] = value
    return result


def _constant(value):
    raise ValueError('non-finite constant')


class JsonProvider:
    api_version = 1
    provider_id = 'demo_json'
    plugin_version = '1.0.0'
    description_schema = 'demo_json.model.v1'

    def parse_model_spec(self, raw_spec, *, config):
        default = config.get('default_profile', 'fast')
        if (set(config) - {'default_profile'} or type(default) is not str or default not in PROFILES):
            raise InvalidProviderConfigError('default_profile must be fast or deep')
        try:
            data = json.loads(raw_spec, object_pairs_hook=_object, parse_constant=_constant)
            if (type(data) is not dict or 'model' not in data or
                    set(data) - {'model', 'profile', 'options'}):
                raise ValueError('fields')
            model = data['model']
            if type(model) is not str or not model.strip() or '\x00' in model:
                raise ValueError('model')
            model.encode('utf-8', 'strict')
            profile = data.get('profile', default)
            if type(profile) is not str or profile not in PROFILES:
                raise ValueError('profile')
            options = data.get('options', {})
            if type(options) is not dict or set(options) - {'max_output_tokens', 'temperature'}:
                raise ValueError('options')
            tokens = options.get('max_output_tokens', PROFILES[profile]['max_output_tokens'])
            temperature = options.get('temperature', 1.0)
            if type(tokens) is not int or not 1 <= tokens <= 4096:
                raise ValueError('tokens')
            if type(temperature) not in (int, float) or not math.isfinite(temperature) or not 0 <= temperature <= 2:
                raise ValueError('temperature')
        except (ValueError, UnicodeError, RecursionError, OverflowError) as error:
            raise InvalidModelSpecError('invalid JSON model specification') from error
        return ModelSpecResult({'model': model, 'profile': profile,
            'parameters': {'effort': PROFILES[profile]['effort'], 'max_output_tokens': tokens,
                           'temperature': temperature}})


plugin = JsonProvider()
