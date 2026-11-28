"""Release, milestone, member and gate roadmap (40.02, contract docs/ROADMAP-VIEWS.md).

The roadmap assembles the existing milestone, release, ownership and inventory
reports; it computes no second graph, so its counts, acceptance and coverage
match those reports. Display order is presentation only. Real ordering appears
only as each pending member's nearest unfinished prerequisites, with their edge
provenance. Reads write nothing and load no provider.
"""
from __future__ import annotations

from .errors import require

ROADMAP_MEMBER_LIMIT = 50
ORDERING_NOTICE = ('Display order is presentation only and implies no dependency. Ordering shown on a member '
                   'comes from the graph, with its provenance.')
COUNTING_NOTICE = ('Only completed work can belong to several milestones, so milestone rows may overlap; do not '
                   'add them. Release implementation totals count each task once.')
SORTS = ('catalogue', 'id', 'title')


def _names(value, known, label):
    require(value is None or isinstance(value, (list, tuple)) and all(isinstance(v, str) for v in value),
            f'{label} must be a list of names', code='invalid_arguments')
    unknown = sorted(set(value or ()) - set(known))
    require(not unknown, f'unknown {label}: ' + ', '.join(unknown), code='unknown_identity')
    return list(value) if value else None


def _constraints(tracker, ident):
    """Nearest unfinished prerequisites of a pending member, with edge provenance."""
    from .delivery_reports import frontier_paths
    if ident not in tracker.tasks or ident in tracker.done:
        return []
    rows = []
    for target, path in frontier_paths(tracker, ident).items():
        rows.append(dict(task=target, title=tracker.tasks[target].title, kinds=list(path[-1]['kinds']),
                         via=[edge['prerequisite'] for edge in path[:-1]]))
    return rows


def _member(tracker, row, milestone, ownership_on):
    membership = row.get('delivery_membership') or {}
    return dict(task=row['task'], title=row['title'], state=row['state'], status=row['status'],
                also_in=[m for m in membership.get('milestones', []) if m != milestone],
                primary_owner=membership.get('primary_owner') if ownership_on else None,
                constraints=_constraints(tracker, row['task']))


def _last_accepted(journal, gate, current):
    records = [r for r in journal.by_task.get(gate, ()) if r.acceptance is not None]
    if not records:
        return None
    accepted = list(records[-1].acceptance['scope']['members'])
    return dict(cycle=records[-1].cycle, members=accepted, added=sorted(set(current) - set(accepted)),
                removed=sorted(set(accepted) - set(current)))


def _gate(tracker, gate_id):
    gate = tracker.tasks[gate_id]
    return dict(task=gate_id, title=gate.title, complete=gate.done, prerequisite_ready=not tracker.blockers(gate.key))


def _milestone(tracker, name, journal, rows, member_limit, ownership_on, context):
    """One milestone from the same helpers as its milestone report, on shared inventory rows."""
    from .acceptance import state as acceptance_state
    from .delivery_reports import _blockers, _counts
    entity = tracker.milestones[name]
    members = sorted(entity.items)
    ids = set(members)
    matches = [r for r in rows if r['task'] in ids]
    page = matches if member_limit is None else matches[:member_limit]
    accepted = acceptance_state(tracker, journal, entity.gate, **context)
    last = _last_accepted(journal, entity.gate, members)
    own_kind = 'milestone ' + name
    gate = _gate(tracker, entity.gate)
    gate['prerequisites'] = [dict(task=i, kinds=list(k), complete=i in tracker.done)
                             for i, k in tracker.edges[entity.gate].items() if list(k) != [own_kind]]
    implementation = _counts(tracker, members)
    blockers = _blockers(tracker, {*members, entity.gate}, [*members, entity.gate], {r['task'] for r in matches}, 'summary')
    archived = tracker.state.get('removed', {})
    return dict(
        milestone=name, title=entity.title, description=entity.description, gate=gate,
        implementation=implementation, implementation_complete=implementation['remaining'] == 0,
        acceptance=dict(state=accepted['state'], accepted=accepted['accepted']),
        last_accepted=last,
        archived_members=sum(1 for t in (last or {}).get('members', ()) if t in archived),
        members=[_member(tracker, row, name, ownership_on) for row in page],
        members_total=len(members), members_matched=len(matches), members_truncated=len(page) < len(matches),
        # Outside blockers are bounded like member rows; counts stay complete and
        # status --milestone NAME lists the full summary.
        blocker_counts=blockers['blocker_counts'],
        blockers=blockers['blockers'] if member_limit is None else blockers['blockers'][:member_limit],
        blockers_truncated=member_limit is not None and len(blockers['blockers']) > member_limit)


