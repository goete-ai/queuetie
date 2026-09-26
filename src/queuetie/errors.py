"""Typed, user-correctable failures; codes never depend on English message text."""
from __future__ import annotations

ERROR_CODES = frozenset({'invalid_arguments', 'invalid_data', 'unknown_identity',
                         'unmet_prerequisites', 'conflict', 'recovery_pending',
                         'io_error', 'interrupted', 'model_validation_failed',
                         'provider_configuration_failed', 'provider_selection_failed',
                         'provider_trust_failed', 'provider_artifact_failed',
                         'provider_plugin_failed'})


class TaskError(ValueError):
    """Expected input, configuration, or workflow failure with a stable category."""

    def __init__(self, message: str, *, code: str = 'invalid_data', details: dict | None = None):
        if code not in ERROR_CODES:
            raise ValueError(f'unknown error code {code!r}')
        super().__init__(message)
        self.code = code
        self.details = dict(details or {})


def require(condition: bool, message: str, *, code: str = 'invalid_data', details: dict | None = None) -> None:
    if not condition:
        raise TaskError(message, code=code, details=details)
