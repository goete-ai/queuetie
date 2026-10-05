"""Installation-owned first-party provider candidates.

Discovery enumerates this directory without importing this package or its files.
A candidate is an ordinary, non-symlink ``<provider_id>.py`` file; ``plugin`` is
checked only during explicit worker loading. Initializers and underscore-prefixed
helpers are not candidates. Keep this initializer free of registration/imports.

Codex, Claude and Grok are implemented by tasks 17.02, 18.02 and 19.02.
Kimi and DeepSeek remain separate tasks; no placeholder provider falsely claims
their support.
"""
