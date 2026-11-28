"""One read-only combined catalogue proposal over a captured native generation.

This stages data, then delegates graph/correction and delivery decisions to the
native transfer engine. It neither publishes nor allocates durable identities.
"""
from __future__ import annotations

from copy import copy, deepcopy
from dataclasses import replace
import hashlib
import json
import re

from .progress import phased
from .bulk_requests import CREATION_FIELDS, FIELDS, MAX_REFERENCES, canonical, need
from .catalogue import ID, Task, serialize_metadata, validate_metadata, structure_text
from .errors import TaskError, require
from .labels import LABEL_DELTAS, label_edit, normalize_label_changes
from .operations import _description, _title, _task_replacements
from .references import normalize as reference, parse
from .sequences import SEQUENCE_ID, Sequence, metadata as sequence_metadata
from .sequence_transfers import ACTIONS, canonical_request, membership, membership_lists, affected_sequences, reason_text


def _name(value):
    need(type(value) is str and re.fullmatch(SEQUENCE_ID, value))
    return value


def _allocations(before, rows):
    from .allocation import AllocationPool, reserved_ids
    creates, ids = {}, {}
    reserved = reserved_ids(before)
    for row in rows:
        if row['kind'] != 'create': continue
        ref = row['ref']
        need(ref not in creates, 'duplicate_ref', reference=ref)
        creates[ref] = row
        if 'id' in row:
            ident = row['id']
            need(type(ident) is str and re.fullmatch(ID, ident))
            require(ident not in reserved,
                    'create ID is already reserved', code='conflict', details={'task': ident})
            ids[ref] = ident
            reserved.add(ident)
    # Bulk candidates use the configured default group, in create order.
    # Parentage is an independent field (including forward references), as in
    # the version-1 contract corpus; it does not choose an allocation namespace.
    pool = AllocationPool(reserved)
    for ref in creates:
        if ref in ids: continue
        ident = pool.allocate(before.config.defaults['group'])
        ids[ref] = ident
    return {ref: ids[ref] for ref in creates}


class Resolution:
    def __init__(self, before, request, *, created=None):
        self.before, self.request = before, request
        self.created = _allocations(before, request['operations']) if created is None else created
        self.known = set(before.tasks) | set(self.created.values())
        self.count, self.writes, self.index = 0, {}, 0

    def task(self, value, *, group=False):
        self.count += 1
        need(self.count <= MAX_REFERENCES, 'limit_exceeded', limit='references')
        need(type(value) is str)
        if value.startswith('$'):
            need(value[1:] in self.created, 'unresolved_reference', reference=value)
            return self.created[value[1:]]
        ident = self.before.aliases.get(value, value)
        need(ident in self.known or group and re.fullmatch(r'G[0-9]{2}', ident), 'unknown_identity', target=value)
        return ident

    def ref(self, value):
        need(type(value) is str)
        if value.startswith('task:$') and value.endswith(':completion'):
            value = 'task:' + self.task(value[5:-11]) + ':completion'
            return reference(value, lambda ident: ident)
        try:
            return reference(value, lambda v: self.task(v, group=True))
        except TaskError as error:
            if error.code == 'invalid_arguments' and not error.details.get('reason'):
                need(False, operation=self.index)
            raise

    def ids(self, values):
        need(type(values) is list)
        return [self.task(v) for v in values]

    def write(self, entity, field):
        if field in LABEL_DELTAS: field = 'labels'
        key = entity, field
        need(key not in self.writes or self.writes[key] == self.index, 'duplicate_field',
             operation=self.index, target=entity, field=field)
        self.writes[key] = self.index

    def fields(self, fields):
        fields = deepcopy(fields)
        # Keep legacy replacement request identity intact; new delta intent
        # normalizes independently of the target's current/final label set.
        if LABEL_DELTAS & fields.keys(): fields = normalize_label_changes(fields)
        for field in ('requires', 'after'):
            if field in fields:
                need(type(fields[field]) is list, operation=self.index)
                fields[field] = [self.ref(v) for v in fields[field]]
        if fields.get('parent') is not None: fields['parent'] = self.task(fields['parent'])
        if 'title' in fields: fields['title'] = _title(fields['title'])
        if 'description' in fields: fields['description'] = _description(fields['description'])
        for key in ('labels', 'aliases'):
            if key in fields: need(type(fields[key]) is list, operation=self.index)
        return fields

    def delivery(self, raw, context):
        """Substitute only structured positions, then use native normalization."""
        raw = deepcopy(raw)
        raw['targets'] = self.ids(raw['targets'])
        need(type(raw['source']) is dict)
        source = {}
        for token, value in raw['source'].items():
            ident = self.task(token)
            need(ident not in source)
            source[ident] = value
        raw['source'] = source
        body = raw['delivery']
        for row in body.get('milestones', {}).values():
            need(type(row) is dict)
            if 'items' in row: row['items'] = self.ids(row['items'])
            if 'gate' in row: row['gate'] = self.task(row['gate'])
        gates = {}
        for token, row in body.get('gates', {}).items():
            need(type(row) is dict)
            key = self.ref(token) if ':' in token else self.task(token)
            need(key not in gates, 'duplicate_field', operation=self.index, target=key)
            gates[key] = {field: [self.ref(v) for v in values] if type(values) is list else values
                          for field, values in row.items()}
        body['gates'] = gates
        if 'convert_gates' in body: body['convert_gates'] = self.ids(body['convert_gates'])
        need(type(body.get('obligations', [])) is list)
        for row in body.get('obligations', []):
            need(type(row) is dict and 'gate' in row and 'prerequisite' in row)
            row['gate'], row['prerequisite'] = self.task(row['gate']), self.task(row['prerequisite'])
            if type(row.get('destination')) is dict and 'gate' in row['destination']:
                row['destination']['gate'] = self.task(row['destination']['gate'])
        actions = raw.get('actions', {})
        need(type(actions) is dict)
        raw['actions'] = {key: self.ids(values) for key, values in actions.items()}
        if raw.get('planning') is not None:
            raw['planning']['targets'] = self.ids(raw['planning']['targets'])
        raw.update(include_optional=context.include_optional, request_id=self.request['request_id'])
        result = canonical_request(context, raw)
        for name, row in result['delivery']['milestones'].items():
            for field in row: self.write('milestone:' + name, field)
        for gate, row in result['delivery']['gates'].items():
            for field in row: self.write(gate, field)
        for name in affected_sequences(result):
            # A sequence this request adds may receive the transfer's targets: the
            # add sets its initial items and the transfer inserts into them (48.04).
            # An existing sequence keeps one writer of its items.
            if name in self.before.sequences:
                self.write('sequence:' + name, 'items')
        return result