def roadmap_status(tracker, *, releases=None, milestones=None, labels=(), label_mode='any', states=(),
                   sort='catalogue', member_limit=ROADMAP_MEMBER_LIMIT, limit=None, offset=0, journal=None):
    """Release, milestone, member and gate structure with bounded member rows.

    releases/milestones limit the tree to declared names; labels, states and
    sort select and order member rows. Counts, acceptance, coverage and
    readiness always describe complete scopes. limit/offset page releases.
    The filtered inventory is computed once and shared by every milestone.
    """
    from .acceptance import shared, state as acceptance_state
    from .delivery_reports import _counts, _journal
    from .inventory import inventory, validate_page
    from .milestones import ownership_coverage
    from .releases import coverage as release_coverage
    release_filter = _names(releases, tracker.releases, 'releases')
    milestone_filter = _names(milestones, tracker.milestones, 'milestones')
    require(member_limit is None or type(member_limit) is int and member_limit > 0,
            'member_limit must be a positive integer or None', code='invalid_arguments')
    require(isinstance(states, (list, tuple)) and set(states) <= {'pending', 'done'},
            'roadmap states must be pending or done', code='invalid_arguments')
    require(sort in SORTS, 'roadmap sort must be catalogue, id or title', code='invalid_arguments')
    validate_page(limit, offset)
    journal = _journal(tracker, journal)
    rows = inventory(tracker, labels=list(labels), label_mode=label_mode, states=list(states) or ['pending', 'done'],
                     sort=sort)['items']
    ownership = ownership_coverage(tracker)
    ownership_on = ownership['policy'] != 'off'
    context = shared(tracker)

    def wanted(name):
        return milestone_filter is None or name in milestone_filter

    release_names = list(tracker.releases)
    coverages = {name: release_coverage(tracker, name) for name in release_names}
    committed = {c['milestone'] for cov in coverages.values() for c in cov['commitments'] if c['milestone']}
    chosen = [n for n in release_names if release_filter is None or n in release_filter]
    page = chosen[offset:None if limit is None else offset + limit]
    release_rows = []
    for name in page:
        cov = coverages[name]
        commitments = {c['milestone'] for c in cov['commitments'] if c['milestone']}
        accepted = acceptance_state(tracker, journal, tracker.releases[name].gate, **context)
        release_rows.append(dict(
            release=name, title=tracker.releases[name].title, description=tracker.releases[name].description,
            **({} if tracker.releases[name].version is None else {'version': tracker.releases[name].version}),
            gate=_gate(tracker, tracker.releases[name].gate),
            acceptance=dict(state=accepted['state'], accepted=accepted['accepted']),
            implementation=_counts(tracker, cov['implementation']),
            coverage=dict(valid=cov['valid'], problems=cov['problems'], missing_gates=cov['missing_gates'],
                          commitments=[dict(milestone=c['milestone'], required_gate=c['required_gate'],
                                            covered=c['covered'], commitment=c['commitment'])
                                       for c in cov['commitments']]),
            milestones=[_milestone(tracker, m, journal, rows, member_limit, ownership_on, context)
                        for m in tracker.milestones if m in commitments and wanted(m)]))
    unreleased = [_milestone(tracker, m, journal, rows, member_limit, ownership_on, context)
                  for m in tracker.milestones if m not in committed and wanted(m)]
    unowned_ids = ownership['unowned']
    shown = unowned_ids if member_limit is None else unowned_ids[:member_limit]

    def short(disposition):
        rows = inventory(tracker, dispositions=[disposition], states=['pending', 'done'],
                         limit=member_limit, sort=sort)
        return dict(count=rows['matched'], items=[dict(task=r['task'], title=r['title']) for r in rows['items']],
                    truncated=rows['displayed'] < rows['matched'])
    following = offset + len(page)
    return dict(
        view='roadmap', ordering_notice=ORDERING_NOTICE, counting_notice=COUNTING_NOTICE,
        filters=dict(releases=release_filter, milestones=milestone_filter, labels=list(labels), label_mode=label_mode,
                     states=list(states), sort=sort, member_limit=member_limit),
        releases=release_rows,
        release_pagination=dict(total=len(release_names), matched=len(chosen), displayed=len(page), limit=limit,
                                offset=offset, next_offset=following if following < len(chosen) else None),
        unreleased_milestones=unreleased,
        unowned=dict(count=len(unowned_ids), policy=ownership['policy'],
                     items=[_member(tracker, tracker.status(i), None, ownership_on) for i in shown],
                     truncated=len(shown) < len(unowned_ids)),
        unplanned=short('unplanned'), rejected=short('rejected'),
        totals=dict(releases=len(release_names), milestones=len(tracker.milestones), unowned=len(unowned_ids)))


