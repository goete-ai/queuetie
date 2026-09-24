"""Trusted SDK-only fixture; not a production provider or discovery example."""
from queuetie.provider_api import (
    Diagnostic, InvalidModelSpecError, InvalidProviderConfigError,
    ModelSpecResult, ProviderConfig, PROVIDER_API_VERSION,
)


class FixturePlugin:
    api_version = PROVIDER_API_VERSION
    provider_id = 'sdk_fixture'
    plugin_version = '7.2.0+fixture'
    description_schema = 'sdk_fixture.model.v3'

    def parse_model_spec(self, raw_spec: str, *, config: ProviderConfig) -> ModelSpecResult:
        if set(config) - {'dialect'} or config.get('dialect', 'literal') != 'literal':
            raise InvalidProviderConfigError('Unsupported fixture configuration.', diagnostics=(
                Diagnostic('unsupported_config', 'Only the literal dialect is supported.'),))
        if raw_spec.startswith('!'):
            raise InvalidModelSpecError('Rejected fixture syntax.', diagnostics=(
                Diagnostic('unexpected_prefix', 'A specification cannot begin with !.', start=0, end=1),))
        if raw_spec == 'unexpected':
            raise RuntimeError('Deliberate unexpected fixture failure.')
        return ModelSpecResult({'raw': raw_spec, 'dialect': config.get('dialect', 'literal')}, (
            Diagnostic('fixture_only', 'This is a fixture, not a live model.', severity='info'),))


plugin = FixturePlugin()
