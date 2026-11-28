"""28.01 protocol witness, not a facade, domain planner or publication engine.

Domain facts in the frozen corpus stand for native graph/impact/authority results.
This pure witness only admits intent and classifies consent/freshness/retry paths.
Later implementation tasks must run the same cases with actual domain results.
"""
from copy import deepcopy
import hashlib
import json
import math
import re

MAX_BYTES = 1_048_576
MAX_DEPTH = 32
MAX_OPERATIONS = 1000
MAX_REFERENCES = 10_000
ACTIONS = ('acknowledge_gates', 'reopen', 'clear_selection', 'cancel_deferrals')
FIELDS = {'title', 'description', 'priority', 'requires', 'after', 'unit', 'parent',
          'labels', 'aliases', 'model_override'}
ERRORS = {
    **dict.fromkeys(('invalid_request', 'unsupported_operation', 'unsupported_field',
                    'unsupported_combination', 'duplicate_field', 'duplicate_ref',
                    'invalid_policy', 'limit_exceeded', 'incompatible_actions'), 'invalid_arguments'),
    'unknown_identity': 'unknown_identity', 'unresolved_reference': 'unknown_identity',
    'dependency_cycle': 'invalid_data', 'invalid_model': 'invalid_data',
    **dict.fromkeys(('stale_revision', 'root_mismatch', 'policy_mismatch', 'stale_retry',
                    'request_id_conflict', 'reconciliation_required', 'validation_changed'), 'conflict'),
    'recovery_pending': 'recovery_pending', 'model_validation_failed': 'model_validation_failed',
}


class ContractViolation(ValueError):
    def __init__(self, reason, **details):
        super().__init__(reason)
        self.reason, self.code = reason, ERRORS[reason]
        self.details = deepcopy(details)
        self.publication = 'not-started'


def need(condition, reason='invalid_request', **details):
    if not condition:
        raise ContractViolation(reason, **details)


def json_value(value):
    """Exact builtins only; do not invoke conversion hooks or mutate callers."""
    active = set()

    def visit(node, depth):
        need(depth <= MAX_DEPTH, 'limit_exceeded', limit='depth')
        kind = type(node)
        need(kind in (dict, list, str, int, float, bool, type(None)))
        if kind is str:
            need(not any(0xD800 <= ord(c) <= 0xDFFF for c in node))
        if kind is float:
            need(math.isfinite(node))
        if kind in (dict, list):
            need(id(node) not in active)
            active.add(id(node))
            if kind is dict:
                need(all(type(k) is str for k in node))
                for key, item in node.items():
                    visit(key, depth + 1)
                    visit(item, depth + 1)
            else:
                for item in node:
                    visit(item, depth + 1)
            active.remove(id(node))

    visit(value, 0)
    raw = json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(',', ':'), allow_nan=False).encode('utf-8')
    need(len(raw) <= MAX_BYTES, 'limit_exceeded', limit='bytes')
    return json.loads(raw)


def intent_digest(request):
    return hashlib.sha256(json.dumps(request, sort_keys=True, ensure_ascii=False,
                                     separators=(',', ':')).encode('utf-8')).hexdigest()


def decode_request(text):
    """Frozen wire examples keep duplicate keys visible before object admission."""
    def unique(pairs):
        result = {}
        for key, value in pairs:
            need(key not in result)
            result[key] = value
        return result
    try:
        value = json.loads(text, object_pairs_hook=unique)
    except (ValueError, TypeError) as error:
        if isinstance(error, ContractViolation):
            raise
        raise ContractViolation('invalid_request') from error
    return json_value(value)