def _status_line(entry):
    implementation = entry['implementation']
    return (f'Implementation {implementation["done"]}/{implementation["total"]} done '
            f'({implementation["runnable"]} runnable, {implementation["blocked"]} blocked, '
            f'{implementation["deferred"]} deferred). '
            f'Gate prerequisites {"ready" if entry["gate"]["prerequisite_ready"] else "not ready"}. '
            f'Acceptance: {entry["acceptance"]["state"]}.')


def _sections(report, link, *, plain):
    """The rendered parts of a roadmap report, shared by one document and split pages."""
    from .model_presentation import diagnostic_text, markdown_code

    def text(value):
        return diagnostic_text(value) if plain else markdown_code(diagnostic_text(value))

    def ref(ident):
        href = link(ident) if link else None
        return f'[{ident}]({href})' if href else ident

    def member_line(m):
        line = f'- {ref(m["task"])} {text(m["title"])} — {m["state"]}; {m["status"]}.'
        if m['also_in']:
            line += ' Also in: ' + ', '.join(m['also_in']) + '.'
        if m['primary_owner']:
            line += ' Primary owner: ' + m['primary_owner'] + '.'
        for c in m['constraints']:
            via = (' via ' + ', '.join(c['via'])) if c['via'] else ''
            line += f' Waits for {ref(c["task"])} ({"; ".join(c["kinds"])}){via}.'
        return line

    def description(entry):
        # Written once on the container, shown once here for all its members (49.01).
        body = entry['description'].strip()
        return [body, ''] if body else []

    def milestone_block(entry, level):
        out = [f'{"#" * level} Milestone {entry["milestone"]} — {text(entry["title"])}', '',
               *description(entry), _status_line(entry), '']
        last = entry['last_accepted']
        if last is not None:
            changes = ([f'added since: {", ".join(last["added"])}'] if last['added'] else []) + \
                      ([f'removed since: {", ".join(last["removed"])}'] if last['removed'] else [])
            out += [f'Last accepted scope: {", ".join(last["members"]) or "none"}'
                    + (f' ({"; ".join(changes)})' if changes else ' (unchanged)') + '.', '']
        if entry['acceptance']['state'] == 'stale':
            out += ['**Stale acceptance:** the accepted scope was changed outside native operations; '
                    'it needs explicit correction (`queuetie reopen ' + entry['gate']['task'] + '`).', '']
        if entry['archived_members']:
            out += [f'Archived former members: {entry["archived_members"]} (`queuetie status ID --history`).', '']
        out += [member_line(m) for m in entry['members']]
        if entry['members_truncated']:
            out.append(f'- … {entry["members_matched"] - len(entry["members"])} more members '
                       f'(`queuetie status --milestone {entry["milestone"]} --offset {len(entry["members"])}`).')
        if not entry['members']:
            out.append('- No members match the filters.' if entry['members_total'] else '- No members.')
        gate = entry['gate']
        out += ['', f'Acceptance gate: {ref(gate["task"])} {text(gate["title"])} — '
                    f'{"complete" if gate["complete"] else "pending"}.']
        if gate['prerequisites']:
            out[-1] += ' Gate-only prerequisites: ' + ', '.join(
                f'{ref(p["task"])} ({"; ".join(p["kinds"])})' for p in gate['prerequisites']) + '.'
        counts = entry['blocker_counts']
        if entry['blockers']:
            out.append('Blockers outside this milestone or filter: ' + ', '.join(
                f'{ref(b["task"])} ({b["blocked_members"]} member(s))' for b in entry['blockers'])
                + (f', and more (`queuetie status --milestone {entry["milestone"]}`)' if entry['blockers_truncated'] else '')
                + '.')
        elif counts['outside_scope'] or counts['outside_filter']:
            out.append(f'Blockers outside: {counts["outside_scope"]} scope, {counts["outside_filter"]} filter.')
        return out + ['']

    head = ['> ' + report['ordering_notice'], '>', '> ' + report['counting_notice'], '']
    totals = report['totals']
    head += [f'Releases: {totals["releases"]}. Milestones: {totals["milestones"]}. '
             f'Planned work owned by no milestone: {totals["unowned"]}. '
             f'Unplanned review: {report["unplanned"]["count"]}. Rejected: {report["rejected"]["count"]}.', '']
    releases = []
    for release in report['releases']:
        lines = [f'## Release {release["release"]} — {text(release["title"])}', '', *description(release)]
        if 'version' in release:
            lines += [f'Version {text(release["version"])}.', '']
        implementation = release['implementation']
        lines += [f'Implementation {implementation["done"]}/{implementation["total"]} done (each task once). '
                  f'Gate {ref(release["gate"]["task"])} — prerequisites '
                  f'{"ready" if release["gate"]["prerequisite_ready"] else "not ready"}; '
                  f'acceptance: {release["acceptance"]["state"]}.', '']
        coverage = release['coverage']
        if not coverage['valid'] or coverage['missing_gates']:
            lines += ['**Coverage errors:** ' + ', '.join(
                [p['code'] for p in coverage['problems']] + [f'missing gate {g}' for g in coverage['missing_gates']]) + '.', '']
        # A task commitment owned by no milestone has no milestone to name (47.08 found the crash).
        uncovered = [c['milestone'] or 'task ' + c['commitment'].get('task', '?')
                     for c in coverage['commitments'] if not c['covered']]
        if uncovered:
            lines += ['Commitments not covered by the release gate: ' + ', '.join(uncovered) + '.', '']
        for entry in release['milestones']:
            lines += milestone_block(entry, 3)
        releases.append((release, lines))
    pages = report['release_pagination']
    more = ([f'More releases: repeat with `--offset {pages["next_offset"]}`.', '']
            if pages['next_offset'] is not None else [])
    unreleased = ['## Milestones in no release', '']
    for entry in report['unreleased_milestones']:
        unreleased += milestone_block(entry, 3)
    if not report['unreleased_milestones']:
        unreleased += ['None.', '']
    unowned = report['unowned']
    owned = ['## Planned work owned by no milestone', '', f'Count: {unowned["count"]}.', '']
    rows = [member_line(m) for m in unowned['items']]
    if unowned['truncated']:
        rows.append(f'- … {unowned["count"] - len(unowned["items"])} more '
                    '(`queuetie status --milestone` lists ownership coverage).')
    owned += rows + [''] if rows else []
    offplan = []
    for key, title, command in (('unplanned', 'Unplanned review', 'queuetie status --review'),
                                ('rejected', 'Rejected decisions', 'queuetie status --rejected')):
        section = report[key]
        offplan += [f'## {title}', '', f'Count: {section["count"]}. Outside delivery scope; inventory: `{command}`.', '']
        rows = [f'- {ref(r["task"])} {text(r["title"])}' for r in section['items']]
        if section['truncated']:
            rows.append(f'- … {section["count"] - len(section["items"])} more (`{command}`).')
        offplan += rows + [''] if rows else []
    return dict(head=head, releases=releases, more=more, unreleased=unreleased, unowned=owned, offplan=offplan,
                text=text)


