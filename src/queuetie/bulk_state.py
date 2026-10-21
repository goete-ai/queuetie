"""Schema-3 pending_transfer and retained bulk attachment validation.

A pending receipt's attachment (version 1) keeps the full submitted request,
which recovery reproduces. Once its transfer is settled the attachment keeps
version 2 instead (43.08): the digests retry needs (`intent`, and
`request_sha256` of the exact submitted request), its key and schema version, a
summary (operation counts by kind, edited targets as written, sequence
operations as [name, operation], delivery positions) and the captured allocation, aliases, root, policy, day and
revisions. The submitted field values and create definitions are not retained;
their effect is in the catalogue and its history.
"""
from copy import deepcopy
from datetime import date
from pathlib import Path
import re

from .bulk_requests import admit
from .catalogue import ID
from .errors import require
from .identities import TOKEN

FIELDS = {'version','request','intent','created_ids','aliases','root','include_optional','today',
          'snapshot_revision','validation'}
SETTLED_FIELDS = (FIELDS - {'request'}) | {'request_sha256','request_id','schema_version','summary'}


def validate(bulk):
    version = bulk.get('version') if type(bulk) is dict else None
    require(type(version) is int and version in (1, 2) and set(bulk) == (FIELDS if version == 1 else SETTLED_FIELDS),
            'invalid native bulk attachment')
    for key in ('intent','snapshot_revision','validation', *(('request_sha256',) if version == 2 else ())):
        require(key == 'validation' and bulk[key] is None or
                type(bulk[key]) is str and re.fullmatch(r'[0-9a-f]{64}', bulk[key]), 'invalid bulk digest')
    if version == 1:
        require(admit(bulk['request']) == bulk['request'], 'invalid retained bulk request')
        creates = {r['ref'] for r in bulk['request']['operations'] if r['kind'] == 'create'}
    else:
        summary = bulk['summary']
        require(type(bulk['request_id']) is str and bool(bulk['request_id']) and type(bulk['schema_version']) is int and
                type(summary) is dict and set(summary) == {'counts','edited','sequences','delivery'},
                'invalid settled bulk summary')
        counts = summary['counts']
        require(type(counts) is dict and all(type(k) is str and k and type(n) is int and n > 0 for k, n in counts.items()),
                'invalid settled bulk counts')
        require(type(summary['sequences']) is list and len(summary['sequences']) == counts.get('sequence', 0) and
                all(type(row) is list and len(row) == 2 and all(type(v) is str for v in row) for row in summary['sequences']),
                'invalid settled bulk sequence operations')
        total = sum(counts.values())
        require(type(summary['edited']) is list and all(type(t) is str for t in summary['edited']) and
                len(summary['edited']) == counts.get('edit', 0), 'invalid settled bulk edit targets')
        positions = summary['delivery']
        require(type(positions) is list and all(type(i) is int for i in positions) and positions == sorted(set(positions)) and
                all(0 <= i < total for i in positions) and len(positions) == counts.get('delivery', 0),
                'invalid settled bulk delivery positions')
        creates = set(bulk['created_ids'])
        require(len(creates) == counts.get('create', 0), 'invalid retained bulk allocation')
    ids = bulk['created_ids']
    require(type(ids) is dict and set(ids) == creates and
            all(type(i) is str and re.fullmatch(ID,i) for i in ids.values()) and len(set(ids.values())) == len(ids),
            'invalid retained bulk allocation')
    require(type(bulk['aliases']) is dict and all(type(k) is str and re.fullmatch(TOKEN,k) and
            type(v) is str and re.fullmatch(ID,v) for k,v in bulk['aliases'].items()), 'invalid captured bulk aliases')
    require(type(bulk['root']) is str and Path(bulk['root']).is_absolute() and type(bulk['include_optional']) is bool,
            'invalid bulk root or policy')
    require(type(bulk['today']) is str and re.fullmatch(r'[0-9]{4}-[0-9]{2}-[0-9]{2}',bulk['today']), 'invalid bulk day')
    try: date.fromisoformat(bulk['today'])
    except ValueError: require(False, 'invalid bulk day')


def _key_and_delivery(bulk):
    if bulk['version'] == 1:
        return bulk['request']['request_id'], any(r['kind'] == 'delivery' for r in bulk['request']['operations'])
    return bulk['request_id'], bool(bulk['summary']['delivery'])


def _check_event(event):
    key, delivery = _key_and_delivery(event['bulk'])
    require(event['request_id'] == key, 'invalid bulk subjects or key')
    require(bool(event['request']) == delivery, 'bulk native projection differs from intent')
    return delivery


def validate_event(event, known):
    bulk = event['bulk']
    validate(bulk)
    require(set(bulk['created_ids'].values()) <= set(known), 'invalid bulk subjects or key')
    delivery = _check_event(event)
    if not delivery:
        require(event['request'] == {} and event['sequences'] == {} and event['memberships'] == {} and
                'composition' not in event, 'ordinary bulk has unexpected delivery evidence')


def summarize(bulk):
    """The settled (version 2) form of a validated version-1 attachment."""
    from .claim_state import hash_data
    request = bulk['request']
    operations = request['operations']
    counts = {}
    for row in operations:
        counts[row['kind']] = counts.get(row['kind'], 0) + 1
    settled = {key: deepcopy(value) for key, value in bulk.items() if key != 'request'}
    settled.update(version=2, request_sha256=hash_data(request), request_id=request['request_id'],
                   schema_version=request['schema_version'],
                   summary=dict(counts=counts,
                                edited=[row['target'] for row in operations if row['kind'] == 'edit'],
                                sequences=[[row['id'], row['operation']] for row in operations if row['kind'] == 'sequence'],
                                delivery=[i for i, row in enumerate(operations) if row['kind'] == 'delivery']))
    return settled


def settle(state):
    """Keep only the version-2 form of settled transfers' bulk attachments (43.08).

    Each version-1 attachment's request-dependent checks run first, so a
    corrupt one is still refused. Events are replaced, never changed in place:
    callers may hold the original event (recovery compares it exactly).
    Pending receipts keep their full request until recovery settles them.
    """
    transfers = state.get('sequence_transfers') if isinstance(state, dict) else None
    if not isinstance(transfers, list):
        return
    for index, event in enumerate(transfers):
        bulk = event.get('bulk') if isinstance(event, dict) else None
        if not (isinstance(bulk, dict) and bulk.get('version') == 1):
            continue
        validate(bulk)
        _check_event(event)
        transfers[index] = {**event, 'bulk': summarize(bulk)}