def _task(task, fields, newline):
    fields = label_edit(task.labels, fields)
    data = deepcopy(task.metadata)
    for key, value in fields.items():
        if key in ('title','description'): continue
        if key in ('model_override','parent','test_guidance') and value is None or key in ('labels','aliases') and not value:
            data.pop(key, None)
        else: data[key] = value
    task = replace(task, metadata=validate_metadata(data, ident=task.id), title=fields.get('title', task.title))
    if 'description' in fields:
        value = fields['description'].replace('\r\n','\n').replace('\r','\n').replace('\n',newline)
        task = replace(task, body=value, start=0, description_start=0)
    return task


def _new(ident, position, fields, default, newline):
    task = Task(ident, '', False, position, '', dict(priority=default, requires=[], after=[], unit=None),
                0, 0, 0, 0, 0, 0, 0, 0)
    return _task(task, fields, newline)


def _sequence(old, ident, fields, newline):
    if old is None:
        old = Sequence(ident, '', (), '', 0, 0, 0, 0, 0, 0, 0)
    description = fields.get('description', old.description).replace('\r\n','\n').replace('\r','\n').replace('\n',newline).strip()
    return replace(old, title=fields.get('title', old.title), description=description,
                   items=tuple(fields.get('items', old.items)))


def _model_review(final, ids, policy):
    from .model_validation import ModelAuthoringValidation
    from .model_publication import ModelProposal
    validator = ModelAuthoringValidation(policy)
    receipt = validator(ModelProposal.capture(final, 'bulk', list(dict.fromkeys(ids))))
    configuration = None
    if receipt is not None:
        from .provider_publication import assert_publication_current
        try:
            assert_publication_current(receipt)
        except TaskError as error:
            if error.code == 'conflict':
                raise TaskError('bulk validation authority changed; review again', code='conflict',
                    details={**error.details, 'reason':'validation_changed', 'native_reason':error.details.get('reason')}) from error
            raise
        configuration = receipt.configuration.capture_fingerprint
    report = validator.report
    # Invocation IDs/timings are not revision inputs. Bind the native captured
    # configuration/discovery/trust/artifact observations, including absence.
    observations = []
    for row in report['results']:
        value = row['model_resolution']
        provenance = value.get('provenance') or {}
        observations.append(dict(tasks=row['tasks'], status=value['status'], reason=value['reason'],
            selection=provenance.get('selection'), artifact=provenance.get('artifact'),
            authorization=provenance.get('authorization'),
            snapshot=provenance.get('invocation', {}).get('snapshot_fingerprint')))
    binding = hashlib.sha256(canonical(dict(configuration=configuration, policy=report['policy'],
        origin=report['policy_source'], observations=observations)).encode('utf-8')).hexdigest()
    return report, binding, receipt


