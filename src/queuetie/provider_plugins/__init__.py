"""Installation-owned first-party provider candidates.

Discovery enumerates this directory without importing this package or its files.
A candidate is an ordinary, non-symlink ``<provider_id>.py`` file; ``plugin`` is
checked only during explicit worker loading. Initializers and underscore-prefixed
helpers are not candidates. Keep this initializer free of registration/imports.

Codex, Claude, Grok, Kimi and DeepSeek implement the public plugin API in their
own modules. Their revisioned offline interpretations do not establish live
model availability or account access.
"""
