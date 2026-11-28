"""Container descriptions shown with their member tasks (49.01).

A sequence, milestone or release description written once is returned with
every member's addressed task report as ``inherited_context``. Membership is
the one start barriers use (37.01): a sequence's non-gate items, a milestone's
items, and a release's task commitments plus its committed milestones' items,
with joint units taken whole and only planned work included. Containers with
an empty description are omitted.

This is presentation only. Nothing is stored on member tasks, so editing a
container description changes what members show without writing to them.
Completion evidence is unchanged, and acceptance contracts already include
container descriptions.
"""
from __future__ import annotations

from .barriers import KINDS, members


def _index(tracker):
    """Member task -> [(kind, name)] in kind then declaration order, cached per snapshot."""
    key = (tracker.tasks, tracker.sequences, tracker.milestones, tracker.releases)
    cached = getattr(tracker, '_container_context', None)
    if cached is not None and all(old is new for old, new in zip(cached[0], key)):
        return cached[1]
    index = {}
    for kind in KINDS:
        for name, container in getattr(tracker, kind + 's').items():
            if not (container.description or '').strip():
                continue
            for ident in members(tracker, kind, name):
                index.setdefault(ident, []).append((kind, name))
    tracker._container_context = (key, index)
    return index


def inherited_context(tracker, ident):
    """Detached rows for one live task: each containing container with a description."""
    rows = []
    for kind, name in _index(tracker).get(ident, ()):
        container = getattr(tracker, kind + 's')[name]
        rows.append(dict(kind=kind, name=name, title=container.title, description=container.description))
    return rows


def release_versions(tracker, ident):
    """Declared versions (47.08) of the releases whose implementation or gate includes the task."""
    return [dict(release=name, title=release.title, version=release.version)
            for name, release in tracker.releases.items()
            if release.version is not None and (ident == release.gate or ident in members(tracker, 'release', name))]


def annotate(tracker, ident, result):
    """Add ``inherited_context`` and ``release_versions`` to an addressed report only when present."""
    if ident in tracker.tasks:
        rows = inherited_context(tracker, ident)
        if rows:
            result['inherited_context'] = rows
        versions = release_versions(tracker, ident)
        if versions:
            result['release_versions'] = versions
    return result