def release_fields(fields, resolution):
    """Canonical release fields: identities and typed references resolved (48.04).

    Preview and recovery both use it, so a retry's intent matches the original.
    """
    from .releases import commitments as normalize_commitments
    result = dict(fields)
    if 'commitments' in fields:
        result['commitments'] = normalize_commitments(fields['commitments'], resolution.task)
    if 'gate' in fields:
        result['gate'] = resolution.task(fields['gate'])
    for key in ('requires', 'after', 'start_requires', 'start_after'):
        if key in fields:
            result[key] = [resolution.ref(value) for value in fields[key]]
    return result


def _stage_releases(before, tasks, milestones, delivery_edits, rows, resolution, created_fields):
    """Release declarations as catalogue edits, staged after the final milestones (48.04).

    Each operation follows `change_release`: a new release names an unassociated
    gate and converts it explicitly, an edit keeps its gate, and `requires`/`after`
    replace the gate's own prerequisites. Returns the tasks, staged releases and
    edits; the combined graph validates everything once.
    """
    from .lifecycle import _apply
    from .operations import _description, _title
    from .releases import metadata as release_metadata, read_releases, version_value
    from .sequences import SEQUENCE_ID
    source = before.catalogue_text
    nl = '\r\n' if '\r\n' in source else '\n'
    tasks, edits, added = dict(tasks), [], []
    def lines(text): return text.replace('\r\n', '\n').replace('\r', '\n')
    for index, row in rows:
        resolution.index = index
        name, operation = row['id'], row['operation']
        need(re.fullmatch(SEQUENCE_ID, name), 'invalid_request', operation=index)
        fields = row['fields'] = release_fields(row['fields'], resolution)
        old = before.releases.get(name)
        require(old is None if operation == 'add' else old is not None,
                f'duplicate release {name}' if operation == 'add' else f'unknown release {name}',
                code='conflict' if operation == 'add' else 'unknown_identity', details={'operation': index})
        for field in fields: resolution.write('release:' + name, field)
        title = _title(fields['title']) if 'title' in fields else old.title
        description = _description(fields['description']) if 'description' in fields else old.description if old else ''
        commitments = fields['commitments'] if 'commitments' in fields else list(old.commitments) if old else []
        gate = fields['gate'] if 'gate' in fields else old.gate
        if fields.get('version'):
            version_value(fields['version'], code='invalid_arguments')
        version = (fields['version'] or None) if 'version' in fields else old.version if old else None
        require(tasks[gate].gate, 'name an existing release gate', code='unknown_identity', details={'operation': index})
        require(old is None or old.gate == gate, 'release gate identity cannot be silently reassigned', code='conflict',
                details={'operation': index})
        converting = gate not in before.scoped_gates
        require(fields.get('convert_gate', False) == converting and (old is not None or converting),
                'a new release needs an unassociated gate and explicit convert_gate', code='conflict',
                details={'reason': 'gate_conversion_required', 'operation': index, 'gates': [gate] if converting else []})
        require(not converting or not tasks[gate].done, 'reopen a completed legacy gate before release conversion',
                code='conflict', details={'operation': index})
        start = dict(old.start_barrier) if old else {}
        for relation in ('requires', 'after'):
            if 'start_' + relation in fields:
                start[relation] = list(fields['start_' + relation])
        start = {relation: refs for relation, refs in start.items() if refs}
        changed = {}
        for relation in ('requires', 'after'):
            if relation in fields:
                if relation in created_fields.get(gate, {relation}):
                    resolution.write(gate, relation)
                else:  # a gate created by this request leaves its prerequisites to its release
                    resolution.writes[(gate, relation)] = index
                changed[relation] = list(fields[relation])
        if changed:
            tasks[gate] = replace(tasks[gate], metadata={**tasks[gate].metadata, **changed})
        if old is None:
            added.append(f'## Release {name} — {title}\n\n<!-- release: {release_metadata(commitments, gate, start, version)} -->\n\n'
                         + lines(description).strip('\n') + '\n\n')
            continue
        def edit(begin, end, value):
            if source[begin:end] != value:
                edits.append(dict(start=begin, before=source[begin:end], after=value))
        if title != old.title: edit(old.title_start, old.title_end, title)
        if commitments != list(old.commitments) or start != old.start_barrier or version != old.version:
            edit(old.metadata_start, old.metadata_end, release_metadata(commitments, gate, start, version))
        if description != old.description:
            edit(old.description_start, old.end, nl * 2 + lines(description).strip('\n').replace('\n', nl) + nl * 2)
    if added:
        ending = (len(source) - len(source.rstrip('\r\n'))) // len(nl)
        follows = any(row['start'] == len(source) for row in delivery_edits)  # a new milestone block ends in a blank line
        edits.append(dict(start=len(source), before='',
                          after=('' if follows else nl * max(0, 2 - ending)) + ''.join(added).replace('\n', nl)))
    staged = read_releases(_apply(source, sorted([*delivery_edits, *edits], key=lambda e: e['start'])))
    return tasks, staged, edits


