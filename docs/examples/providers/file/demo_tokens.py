"""Teaching example, not a production provider: model[@low|medium|high]."""
import re
from queuetie.provider_api import (Diagnostic, InvalidModelSpecError,
                                  InvalidProviderConfigError, ModelSpecResult)


class TokenProvider:
    api_version = 1
    provider_id = 'demo_tokens'
    plugin_version = '1.0.0'
    description_schema = 'demo_tokens.model.v1'

    def parse_model_spec(self, raw_spec, *, config):
        if (set(config) - {'default_effort'} or
                config.get('default_effort', 'medium') not in ('low', 'medium', 'high')):
            raise InvalidProviderConfigError('default_effort must be low, medium or high')
        match = re.fullmatch(r'([a-z][a-z0-9_-]{0,31})(?:@(low|medium|high))?', raw_spec)
        if match is None:
            raise InvalidModelSpecError('invalid token specification', diagnostics=(
                Diagnostic('token_syntax', 'Expected model or model@effort.', start=0, end=len(raw_spec)),))
        model, effort = match.groups()
        diagnostics = ((Diagnostic('legacy_model', 'The legacy model is only an example.', 'warning'),)
                       if model == 'legacy' else ())
        return ModelSpecResult({'model': model, 'effort': effort or config.get('default_effort', 'medium')},
                               diagnostics=diagnostics)


plugin = TokenProvider()
