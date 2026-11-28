"""Native declaration reordering (47.06; docs/CONTAINER-RENAMES.md section 5).

Sequence, milestone and release declarations can be reordered within their
kind. Sequence order drives strict `next`; release order ranks the forecast under
`[planning] order = "release"`; milestone order is presentation only. A reorder
permutes the kind's declaration blocks among the positions (slots) that kind
already occupies in TASKS.md: each block, from its heading up to its trailing
blank lines, keeps its bytes, each slot keeps its own trailing separator, and
blocks of other kinds, group headings and task definitions never move. Nothing
else is written: no graph edge, acceptance scope or scope-history membership
depends on declaration order.
"""
from __future__ import annotations

from contextlib import nullcontext
from pathlib import Path
import re

from .errors import TaskError, require
from .sequences import SEQUENCE_ID

KINDS = ('sequence', 'milestone', 'release')
POSITIONS = ('before', 'after', 'first', 'last', 'order')
HEAD = 10  # strict-order and forecast rows shown around the first change


def _invalid(message, **details):
    raise TaskError(message, code='invalid_arguments', details={'reason': 'invalid_request', **details})


def _containers(tracker, kind):
    return {'sequence': tracker.sequences, 'milestone': tracker.milestones, 'release': tracker.releases}[kind]


def resolve(tracker, request):
    """(kind, the kind's complete new declaration order) for a reorder request.

    `request` has `container` and exactly one position: `name` with `before` or
    `after` (another container of the kind) or `first`/`last` (true), or
    `order`, the complete list of the kind's names.
    """
    if not isinstance(request, dict):
        _invalid('a reorder request is an object')
    kind = request.get('container')
    if kind not in KINDS:
        _invalid(f'reorder container must be one of: {", ".join(KINDS)}', container=kind)
    unknown = set(request) - {'kind', 'container', 'name', 'chain', *POSITIONS}
    if unknown:
        _invalid('unknown reorder fields: ' + ', '.join(sorted(unknown)))
    given = [key for key in POSITIONS if request.get(key) not in (None, False)]
    if len(given) != 1:
        _invalid('choose exactly one position: before, after, first, last or order')
    position = given[0]
    current = list(_containers(tracker, kind))
    if position == 'order':
        order = request['order']
        require('name' not in request or request['name'] is None, 'order lists every name; omit name',
                code='invalid_arguments', details={'reason': 'invalid_request'})
        if not isinstance(order, (list, tuple)) or not all(isinstance(n, str) for n in order):
            _invalid('order must be a list of names')
        require(len(order) == len(set(order)) and set(order) == set(current),
                f'order must list every {kind} exactly once: {", ".join(current) or "(none)"}', code='invalid_arguments',
                details={'reason': 'invalid_order', 'current': current})
        return kind, list(order)
    name = request.get('name')
    if not isinstance(name, str) or not re.fullmatch(SEQUENCE_ID, name):
        _invalid(f'name the {kind} to move')
    require(name in current, f'unknown {kind} {name}', code='unknown_identity', details={'kind': kind, 'name': name})
    rest = [n for n in current if n != name]
    if position in ('first', 'last'):
        if request[position] is not True:
            _invalid(f'{position} must be true')
        return kind, [name, *rest] if position == 'first' else [*rest, name]
    other = request[position]
    if not isinstance(other, str):
        _invalid(f'{position} names another {kind}')
    if kind == 'release' and other not in current:
        from .release_chains import resolve_release
        other = resolve_release(tracker, other)  # a release's gate ID names it (47.07)
    require(other in current, f'unknown {kind} {other}', code='unknown_identity', details={'kind': kind, 'name': other})
    require(other != name, f'{kind} {name} cannot move relative to itself', code='invalid_arguments',
            details={'reason': 'invalid_request'})
    index = rest.index(other) + (position == 'after')
    return kind, [*rest[:index], name, *rest[index:]]


def canonical(request):
    """A reorder operation's intent as written, independent of any generation (47.06).

    Exact retries and recovery compare this, so it never resolves names: during
    recovery the published catalogue may not yet hold a preceding rename.
    """
    return dict(kind='reorder', container=request.get('container'),
                **{key: list(request[key]) if key == 'order' else request[key]
                   for key in ('name', *POSITIONS, 'chain') if request.get(key) not in (None, False)})