def _render(before, after, delivery_edits, *, _edits=None):
    """Splice one immutable source, grouping creations at native insertion points."""
    source = before.catalogue_text
    nl = '\r\n' if '\r\n' in source else '\n'
    visible = structure_text(source)
    groups = {}
    for task in before.tasks.values(): groups.setdefault(task.group, []).append(task)
    edits = [(row['start'], row['start'] + len(row['before']), row['after']) for row in delivery_edits]
    insertions = {}
    def insert(offset, text): insertions.setdefault(offset, []).append(text)
    def paragraph(text): return nl * 2 + text.replace('\r\n','\n').replace('\r','\n').strip('\n').replace('\n',nl) + nl * 2
    for ident, task in before.tasks.items():
        new = after.tasks[ident]
        changes = {key: getattr(new, key) for key in ('title','description') if getattr(task,key) != getattr(new,key)}
        if changes: edits.extend(_task_replacements(before, [ident], changes))
        if task.metadata != new.metadata:
            edits.append((task.metadata_start, task.metadata_end, serialize_metadata(new.metadata, ident=ident)))
        if task.done != new.done: edits.append((task.checkbox_offset, task.checkbox_offset + 1, ' '))
    new_groups = {}
    for ident, task in after.tasks.items():
        if ident in before.tasks: continue
        block = (f'<a id="{task.anchor}"></a>\n\n- [ ] **{ident} — {task.title}**\n\n'
                 f'<!-- task: {serialize_metadata(task.metadata, ident=ident)} -->\n\n' + task.description + '\n\n').replace('\r\n','\n').replace('\n',nl)
        same = groups.get(task.group, [])
        if same:
            gate = next((t for t in same if t.gate), None)
            offset = source.rfind(f'<a id="{gate.anchor}"></a>', 0, gate.start) if gate and not task.gate else same[-1].end
            insert(offset, block)
        else:
            new_groups.setdefault(task.group, []).append(block)
    for group, blocks in new_groups.items():
        heading = re.search(r'^## ' + re.escape(group) + r' — .*$', visible, re.M)
        if heading:
            from .catalogue import SCOPE_START
            following = re.search(r'^## (?:[0-9]{2} — |Sequence )|' + SCOPE_START, visible[heading.end():], re.M)
            offset = heading.end() + following.start() if following else len(source)
            insert(offset, nl * 2 + ''.join(blocks))
        else: insert(len(source), nl * 2 + f'## {group} — Tasks' + nl * 2 + ''.join(blocks))
    for name, old in before.sequences.items():
        new = after.sequences.get(name)
        if new is None: edits.append((old.start, old.end, ''))
        else:
            if old.title != new.title: edits.append((old.title_start, old.title_end, new.title))
            if old.items != new.items: edits.append((old.metadata_start, old.metadata_end, sequence_metadata(new.items, new.start_barrier)))
            if old.description != new.description: edits.append((old.description_start, old.end, paragraph(new.description)))
    for name, seq in after.sequences.items():
        if name not in before.sequences:
            insert(len(source), nl * 2 + f'## Sequence {name} — {seq.title}' + nl * 2 +
                   '<!-- sequence: ' + sequence_metadata(seq.items, seq.start_barrier) + ' -->' + paragraph(seq.description))
    for offset, blocks in insertions.items(): edits.append((offset, offset, ''.join(blocks)))
    parts, cursor = [], 0
    # At shared boundaries insertions precede replacements, never overwrite one.
    for start, end, text in sorted(edits, key=lambda e: (e[0], e[1])):
        require(cursor <= start <= end <= len(source), 'overlapping bulk catalogue spans', code='conflict')
        parts.extend((source[cursor:start], text))
        if _edits is not None and source[start:end] != text:
            _edits.append(dict(start=start, before=source[start:end], after=text))
        cursor = end
    parts.append(source[cursor:])
    return ''.join(parts)


def _compact_effects(impact, written):
    """Effects without the context of unchanged tasks and gates (46.01)."""
    effects = dict(impact)
    effects['target_contexts'] = {
        i: row for i, row in impact['target_contexts'].items()
        if i in written or row['effective_before'] != row['effective_after']
        or row['group_gates_before'] != row['group_gates_after']}
    effects['gate_effects'] = {
        i: row for i, row in impact['gate_effects'].items()
        if row['before'] != row['after'] or row['dependencies_before'] != row['dependencies_after']
        or row['context_changed'] or row['reopen_required'] or row['complete_before'] != row['complete_after']}
    return effects


