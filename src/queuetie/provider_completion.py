"""Advisory provider identifiers from native configuration and metadata only.

This module is imported lazily for provider-valued completion, never help, flags,
version or ordinary task operations. No artifact capture, trust-store reads,
module import/entry-point loading, conformance or worker dispatch belongs here.
Names (including disabled/conflicting/untrusted candidates) are not permission
or availability claims. Explicit identifiers remain valid without suggestions.
"""
from __future__ import annotations

from pathlib import Path

from .config import CONFIG_NAME, Config, discover_root
from .errors import TaskError
from .model_overrides import PROVIDER
from .provider_configuration import capture_provider_configuration


def _configuration(command: str, values: dict):
    root = values.get('root')
    if values.get('no_project') and root is not None:
        raise TaskError('--no-project cannot be combined with --root')
    project = None
    if not values.get('no_project'):
        # Standalone describe has NO implicit project, including during TAB.
        if root is not None or command != 'model':
            path = (Path(root) if root is not None else discover_root()).resolve()
            if not path.is_dir():
                raise TaskError('project directory unavailable')
            if root is not None or (path / CONFIG_NAME).exists() or (path / 'TASKS.md').exists():
                project = Config.load(path)
    user = values.get('user_config')
    later = values.get('user_config_after')
    if user is not None and later is not None:
        raise TaskError('--user-config may only be supplied once')
    user = later if later is not None else user
    discovery = {}
    directories = [*values.get('provider_directory', ()), *values.get('provider_directory_after', ())]
    if directories:
        discovery['directories'] = directories
    if values.get('no_entry_points'):
        discovery['include_entry_points'] = False
    if values.get('no_user_directory'):
        discovery['include_user'] = False
    return capture_provider_configuration(project=project, user_config_path=user,
        load_user=not values.get('no_user_config', False), invocation={'discovery': discovery})


def provider_candidates(command: str, values: dict, positional: list[str], *, identities=False) -> list[str]:
    """Sorted unique metadata names, or exact candidate IDs for a named provider.

    Failed/racing configuration yields no suggestions (the helper's quiet error
    boundary handles it). No fallback guesses, persistent cache or write occurs.
    """
    provider = values.get('provider') or (positional[0] if positional else None)
    if identities and (not isinstance(provider, str) or PROVIDER.fullmatch(provider) is None):
        return []
    cfg = _configuration(command, values)
    discovery = cfg.discover()
    cfg.assert_current()
    if identities:
        return sorted({c.candidate_id for c in discovery.candidates if c.provider_id == provider})
    # Discovery validates these names; filtering again keeps the shell transport
    # restricted to the provider grammar, never paths, diagnostics or source text.
    return sorted({c.provider_id for c in discovery.candidates
                   if isinstance(c.provider_id, str) and PROVIDER.fullmatch(c.provider_id) is not None})