def chained(tracker, request):
    """(staged generation, chain plan) for a release insertion (`chain`), or (tracker, None) (47.07)."""
    if not request.get('chain'):
        return tracker, None
    require(request.get('chain') is True, 'chain must be true', code='invalid_arguments',
            details={'reason': 'invalid_request'})
    require(request.get('container') == 'release' and (request.get('before') is None) != (request.get('after') is None),
            '--chain inserts a release --before or --after another release', code='invalid_arguments',
            details={'reason': 'invalid_request'})
    from .release_chains import plan, resolve_release
    anchor = request.get('before') if request.get('before') is not None else request.get('after')
    anchor = resolve_release(tracker, anchor)
    require(request.get('name') in tracker.releases, f'unknown release {request.get("name")}', code='unknown_identity',
            details={'kind': 'release', 'name': request.get('name')})
    require(anchor != request['name'], 'a release cannot be inserted next to itself', code='invalid_arguments',
            details={'reason': 'invalid_request'})
    rewiring = plan(tracker, request['name'], **({'before': anchor} if request.get('before') is not None else {'after': anchor}))
    if not rewiring['edits']:
        return tracker, rewiring
    from .prerequisite_ops import prepare
    staged, _ = prepare(tracker, dict(edits=rewiring['edits']))
    return staged, rewiring


def _blocks(tracker, kind):
    """[(name, start, end, core)] in text order; the core omits the slot's trailing line breaks."""
    text = tracker.catalogue_text
    rows = sorted(((name, c.start, c.end) for name, c in _containers(tracker, kind).items()), key=lambda r: r[1])
    return [(name, start, end, text[start:end].rstrip('\r\n')) for name, start, end in rows]


def stage(tracker, kind, order):
    """The generation with the kind's blocks in `order`, without I/O; verified, never guessed."""
    from .tracker import Tracker
    blocks = _blocks(tracker, kind)
    if [row[0] for row in blocks] == list(order):
        return tracker
    text = tracker.catalogue_text
    cores = {name: core for name, _, _, core in blocks}
    pieces, cursor = [], 0
    for slot, (owner, start, end, core) in enumerate(blocks):
        pieces.append(text[cursor:start])
        pieces.append(cores[order[slot]] + text[start + len(core):end])  # the slot keeps its separator
        cursor = end
    pieces.append(text[cursor:])
    updated = Tracker(tracker.root, config=tracker.config, catalogue_text=''.join(pieces), state=tracker.state,
                      policy=(tracker.optional_policy, tracker.policy_bytes), _head=tracker.head,
                      _today=tracker.today, _now=tracker.now, include_optional=tracker.include_optional)
    _verify(tracker, updated, kind, order)
    return updated


def _outside(tracker, kind):
    """The catalogue with the kind's slots blanked: everything a reorder must not touch."""
    text, cursor, parts = tracker.catalogue_text, 0, []
    for _, start, end, _ in _blocks(tracker, kind):
        parts.append(text[cursor:start])
        cursor = end
    parts.append(text[cursor:])
    return parts


def _value(container):
    return {key: getattr(container, key) for key in ('title', 'description', 'items', 'gate', 'commitments',
                                                     'start_barrier', 'version') if hasattr(container, key)}


def _verify(before, after, kind, order):
    require(list(_containers(after, kind)) == list(order), f'reorder did not produce the requested {kind} order',
            code='conflict')
    old = {name: core for name, _, _, core in _blocks(before, kind)}
    new = {name: core for name, _, _, core in _blocks(after, kind)}
    require(old == new, f'a {kind} declaration changed while moving', code='conflict')
    require(all(_value(c) == _value(_containers(after, kind)[n]) for n, c in _containers(before, kind).items()),
            f'a {kind} declaration changed while moving', code='conflict')
    require(_outside(before, kind) == _outside(after, kind), 'a reorder must not change text outside the moved blocks',
            code='conflict')
    for other in KINDS:
        if other != kind:
            require(list(_containers(before, other)) == list(_containers(after, other)),
                    f'{other} declaration order changed', code='conflict')


def effects(before, after, kind):
    """What the new order changes: strict `next`, the release forecast, or nothing (presentation)."""
    result = dict(order=dict(kind=kind, before=list(_containers(before, kind)), after=list(_containers(after, kind))))
    if kind == 'sequence':
        from .selection import ordered_ids
        old, new = ordered_ids(before), ordered_ids(after)
        first = next((i for i, (a, b) in enumerate(zip(old, new)) if a != b), None)
        result['strict_order'] = dict(first_changed=first,
                                      before=[] if first is None else old[first:first + HEAD],
                                      after=[] if first is None else new[first:first + HEAD])
        result['next'] = dict(before=_next(before), after=_next(after))
    elif kind == 'release':
        order = (before.config.planning or {}).get('order', 'priority')
        result['forecast'] = dict(order=order,
                                  ranks=dict(before={n: i for i, n in enumerate(before.releases)},
                                             after={n: i for i, n in enumerate(after.releases)}))
        if order == 'release':
            result['forecast'].update(head=dict(before=_head(before), after=_head(after)))
        else:
            result['forecast']['note'] = ('release declaration order ranks the forecast only under '
                                          '[planning] order = "release"; this project uses "priority", so ranking is unaffected')
    else:
        result['presentation_only'] = True
    return result