def _creations(final, normalized, resolution, offplan):
    """Each off-plan create's native creation record and reason, validated as `add` validates them."""
    if not offplan:
        return {}
    from .disposition_transitions import _execution_invariants, normalize_reason
    from .resolutions import canonical as canonical_resolution
    from .text_input import CAPTURE_DESCRIPTION_MAX_BYTES, CAPTURE_REASON_MAX_BYTES, bounded_text
    _execution_invariants(final)
    rows = {resolution.created[row['ref']]: row for row in normalized['operations'] if row['kind'] == 'create'}
    result = {}
    for ident, plan in offplan.items():
        disposition, task, row = plan['disposition'], final.tasks[ident], rows[ident]
        require(ident not in final.milestone_membership, f'{ident}: off-plan capture cannot have milestone placement',
                code='invalid_arguments')
        description = row.get('description', '')
        bounded_text(description, CAPTURE_DESCRIPTION_MAX_BYTES, 'off-plan description')
        reason = normalize_reason(plan.get('reason'), required=disposition == 'rejected')
        if reason is not None:
            bounded_text(reason, CAPTURE_REASON_MAX_BYTES, 'capture reason')
        value = canonical_resolution(final, disposition, plan.get('resolution'), target=plan.get('resolution_target'),
                                     evidence_notes=plan.get('evidence_notes', ()),
                                     evidence_message=plan.get('evidence_message'), targets=[ident])
        metadata = task.metadata
        creation = dict(title=task.title, description=description, priority=metadata['priority'],
                        requires=list(metadata['requires']), after=list(metadata['after']), unit=metadata['unit'],
                        labels=list(metadata.get('labels', [])), aliases=list(metadata.get('aliases', [])),
                        parent=metadata.get('parent'), model_override=deepcopy(metadata.get('model_override')),
                        disposition=disposition,
                        **({'test_guidance': deepcopy(metadata['test_guidance'])} if 'test_guidance' in metadata else {}),
                        **({'resolution': value} if value is not None else {}))
        from .disposition_state import validate_creation
        validate_creation(creation)
        result[ident] = dict(creation=creation, reason=reason)
    return result


COMPACT_OMISSIONS = ['catalogue', 'references of unchanged owners',
                     'effects.target_contexts of unchanged tasks', 'effects.gate_effects of unchanged gates']


