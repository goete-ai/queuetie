"""Capture an atomic model edit before an editor or writer lock, without providers."""
from __future__ import annotations

from dataclasses import dataclass

from .errors import require
from .model_overrides import SPEC_MAX_UTF8_BYTES, validate_model_override
from .text_input import TextInput, acquire_text
from .model_publication import ModelPublicationRevision


def check_model_options(*, provider=None, spec=None, spec_file=None, clear=False,
                        description_file=None) -> None:
    """Reject ambiguous option sets before consuming input or invoking an editor."""
    require(type(clear) is bool, 'clear model must be a boolean', code='invalid_arguments')
    sources = int(spec is not None) + int(spec_file is not None)
    require(sources <= 1, 'choose --model-spec or --model-spec-file, not both', code='invalid_arguments')
    require(not clear or provider is None and sources == 0,
            '--clear-model cannot be combined with model provider/specification options', code='invalid_arguments')
    require((provider is not None) == (sources == 1),
            '--model-provider requires exactly one of --model-spec or --model-spec-file (and vice versa)',
            code='invalid_arguments')
    require(not (spec_file == '-' and description_file == '-'),
            'model specification and description cannot both read stdin', code='invalid_arguments')


@dataclass(frozen=True)
class ModelInput:
    """Immutable captured request; None/None is clear, absence of this object is keep.

    A fresh pair is returned on each access so callers cannot mutate the capture.
    This is an internal handoff to the existing publishers, not a second store.
    """
    provider: str | None
    spec: str | None
    source: TextInput | None = None
    revision: ModelPublicationRevision | None = None

    @property
    def value(self):
        if self.provider is None and self.spec is None:
            return None
        return {'provider': self.provider, 'spec': self.spec}

    def validate(self, config):
        if self.value is not None:
            validate_model_override(self.value)
        if self.source is not None:
            require(self.spec == self.source.text, 'model input does not match captured text')
            self.source.validate(config)

    def validate_target(self, tracker, *, operation, targets=()):
        if self.revision is not None:
            self.revision.validate(tracker, operation=operation, targets=targets)


def capture_model_input(root, *, provider=None, spec=None, spec_file=None,
                        clear=False, description_file=None, edit_targets=(), edit_fields=(), references=()) -> ModelInput | None:
    check_model_options(provider=provider, spec=spec, spec_file=spec_file, clear=clear,
                        description_file=description_file)
    if not clear and provider is None:
        return None
    # Reject invalid identifiers before reading even a slow or unavailable source.
    if provider is not None:
        validate_model_override({'provider': provider, 'spec': 'opaque'})
    revision = None
    if edit_targets:
        from .tracker import Tracker
        tracker = Tracker(root)  # the coherent reader lock ends before text input
        revision = ModelPublicationRevision.capture(tracker, operation='edit', targets=edit_targets,
                                                    fields={'model_override', *edit_fields}, references=references)
    if clear:
        return ModelInput(None, None, revision=revision)
    source = (acquire_text(root, spec_file, 'model specification', max_utf8_bytes=SPEC_MAX_UTF8_BYTES)
              if spec_file is not None else None)
    value = source.text if source is not None else spec
    validate_model_override({'provider': provider, 'spec': value})
    return ModelInput(provider, value, source, revision)