def normalize(context, request):
    request = json_value(request)
    need(type(request) is dict and not set(request) - {
        'schema_version', 'request_id', 'operations', 'model_validation'})
    need(type(request.get('schema_version')) is int and request['schema_version'] == 1)
    key = request.get('request_id')
    need(type(key) is str and len(key) <= 128 and re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9._:-]*', key))
    operations = request.get('operations')
    need(type(operations) is list and bool(operations))
    need(len(operations) <= MAX_OPERATIONS, 'limit_exceeded', limit='operations')
    need(all(type(op) is dict for op in operations))
    creates, allocations = {}, {}
    # Allocation is a supplied native fact, never a second ID allocator.
    for op in operations:
        if op.get('kind') == 'create':
            ref = op.get('ref')
            need(type(ref) is str and re.fullmatch(r'[a-z][a-z0-9-]{0,63}', ref))
            need(ref not in creates, 'duplicate_ref')
            need(ref in context['allocations'], 'unresolved_reference', reference=ref)
            creates[ref] = op
            allocations[ref] = context['allocations'][ref]
            need(op.get('id') in (None, allocations[ref]))
    need(len(set(allocations.values())) == len(allocations), 'duplicate_ref')
    reference_count = 0
    known = set(context['tasks']) | set(allocations.values())

    def target(value, *, group=False):
        nonlocal reference_count
        reference_count += 1
        need(reference_count <= MAX_REFERENCES, 'limit_exceeded', limit='references')
        need(type(value) is str)
        if value.startswith('$'):
            need(value[1:] in creates, 'unresolved_reference', reference=value)
            return allocations[value[1:]]
        result = context['aliases'].get(value, value)
        need(result in known or group and result in context.get('gate_groups', []),
             'unknown_identity', target=value)
        return result

    def reference(value):
        need(type(value) is str)
        if ':' not in value:
            return target(value, group=True)
        parts = value.split(':')
        need(len(parts) == 3)
        kind, name, boundary = parts
        if kind == 'task':
            need(boundary == 'completion')
            return 'task:' + target(name) + ':completion'
        need(kind in ('sequence', 'milestone', 'release') and
             (boundary == 'acceptance' or kind == 'sequence' and boundary == 'implementation'))
        need(kind + ':' + name in context['entities'], 'unknown_identity', target=value)
        entity = context['entities'][kind + ':' + name]
        need(boundary != 'acceptance' or entity.get('gate') is not None, 'unknown_identity', target=value)
        return value

    def fields(data, *, create=False):
        need(type(data) is dict and not set(data) - FIELDS, 'unsupported_field')
        need(create or bool(data))
        for name, value in list(data.items()):
            if name in ('title', 'description'):
                need(type(value) is str and '\0' not in value)
                need(name != 'title' or bool(value.strip()))
            elif name == 'priority':
                need(type(value) is int and value >= 0)
            elif name in ('requires', 'after'):
                need(type(value) is list)
                data[name] = [reference(v) for v in value]
            elif name == 'parent':
                data[name] = None if value is None else target(value)
            elif name == 'unit':
                need(value is None or type(value) is str)
            elif name in ('labels', 'aliases'):
                need(type(value) is list and all(type(v) is str for v in value))
            elif name == 'model_override' and value is not None:
                need(type(value) is dict and set(value) == {'provider', 'spec'}, 'invalid_model')
                need(type(value['provider']) is str and re.fullmatch(r'[a-z][a-z0-9_-]{0,63}', value['provider']), 'invalid_model')
                need(type(value['spec']) is str and bool(value['spec'].strip()) and '\0' not in value['spec'] and
                     len(value['spec'].encode('utf-8')) <= 16_384, 'invalid_model')

    writes, pairs, supplied_actions, delivery = {}, [], dict.fromkeys(ACTIONS, []), False
    mutation_count = len(operations)

    def write(entity, name):
        need((entity, name) not in writes or writes[entity, name] == index,
             'duplicate_field', target=entity, field=name)
        writes[entity, name] = index

    for index, op in enumerate(operations):
        kind = op.get('kind')
        if kind == 'create':
            need(not set(op) - (FIELDS | {'kind', 'ref', 'id', 'in_milestone'}))
            need('title' in op)
            data = {k: v for k, v in op.items() if k in FIELDS}
            fields(data, create=True)
            op.update(data)
            # A create owns all fields of its new task, including omitted defaults.
            for name in FIELDS:
                write(allocations[op['ref']], name)
        elif kind == 'edit':
            need(set(op) == {'kind', 'target', 'changes'})
            need(not str(op['target']).startswith('$'), 'unsupported_combination')
            op['target'] = target(op['target'])
            need(op['target'] in context['tasks'], 'unsupported_combination')
            data = op['changes']
            fields(data)
            for name in data:
                write(op['target'], name)
        elif kind == 'sequence':
            need(set(op) == {'kind', 'operation', 'id', 'fields'})
            need(op['operation'] in ('add', 'edit', 'remove') and type(op['id']) is str and
                 re.fullmatch(r'[a-z][a-z0-9]*(?:-[a-z0-9]+)*', op['id']))
            data = op['fields']
            need(type(data) is dict and not set(data) - {'title', 'description', 'items'})
            need((not data if op['operation'] == 'remove' else bool(data)))
            need(op['operation'] != 'add' or {'title', 'items'} <= data.keys())
            for name, value in list(data.items()):
                need(type(value) is list if name == 'items' else type(value) is str)
                if name == 'items':
                    data[name] = [target(v) for v in value]
                write('sequence:' + op['id'], name)
            if op['operation'] == 'remove':
                for name in ('title', 'description', 'items'):
                    write('sequence:' + op['id'], name)
            continue
        elif kind == 'delivery':
            need(not delivery, 'unsupported_combination')
            delivery = True
            need(set(op) == {'kind', 'request'})
            raw = op['request']
            need(type(raw) is dict and not set(raw) - {
                'targets', 'source', 'destination', 'position', 'reason', 'actions', 'planning', 'delivery'})
            need({'targets', 'source', 'destination', 'position', 'delivery'} <= raw.keys())
            need(type(raw['targets']) is list and type(raw['source']) is dict)
            raw['targets'] = [target(v) for v in raw['targets']]
            need(len(set(raw['targets'])) == len(raw['targets']))
            sources = {}
            for value, source in raw['source'].items():
                ident = target(value)
                need(ident not in sources)
                need(source is None or type(source) is dict and set(source) == {'sequence', 'position'} and
                     type(source['sequence']) is str and type(source['position']) is int and source['position'] >= 0)
                sources[ident] = source
            raw['source'] = sources
            need(set(sources) == set(raw['targets']))
            need(raw['destination'] is None and raw['position'] is None or
                 type(raw['destination']) is str and type(raw['position']) is int and raw['position'] >= 0)
            need(type(raw['delivery']) is dict)
            body = raw['delivery']
            need(not set(body) - {'milestones', 'gates', 'convert_gates', 'obligations'})
            need(all(type(body.get(k, {})) is dict for k in ('milestones', 'gates')))
            need(all(type(body.get(k, [])) is list for k in ('convert_gates', 'obligations')))
            mutation_count += len(body.get('milestones', {})) + len(body.get('gates', {}))
            for name, value in body.get('milestones', {}).items():
                need(type(value) is dict and not set(value) - {'title', 'description', 'items', 'gate'})
                for field in value:
                    write('milestone:' + name, field)
                if 'items' in value:
                    need(type(value['items']) is list)
                    value['items'] = [target(v) for v in value['items']]
                if 'gate' in value:
                    value['gate'] = target(value['gate'])
            for gate, data in body.get('gates', {}).items():
                # Domain-supplied boundary binding, not graph expansion here.
                resolved = context['entities'][gate]['gate'] if ':' in gate and gate in context['entities'] else target(gate)
                need(type(data) is dict and not set(data) - {'requires', 'after'})
                for name, values in data.items():
                    write(resolved, name)
                    need(type(values) is list)
                    data[name] = [reference(v) for v in values]
            if 'convert_gates' in body:
                body['convert_gates'] = [target(v) for v in body['convert_gates']]
            for obligation in body.get('obligations', []):
                need(type(obligation) is dict and set(obligation) in (
                    {'gate', 'prerequisite', 'destination'}, {'gate', 'prerequisite', 'withdrawal'}))
                for name in ('gate', 'prerequisite'):
                    obligation[name] = target(obligation[name])
                if 'destination' in obligation:
                    destination = obligation['destination']
                    need(type(destination) is dict and set(destination) in ({'gate'}, {'milestone'}))
                    if 'gate' in destination:
                        destination['gate'] = target(destination['gate'])
                else:
                    withdrawal = obligation['withdrawal']
                    need(type(withdrawal) is dict and set(withdrawal) == {'reason', 'commitment'} and
                         type(withdrawal['commitment']) is bool and type(withdrawal['reason']) is str and
                         bool(withdrawal['reason'].strip()))
            if raw['destination'] is not None:
                write('sequence:' + raw['destination'], 'items')
            for source in raw['source'].values():
                if source is not None:
                    write('sequence:' + source['sequence'], 'items')
            actions = raw.get('actions', {})
            need(type(actions) is dict and not set(actions) - set(ACTIONS))
            supplied_actions = {}
            for name in ACTIONS:
                values = actions.get(name, [])
                need(type(values) is list)
                normalized = [target(v) for v in values]
                need(len(set(normalized)) == len(normalized))
                supplied_actions[name] = sorted(normalized)
            raw['actions'] = supplied_actions
            if supplied_actions['reopen']:
                need(type(raw.get('reason')) is str and bool(raw['reason'].strip()))
            planning = raw.get('planning')
            if planning is not None:
                need(type(planning) is dict and planning.get('disposition') in ('planned', 'unplanned', 'rejected'),
                     'unsupported_combination')
                need(set(planning) == {'targets', 'disposition', 'reason'} and type(planning['targets']) is list)
                need(type(planning.get('reason')) is str and bool(planning['reason'].strip()))
                planning['targets'] = [target(v) for v in planning['targets']]
                # 48.03: a companion commits off-plan work or withdraws planned work;
                # one that changes no disposition is a separate reason amendment.
                off_plan = set(context.get('off_plan', ()))
                promoting = planning['disposition'] == 'planned'
                need(all((t in off_plan) == promoting for t in planning['targets']), 'incompatible_actions')
                mutation_count += len(planning['targets'])
            continue
        else:
            raise ContractViolation('unsupported_operation', operation=index)
        if data.get('model_override') is not None:
            pairs.append(data['model_override'])
    need(mutation_count <= MAX_OPERATIONS, 'limit_exceeded', limit='mutations')
    need('model_validation' not in request or pairs and request['model_validation'] in ('auto', 'required', 'skip'), 'invalid_policy')
    return request, dict(created_ids=allocations, actions=supplied_actions, delivery=delivery, pairs=pairs)