@phased('report')
def prepare(before, request, *, _validation=None, _snapshot_revision=None, _size_kind='authoring', _delivery_version=None,
            explain='compact'):
    """Return the internal final candidate and detached review; no I/O or writes.

    `explain` is 'compact' (the default preview), 'full' (every explanation,
    including the resulting catalogue) or None: publication and recovery need
    only the decisions and the revision, never the human-facing report.
    """
    require(explain in ('compact', 'full', None), 'invalid bulk explanation level')
    from .hierarchy import index_parents
    from .identities import alias_index
    from .milestone_reorganization import stage, review
    from .sequence_transfer_impact import analyze_graph
    from .disposition_transitions import transition_definitions

    # 47.09: a leading rename is staged first, as native `rename` stages it; every
    # other operation stages against the renamed generation and so addresses the
    # new names. The original generation still owns the review diff, the revision
    # and the receipt's catalogue edits.
    original, renamed, reorders = before, None, {}
    rows = request['operations']
    if rows and rows[0]['kind'] == 'rename':
        from .renames import stage as stage_renames
        try:
            before, renamed = stage_renames(original, rows[0]['renames'], configuration=False)
        except TaskError as error:
            error.details.setdefault('operation', 0)
            raise
    # 47.06: leading reorders stage next, each against the previous generation.
    for index in range(1 if renamed is not None else 0, len(rows)):
        if rows[index]['kind'] != 'reorder':
            break
        from .reorders import chained, resolve, stage as stage_reorder
        try:
            kind, order = resolve(before, rows[index])
            staged, rewiring = chained(before, rows[index])  # 47.07: release chain insertion
            before = stage_reorder(staged, kind, order)
        except TaskError as error:
            error.details.setdefault('operation', index)
            raise
        reorders[index] = dict(container=kind, order=order,
                               **({} if rewiring is None else dict(chain=rewiring['chain'], edge_changes=rewiring['changes'])))
    if before is not original:
        before._files = (None if original._files is None else
                         {**original._files, original.config.tasks: before.catalogue_text.encode('utf-8')})
    resolution = Resolution(before, request)
    newline = '\r\n' if '\r\n' in before.catalogue_text else '\n'
    tasks, sequences = dict(before.tasks), dict(before.sequences)
    normalized = deepcopy(request)
    if renamed is not None:
        normalized['operations'][0]['renames'] = renamed['renames']
    from .reorders import canonical as canonical_reorder
    for index in reorders:
        normalized['operations'][index] = canonical_reorder(normalized['operations'][index])
    delivery_row, appends, models, offplan, release_rows, created_fields = None, {}, [], {}, [], {}
    for index, row in enumerate(normalized['operations']):
        resolution.index = index
        kind = row['kind']
        try:
            if kind in ('rename', 'reorder'):
                continue  # staged above
            if kind == 'delivery':
                delivery_row = index, row
                continue
            if kind == 'release':
                release_rows.append((index, row))  # staged with the final milestones below
                continue
            if kind in ('create','edit'):
                if kind == 'create':
                    ident = resolution.created[row['ref']]
                    created_fields[ident] = set(row) & FIELDS
                    fields = resolution.fields({k:v for k,v in row.items() if k in FIELDS})
                    for field in FIELDS: resolution.write(ident, field)
                    plan = {k: row[k] for k in CREATION_FIELDS if k in row}
                    disposition = plan.get('disposition', 'planned')
                    if disposition != 'planned':
                        require(not ident.startswith('G'), 'gate objects must remain planned', code='conflict',
                                details={'reason': 'gate_target', 'operation': index})
                        need('in_milestone' not in row, 'unsupported_combination', operation=index)
                        if plan.get('resolution_target') is not None:
                            plan['resolution_target'] = row['resolution_target'] = resolution.task(plan['resolution_target'])
                        fields['disposition'] = disposition
                        offplan[ident] = plan
                    else:
                        # Reasons and resolutions describe off-plan capture only, as for native add.
                        need(not set(plan) - {'disposition'}, 'unsupported_combination', operation=index)
                    tasks[ident] = _new(ident, len(tasks), fields, before.config.defaults['priority'], newline)
                    row.update(fields)
                    if 'in_milestone' in row: appends.setdefault(_name(row['in_milestone']), []).append(ident)
                else:
                    ident = resolution.task(row['target'])
                    need(ident in before.tasks, 'unsupported_combination', operation=index)
                    fields = resolution.fields(row['changes'])
                    for field in fields: resolution.write(ident, field)
                    tasks[ident] = _task(tasks[ident], fields, newline)
                    row.update(target=ident, changes=fields)
                if fields.get('model_override') is not None: models.append(ident)
            else:
                name, operation, fields = _name(row['id']), row['operation'], row['fields']
                for field in ('title','description'):
                    if field in fields: fields[field] = _title(fields[field]) if field == 'title' else _description(fields[field])
                if 'items' in fields: fields['items'] = resolution.ids(fields['items'])
                for field in (('title','description','items') if operation in ('add','remove') else fields):
                    resolution.write('sequence:' + name, field)
                require(name not in before.sequences if operation == 'add' else name in before.sequences,
                        'duplicate or unknown sequence', code='conflict' if operation == 'add' else 'unknown_identity')
                if operation == 'remove': sequences.pop(name)
                else: sequences[name] = _sequence(sequences.get(name), name, fields, newline)
        except TaskError as error:
            error.details.setdefault('operation', index)
            raise
    context = copy(before)
    context.tasks, context.sequences = tasks, sequences
    context.units = {}
    for task in tasks.values(): context.units.setdefault(task.key, []).append(task.id)
    context.parents, context.children, context.depths = index_parents(tasks)
    alias_index([*tasks.values(), *before._archived_tasks.values()])
    transfer = None
    if delivery_row is not None:
        resolution.index = delivery_row[0]
        transfer = resolution.delivery(delivery_row[1]['request'], context)
        delivery_row[1]['request'] = {k:v for k,v in transfer.items() if k not in ('request_id','include_optional')}
    changes, leaving, roots = {}, [], set()
    if transfer is not None:
        for ident in transfer['targets']:
            require(membership(before, ident) == transfer['source'][ident], 'stale transfer source', code='conflict', details={'reason':'stale_source','task':ident})
            require(set(context.units[tasks[ident].key]) <= set(transfer['targets']), 'name the whole transfer unit', code='conflict', details={'reason':'partial_unit'})
            # The delivery alone moves its targets; its receipt records their membership (48.04).
            staged_at = next(((name, list(seq.items).index(ident)) for name, seq in sequences.items() if ident in seq.items), None)
            source_at = next(((name, list(seq.items).index(ident)) for name, seq in before.sequences.items() if ident in seq.items), None)
            need(staged_at == source_at, 'unsupported_combination', target=ident,
                 detail='an ordinary sequence operation cannot move a delivery target; use the delivery destination')
        if transfer['planning'] is not None:
            # The companion commits or withdraws existing work under the same
            # rules as a native delivery reorganization (01.19, 48.03).
            companion = transfer['planning']
            require(all(i in before.tasks and not tasks[i].gate for i in companion['targets']),
                    'delivery companions commit or withdraw existing non-gate work', code='invalid_arguments')
            reason_text(companion['reason'], required=True)
            definitions = transition_definitions(context, companion['targets'], companion['disposition'])
            require(not any(row['before'] != 'planned' and row['after'] != 'planned' for row in definitions['changes'].values()),
                    'delivery companions commit or withdraw work; off-plan reconsideration remains separate',
                    code='invalid_arguments', details={'reason': 'incompatible_actions'})
            if not definitions['changed']:
                from .disposition_transitions import _latest_reason
                require(all(_latest_reason(before, i) == (True, companion['reason']) for i in companion['targets']),
                        'reason amendment is a separate planning operation', code='invalid_arguments',
                        details={'reason': 'incompatible_actions'})
            tasks, changes, leaving = definitions['tasks'], definitions['changes'], definitions['leaving']
            joining = definitions['joining']
            require(all(i in transfer['targets'] for i in joining),
                    'new commitments must name an explicit transfer placement', code='invalid_arguments',
                    details={'reason': 'invalid_placement'})
            require(not leaving or transfer['destination'] is None, 'withdrawal requires detachment', code='invalid_arguments')
            require(all(i in transfer['targets'] or i not in before.sequence_membership for i in leaving),
                    'sequenced withdrawals need exact transfer sources', code='invalid_arguments')
            roots = set(leaving) | set(joining) | set(definitions['changed']).intersection(before.done)
        if transfer['destination'] is not None:
            for ident in transfer['targets']:
                require(tasks[ident].disposition == 'planned', 'only planned work can be placed in a delivery sequence',
                        code='invalid_arguments', details={'reason': 'planning_required', 'task': ident})
        names = affected_sequences(transfer)
        transfer_lists = {name: list(seq.items) for name, seq in sequences.items() if name in names}
        lists = membership_lists(transfer_lists, transfer)
        for name, items in lists.items():
            old = before.sequences.get(name)
            require(not old or not old.items or not before.tasks[old.items[-1]].gate or items and items[-1] == old.items[-1],
                    'transfer cannot move a closing gate', code='conflict')
            sequences[name] = replace(sequences[name], items=tuple(items))
    body = deepcopy(transfer['delivery']) if transfer is not None else dict(milestones={},gates={},convert_gates=[],obligations=[])
    for name, added in appends.items():
        need(('milestone:' + name, 'items') not in resolution.writes, 'duplicate_field', target='milestone:' + name, field='items')
        need(name in before.milestones, 'unknown_identity', target='milestone:' + name)
        body['milestones'].setdefault(name, {})['items'] = [*before.milestones[name].items, *added]
    tasks, milestones, delivery_edits, _ = stage(before, tasks, body)
    releases = None
    if release_rows:
        try:
            tasks, releases, release_edits = _stage_releases(before, tasks, milestones, delivery_edits, release_rows,
                                                             resolution, created_fields)
        except TaskError as error:
            error.details.setdefault('operation', resolution.index)
            raise
        delivery_edits = [*delivery_edits, *release_edits]
    # Match native metadata writing (notably explicit legacy planned defaults)
    # only when that metadata span is actually authored by this proposal.
    tasks = {ident: replace(task, metadata=json.loads(serialize_metadata(task.metadata, ident=ident)))
             if ident not in before.tasks or task.metadata != before.tasks[ident].metadata else task
             for ident, task in tasks.items()}
    # Resolve container existence/boundaries against the final declarations.
    # An ungated sequence has implementation scope, no acceptance capability.
    for task in tasks.values():
        for values in (task.metadata['requires'], task.metadata['after']):
            for value in values:
                parts = parse(value)
                if parts is None or parts[0] == 'task': continue
                kind, name, boundary = parts
                entities = (sequences if kind == 'sequence' else milestones if kind == 'milestone'
                            else before.releases if releases is None else releases)
                need(name in entities, 'unknown_identity', target=value)
                if kind == 'sequence' and boundary == 'acceptance':
                    items = entities[name].items
                    need(items and tasks[items[-1]].gate, 'unknown_identity', target=value)
    # Native combined graph/claim analysis is the sole correction planner.
    impact = analyze_graph(before, sequences, list(tasks), tasks=tasks, milestones=milestones,
                           planning_roots=roots, leaving=leaving, releases=releases)
    final = impact.pop('tracker')
    final.parents, final.children, final.depths = context.parents, context.children, context.depths
    final.aliases = alias_index([*final.tasks.values(), *before._archived_tasks.values()])
    required = impact['required_actions']
    if transfer is None:
        # Ordinary native authoring does not require acknowledgements for a
        # pending gate's implicit scope. It cannot authorize lifecycle actions.
        required['acknowledge_gates'] = []
        require(not any(required.values()), 'generic edits require explicit native correction first or a delivery companion',
                code='conflict', details={'reason':'reconciliation_required','required_actions':required})
    actions = transfer['actions'] if transfer is not None else {key:[] for key in ACTIONS}
    missing = {key:sorted(set(required[key]) - set(actions[key])) for key in ACTIONS}
    extra = {key:sorted(set(actions[key]) - set(required[key])) for key in ACTIONS}
    correction_reason = transfer['reason'] or (transfer['planning']['reason'] if transfer['planning'] else None) if transfer else None
    if required['reopen']: reason_text(correction_reason, required=True)
    delivery_review = (review(before, final, body, leaving,
                              **({} if _delivery_version is None else dict(version=_delivery_version)))
                       if transfer is not None or appends else None)
    can_apply = not any(missing.values()) and not any(extra.values()) and (delivery_review is None or delivery_review['decisions_valid'])
    edits = []
    text = _render(before, final, delivery_edits, _edits=edits)
    from .tracker import Tracker
    # One final parse verifies the rendered structure as well as the staged
    # graph. It never reloads project files, and its count is independent of rows.
    rendered = Tracker(before.root, config=before.config, policy=(before.optional_policy, before.policy_bytes),
        catalogue_text=text, state=deepcopy(final.state), include_optional=before.include_optional,
        _skip_planning_history=True, _head=before.head, _today=before.today, _now=before.now, _settled=before)
    require({i:(t.title,t.description,t.metadata,t.done) for i,t in rendered.tasks.items()} ==
            {i:(t.title,t.description,t.metadata,t.done) for i,t in final.tasks.items()},
            'rendered proposal differs from staged task definitions', code='invalid_data')
    final = rendered
    if original.catalogue_text != before.catalogue_text:
        # The receipt's edits replay against the published (original) catalogue:
        # one edit spanning everything the rename and the other operations changed.
        source = original.catalogue_text
        head = 0
        while head < min(len(source), len(text)) and source[head] == text[head]:
            head += 1
        tail = 0
        while tail < min(len(source), len(text)) - head and source[-1 - tail] == text[-1 - tail]:
            tail += 1
        edits = [dict(start=head, before=source[head:len(source) - tail], after=text[head:len(text) - tail])]
    final._bulk_edits = edits
    final._bulk_transfer = transfer
    # Pre-transfer lists, including a sequence this request adds before the transfer fills it.
    final._bulk_transfer_lists = transfer_lists if transfer is not None else {}
    final._bulk_creations = _creations(final, normalized, resolution, offplan)
    from .sequence_size import review as size_review, annotate
    assessment = size_review(before, final, kind=_size_kind, reopened=required['reopen'])
    written = list(dict.fromkeys(entity for entity, field in resolution.writes if entity in tasks))
    if explain is None:
        report = annotate(final, {})
    else:
        from .preview import describe
        from .operations import _state_text
        outputs = [(before.config.tasks, text), (before.config.state, _state_text(final, original._files)),
                   (before.config.todo, final.markdown())]
        report = describe(original, final, outputs, operation='bulk', tasks=written, detail=explain == 'full')
    if renamed is not None:
        report.update(renames=renamed['renames'], rewritten_references=renamed['rewritten_references'],
                      history_event=dict(change='renamed', renames=renamed['renames']))
    if reorders:
        report['reorders'] = [dict(row) for row in reorders.values()]
    report.update(request=normalized, request_id=request['request_id'], created_ids=resolution.created,
                  changed=text != original.catalogue_text, can_apply=can_apply and assessment['can_apply'], required_actions=required,
                  missing_actions=missing, unexpected_actions=extra,
                  effects=_compact_effects(impact, set(written)) if explain == 'compact' else impact,
                  delivery=delivery_review, planning_changes=changes, publication='not-started', recovery='none',
                  creations={ident: dict(disposition=row['creation']['disposition'], reason=row['reason'],
                                         resolution=deepcopy(row['creation'].get('resolution')))
                             for ident, row in final._bulk_creations.items()})
    if explain == 'full':
        report.update(catalogue=text, detail='full', omitted=[])
    elif explain == 'compact':
        report.update(detail='compact', omitted=list(COMPACT_OMISSIONS))
    if models:
        observation = _model_review(final, models, request.get('model_validation')) if _validation is None else _validation
        report['model_validation'], report['model_validation_revision'], _ = observation
        final._bulk_validation = observation
    from .api import _revision
    report['revision'] = hashlib.sha256(canonical(dict(snapshot=_snapshot_revision or _revision(original), request=normalized,
        allocation=resolution.created, catalogue=text, required_actions=required, delivery=delivery_review,
        validation=report.get('model_validation_revision'))).encode('utf-8')).hexdigest()
    return final, report
