"""Inserting a release into a release chain (47.07; docs/CONTAINER-RENAMES.md section 6).

Release B *waits for* release A when one of B's chain holders names
`release:A:acceptance` or A's gate ID in `requires` or `after`:

- B's start barrier (`release:B:start`, 37.01), or the start barrier of a
  milestone B commits to;
- one of B's implementation members, or B's own gate.

Insertion computes complete replacement lists for those holders, exactly as a
`prerequisites --request-file` body, and never converts a link's form: a
barrier entry stays a barrier entry, a member entry stays on its member, a gate
ID stays a gate ID and a typed reference stays typed. A release without links
that needs one gains the 37.01 form, `release:X:start --requires
release:L:acceptance`. Branching chains are refused rather than guessed.
"""
from __future__ import annotations

from .errors import require


def resolve_release(tracker, value):
    """A release name, or the one release whose gate this ID or alias names."""
    if value in tracker.releases:
        return value
    try:
        ident = tracker.resolve_id(value)
    except Exception:
        ident = value
    owners = [name for name, release in tracker.releases.items() if release.gate == ident]
    require(len(owners) == 1, f'unknown release {value}', code='unknown_identity', details={'kind': 'release', 'name': value})
    return owners[0]


def _targets(tracker):
    names = {}
    for name, release in tracker.releases.items():
        names[f'release:{name}:acceptance'] = name
        names[release.gate] = name
    return names


def _holders(tracker, name):
    """(dependent spelling, current lists) for every chain holder of one release."""
    from .barriers import members
    release = tracker.releases[name]
    rows = [(f'release:{name}:start', release.start_barrier)]
    for row in release.commitments:
        if 'milestone' in row and row['milestone'] in tracker.milestones:
            rows.append((f'milestone:{row["milestone"]}:start', tracker.milestones[row['milestone']].start_barrier))
    for ident in sorted({*members(tracker, 'release', name), release.gate}):
        if ident in tracker.tasks:
            rows.append((ident, tracker.tasks[ident].metadata))
    return [(dependent, {relation: list(values.get(relation) or []) for relation in ('requires', 'after')})
            for dependent, values in rows]


def links(tracker):
    """Every chain entry: {release, dependent, relation, index, value, target}."""
    targets = _targets(tracker)
    entries = []
    for name in tracker.releases:
        for dependent, lists in _holders(tracker, name):
            for relation, values in lists.items():
                for index, value in enumerate(values):
                    target = targets.get(value)
                    if target is not None and target != name:
                        entries.append(dict(release=name, dependent=dependent, relation=relation, index=index,
                                            value=value, target=target))
    return entries


def _neighbours(entries, name, *, skip=None):
    """(predecessors, successors) of a release over live entries, ignoring `skip`'s own entries."""
    live = [e for e in entries if e.get('target') is not None and e['release'] != skip and e['target'] != skip]
    return (sorted({e['target'] for e in live if e['release'] == name}),
            sorted({e['release'] for e in live if e['target'] == name}))


def _ambiguous(name, found, entries):
    require(len(found) <= 1, f'release {name} is linked to several releases in its chain ({", ".join(found)}); '
            'rewire it with `prerequisites --request-file`, then reorder without --chain', code='conflict',
            details={'reason': 'ambiguous_chain', 'release': name, 'releases': found,
                     'links': [{k: e[k] for k in ('release', 'dependent', 'relation', 'value', 'target')}
                               for e in entries if e['release'] == name or e['target'] == name]})


def plan(tracker, name, *, before=None, after=None):
    """The rewiring that places release `name` before or after another in its chain.

    Returns {chain, edits, changes}: `edits` is a `prerequisites --request-file`
    body (complete replacement lists), `changes` lists every removed and added
    value per dependent.
    """
    require((before is None) != (after is None), 'a chain insertion needs --before or --after', code='invalid_arguments',
            details={'reason': 'invalid_request'})
    anchor = before if before is not None else after
    original = links(tracker)
    entries = [dict(e) for e in original]
    predecessors, successors = _neighbours(entries, name)
    _ambiguous(name, predecessors, original)
    _ambiguous(name, successors, original)
    old_left = predecessors[0] if predecessors else None
    old_right = successors[0] if successors else None
    # 1. Close the gap the release leaves: its successor waits for its predecessor.
    for entry in entries:
        if entry['release'] == old_right and entry['target'] == name:
            entry['target'] = old_left
    # 2. Find the new neighbours in the chain without the release.
    left_preds, left_succs = _neighbours(entries, anchor, skip=name)
    if after is not None:
        left = anchor
        _ambiguous(anchor, left_succs, original)
        right = left_succs[0] if left_succs else None
    else:
        right = anchor
        _ambiguous(anchor, left_preds, original)
        left = left_preds[0] if left_preds else None
    additions = []
    # 3. The release waits for its new left neighbour (or for nothing at the head).
    own = [e for e in entries if e['release'] == name]
    for entry in own:
        entry['target'] = left
    if not own and left is not None:
        additions.append(dict(dependent=f'release:{name}:start', relation='requires',
                              value=f'release:{left}:acceptance'))
    # 4. The new right neighbour waits for the release instead of the left one.
    if right is not None:
        moved = [e for e in entries if e['release'] == right and e['target'] == left and left is not None]
        for entry in moved:
            entry['target'] = name
        if not moved:
            additions.append(dict(dependent=f'release:{right}:start', relation='requires',
                                  value=f'release:{name}:acceptance'))
    return _edits(tracker, original, entries, additions,
                  chain=dict(release=name, left=left, right=right,
                             previous=dict(left=old_left, right=old_right)))


def _spelling(tracker, value, target):
    if value.startswith('release:'):
        return f'release:{target}:acceptance'
    return tracker.releases[target].gate


def _edits(tracker, original, entries, additions, *, chain):
    lists = {}
    for name in tracker.releases:
        for dependent, values in _holders(tracker, name):
            lists.setdefault(dependent, values)
    proposed = {dependent: {relation: list(values) for relation, values in rows.items()}
                for dependent, rows in lists.items()}
    for old, new in zip(original, entries):
        if old['target'] == new['target']:
            continue
        values = proposed[old['dependent']][old['relation']]
        values[old['index']] = None if new['target'] is None else _spelling(tracker, old['value'], new['target'])
    for row in additions:
        values = proposed[row['dependent']][row['relation']]
        if row['value'] not in values:
            values.append(row['value'])
    edits, changes = [], []
    for dependent, rows in proposed.items():
        edit = {}
        for relation, values in rows.items():
            final = list(dict.fromkeys(v for v in values if v is not None))
            if final != lists[dependent][relation]:
                edit[relation] = final
                changes.append(dict(dependent=dependent, relation=relation,
                                    removed=[v for v in lists[dependent][relation] if v not in final],
                                    added=[v for v in final if v not in lists[dependent][relation]]))
        if edit:
            edits.append(dict(dependent=dependent, **edit))
    return dict(chain=chain, edits=edits, changes=changes)