def review(context, request, *, expected_revision, dry_run=True):
    """Classify a contract request without performing native work or any I/O."""
    context = json_value(context)
    need(type(dry_run) is bool)
    need(type(expected_revision) is str and re.fullmatch(r'[0-9a-f]{64}', expected_revision))
    need(context['root'] == context['captured_root'], 'root_mismatch')
    need(context['include_optional'] == context['captured_optional'], 'policy_mismatch')
    receipt = context.get('receipt')
    if type(request) is dict and receipt is not None and receipt['request_id'] == request.get('request_id'):
        # Retained native allocation is authoritative for exact replay. Today's
        # next automatic-ID candidate is not the historical task identity.
        context['allocations'].update(receipt.get('created_ids', {}))
    normalized, metadata = normalize(context, request)
    key = normalized['request_id']
    if receipt is not None and receipt['request_id'] == key:
        original, _ = normalize(context, receipt['request'])
        need(intent_digest(original) == intent_digest(normalized), 'request_id_conflict')
        need(context['postconditions_current'], 'stale_retry')
        need(not context['pending'] or context['pending'] == key, 'recovery_pending')
        need(not context['pending'] or not dry_run, 'recovery_pending')
        return dict(route='recover' if context['pending'] else 'retry', can_apply=True,
                    already_applied=not bool(context['pending']), created_ids=metadata['created_ids'],
                    provider_work=False, reserve_key=False)
    need(not context['pending'], 'recovery_pending')
    need(expected_revision == context['revision'], 'stale_revision')
    need(context['graph_valid'], 'dependency_cycle')
    required = {k: sorted(context['required_actions'].get(k, [])) for k in ACTIONS}
    missing = {k: sorted(set(required[k]) - set(metadata['actions'][k])) for k in ACTIONS}
    unexpected = {k: sorted(set(metadata['actions'][k]) - set(required[k])) for k in ACTIONS}
    can_apply = not any(missing.values()) and not any(unexpected.values())
    need(can_apply or dry_run, 'reconciliation_required', required=required, missing=missing, unexpected=unexpected)
    policy = normalized.get('model_validation', context['policy'])
    provider_work = bool(metadata['pairs']) and policy != 'skip'
    warning = False
    if provider_work:
        status, reason = context['model_status'], context['model_reason']
        warning = status == 'unvalidated' and reason in ('provider_missing', 'provider_disabled', 'provider_untrusted')
        need(status == 'valid' or policy == 'auto' and warning, 'model_validation_failed')
        need(context['validation_current'], 'validation_changed')
    return dict(route='new' if context['changed'] else 'noop', can_apply=can_apply,
                already_applied=False, created_ids=metadata['created_ids'],
                required_actions=required, missing_actions=missing, unexpected_actions=unexpected,
                provider_work=provider_work, warning=warning, reserve_key=False)