def _next(tracker):
    try:
        return tracker.next_task().get('task')
    except TaskError:
        return None


def _head(tracker):
    from .planning import forecast
    try:
        rows = forecast(tracker, HEAD)['forecast']
    except TaskError:
        return []
    return [row.get('unit') or row.get('task') for row in rows]


def reorder_containers(root, container, name=None, *, before=None, after=None, first=False, last=False,
                       order=None, chain=False, dry_run=False, expected_revision=None):
    """Move one declaration, or set a kind's complete order, as one previewed publication (47.06).

    With `chain` (47.07), a release moved --before/--after another also has its
    chain links and its neighbours' rewired in the same final graph.
    """
    from .milestone_ops import _revision, validate_completed_scopes
    from .operations import _load, _publish
    from .storage import state_lock
    require(type(dry_run) is bool, 'dry_run must be a boolean', code='invalid_arguments')
    require(type(chain) is bool, 'chain must be a boolean', code='invalid_arguments')
    raw = dict(container=container, name=name, before=before, after=after, first=first, last=last, order=order,
               chain=chain)
    with (nullcontext() if dry_run else state_lock(Path(root).resolve())):
        tracker, files = _load(root, read_only=dry_run)
        kind, wanted = resolve(tracker, raw)
        staged, rewiring = chained(tracker, raw)
        request = dict(operation='reorder', container=kind, order=wanted,
                       **({} if rewiring is None else {'chain': rewiring['edits']}))
        revision = _revision(tracker, request)
        require(expected_revision is None or expected_revision == revision, 'reorder proposal changed; preview again',
                code='conflict', details={'reason': 'stale_revision'})
        updated = stage(staged, kind, wanted)
        changed = updated.catalogue_text != tracker.catalogue_text
        if changed:
            validate_completed_scopes(tracker, updated)
        outputs = [(tracker.config.tasks, updated.catalogue_text), (tracker.config.todo, updated.markdown())]
        from .preview import describe
        report = describe(tracker, updated, outputs, operation='reorder')
        report.update(effects(tracker, updated, kind), revision=revision, changed=changed, dry_run=dry_run,
                      completion_evidence=False)
        if rewiring is not None:
            report.update(chain=rewiring['chain'], edge_changes=rewiring['changes'],
                          prerequisite_edits=dict(edits=rewiring['edits']))
        if changed and not dry_run:
            _publish(updated, files, outputs, operation='reorder')
        return updated, report


def human_lines(result):
    order = result['order']
    verb = ('Would set' if result['dry_run'] else 'Set') if result['changed'] else 'Unchanged:'
    lines = [f'{verb} {order["kind"]} order: ' + ', '.join(order['after']) + '.']
    if result['changed']:
        lines.append('  Previously: ' + ', '.join(order['before']) + '.')
    if 'next' in result:
        lines.append(f'  Strict next: {result["next"]["before"] or "none"} -> {result["next"]["after"] or "none"}.')
    if 'forecast' in result:
        forecast = result['forecast']
        if 'head' in forecast:
            lines.append('  Forecast head: ' + (', '.join(map(str, forecast['head']['before'])) or 'none') + ' -> ' +
                         (', '.join(map(str, forecast['head']['after'])) or 'none') + '.')
        else:
            lines.append('  ' + forecast['note'] + '.')
    if 'chain' in result:
        chain = result['chain']
        lines.append(f'  Chain: {chain["left"] or "(head)"} -> {chain["release"]} -> {chain["right"] or "(end)"}.')
        for row in result['edge_changes']:
            lines.append(f'  {row["dependent"]} {row["relation"]}: -{", ".join(row["removed"]) or "none"} '
                         f'+{", ".join(row["added"]) or "none"}')
    if result.get('presentation_only'):
        lines.append('  Milestone order is presentation only; selection and the forecast are unchanged.')
    if result['dry_run'] and result['changed'] and result.get('generation_revision'):
        lines.append(f'Apply with --expected-revision {result["generation_revision"]}')
    return lines