def render_markdown(report, link=None, *, plain=False):
    """Readable Markdown for a roadmap report; link(task_id) returns an href or None.

    plain=True is for terminals: authored text keeps its control and
    bidirectional escaping but is not wrapped as Markdown/HTML code.
    """
    parts = _sections(report, link, plain=plain)
    lines = list(parts['head'])
    for _, release in parts['releases']:
        lines += release
    return lines + parts['more'] + parts['unreleased'] + parts['unowned'] + parts['offplan']


SPLIT_NO_RELEASE = 'no-release.md'
SPLIT_UNOWNED = 'unowned.md'


def split_name(release):
    """Deterministic file name of one release's page; release IDs are kebab-case tokens."""
    return f'release-{release}.md'


def render_split(report, index_link, page_link, page_href):
    """Index lines plus {file name: lines} for one page per release and section.

    index_link/page_link turn task IDs into hrefs relative to the index or to a
    page; page_href(name) is a page's href from the index. Every release in the
    report gets its own page, so the index lists all of them with counts.
    """
    index = _sections(report, index_link, plain=False)
    pages = _sections(report, page_link, plain=False)
    text = index['text']
    lines = list(index['head']) + ['## Releases', '']
    for release, _ in index['releases']:
        implementation = release['implementation']
        lines.append(f'- [Release {release["release"]}]({page_href(split_name(release["release"]))}) '
                     f'{text(release["title"])}'
                     + (f' (version {text(release["version"])})' if 'version' in release else '') +
                     f' — implementation {implementation["done"]}/{implementation["total"]} '
                     f'done; acceptance: {release["acceptance"]["state"]}; {len(release["milestones"])} milestone(s).')
    if not index['releases']:
        lines.append('None.')
    lines += ['', '## Other sections', '',
              f'- [Milestones in no release]({page_href(SPLIT_NO_RELEASE)}): '
              f'{len(report["unreleased_milestones"])}.',
              f'- [Planned work owned by no milestone]({page_href(SPLIT_UNOWNED)}): {report["unowned"]["count"]}.', '']
    lines += index['offplan']
    files = {split_name(release['release']): body[2:] for release, body in pages['releases']}
    titles = {split_name(release['release']): f'Release {release["release"]} — {text(release["title"])}'
              for release, _ in pages['releases']}
    files[SPLIT_NO_RELEASE] = pages['unreleased'][2:]
    titles[SPLIT_NO_RELEASE] = 'Milestones in no release'
    files[SPLIT_UNOWNED] = pages['unowned'][2:]
    titles[SPLIT_UNOWNED] = 'Planned work owned by no milestone'
    return lines, {name: (titles[name], body) for name, body in files.items()}
