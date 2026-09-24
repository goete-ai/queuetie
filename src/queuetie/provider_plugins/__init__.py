"""Installation-owned first-party provider candidates.

Discovery enumerates this directory without importing this package or its files.
A candidate is an ordinary, non-symlink ``<provider_id>.py`` file; ``plugin`` is
checked only during explicit worker loading. Initializers and underscore-prefixed
helpers are not candidates. Keep this initializer free of registration/imports.

Codex, Claude, Grok, Kimi and DeepSeek implementations are separate tasks. This
package intentionally ships no placeholder provider that falsely claims support.
"""
