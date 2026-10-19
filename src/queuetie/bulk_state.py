"""Schema-3 pending_transfer and retained bulk attachment validation."""
from datetime import date
from pathlib import Path
import re

from .bulk_requests import admit
from .catalogue import ID
from .errors import require
from .identities import TOKEN

FIELDS = {'version','request','intent','created_ids','aliases','root','include_optional','today',
          'snapshot_revision','validation'}


def validate(bulk):
    require(type(bulk) is dict and set(bulk) == FIELDS and type(bulk['version']) is int and bulk['version'] == 1,
            'invalid native bulk attachment')
    require(admit(bulk['request']) == bulk['request'], 'invalid retained bulk request')
    for key in ('intent','snapshot_revision','validation'):
        require(key == 'validation' and bulk[key] is None or
                type(bulk[key]) is str and re.fullmatch(r'[0-9a-f]{64}', bulk[key]), 'invalid bulk digest')
    creates = {r['ref'] for r in bulk['request']['operations'] if r['kind'] == 'create'}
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


def validate_event(event, known):
    bulk = event['bulk']
    validate(bulk)
    require(set(bulk['created_ids'].values()) <= set(known) and
            event['request_id'] == bulk['request']['request_id'], 'invalid bulk subjects or key')
    delivery = next((r for r in bulk['request']['operations'] if r['kind'] == 'delivery'), None)
    require(bool(event['request']) == (delivery is not None), 'bulk native projection differs from intent')
    if delivery is None:
        require(event['request'] == {} and event['sequences'] == {} and event['memberships'] == {} and
                'composition' not in event, 'ordinary bulk has unexpected delivery evidence')
