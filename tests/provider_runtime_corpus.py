"""Data-only hostile corpus and strict evidence checks for runtime qualification.

This is developer/test code, not a runtime provider loader. Fault expectations are
not conformance expectations: accepting a crash as an expected *test* result does
not label the plugin valid or conformant.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

CORPUS = Path(__file__).resolve().parent/'fixtures/provider_runtime'
# This independent inventory prevents a missing/duplicated fixture from shrinking
# the acceptance matrix while still claiming a complete pass.
FAULTS = ('absent', 'untrusted', 'disabled', 'healthy', 'noise', 'syntax_error',
          'import_error', 'missing_dependency', 'missing_export', 'bad_signature',
          'bad_identity', 'bad_api', 'exception', 'reject_spec', 'reject_config',
          'wrong_result', 'nonfinite', 'cycle', 'deep', 'oversize', 'import_hang',
          'parse_hang', 'exit_parse', 'flood_stdout', 'flood_stderr', 'cancel_parse')


def unique(pairs):
    data = {}
    for k, v in pairs:
        if k in data:
            raise ValueError('duplicate qualification field')
        data[k] = v
    return data


def load_corpus(root=CORPUS):
    root = Path(root)
    data = json.loads((root/'matrix.json').read_text(encoding='utf-8'), object_pairs_hook=unique)
    if (type(data) is not dict or set(data) != {'schema_version', 'spec', 'cases'}
            or type(data['schema_version']) is not int or data['schema_version'] != 1
            or type(data['spec']) is not str or not data['spec']
            or type(data['cases']) is not list
            or [r.get('id') for r in data['cases'] if type(r) is dict] != list(FAULTS)):
        raise ValueError('incomplete or malformed runtime corpus')
    for row in data['cases']:
        if (set(row) != {'id', 'provider', 'expected_status', 'expected_reason', 'expected_workers'}
                or row['provider'] != 'qt1408_'+row['id']
                or type(row['expected_workers']) is not int
                or row['expected_workers'] != (0 if row['id'] in FAULTS[:3] else 1)):
            raise ValueError('invalid runtime case')
        allowed = {'valid': {None}, 'invalid': {'invalid_model_spec'},
                   'unvalidated': {'provider_missing','provider_disabled','provider_untrusted'},
                   'plugin_error': {'import_failed','missing_dependency','invalid_plugin_interface',
                       'provider_identity_mismatch','unsupported_api_version','plugin_exception',
                       'invalid_provider_config','invalid_plugin_result','worker_timeout',
                       'worker_terminated','worker_output_limit','worker_cancelled'}}
        if (row['expected_status'] not in allowed
                or row['expected_reason'] not in allowed[row['expected_status']]):
            raise ValueError('invalid expected fault outcome')
    return data


def render(row, root=CORPUS):
    if row['id'] == 'absent':
        return None
    if row['id'] == 'syntax_error':
        return b'this is deliberately invalid Python !!!\n'
    text = (Path(root)/'hostile.py').read_text(encoding='utf-8')
    if text.count("'__ACTION__'") != 1 or text.count("'__PROVIDER__'") != 1:
        raise ValueError('invalid hostile fixture template')
    return text.replace("'__ACTION__'", repr(row['id'])).replace("'__PROVIDER__'", repr(row['provider'])).encode('utf-8')


def corpus_fingerprint(root=CORPUS):
    return {name: hashlib.sha256((Path(root)/name).read_bytes()).hexdigest()
            for name in ('matrix.json', 'hostile.py')}


def validate_matrix(report, corpus=None):
    """Recheck outcomes, exact requests, per-call work and teardown, not pass flags."""
    corpus = load_corpus() if corpus is None else corpus
    try:
        if (type(report) is not dict or report.get('passed') is not True
                or report['schema_version'] != 1 or report['corpus'] != corpus_fingerprint()
                or report['fixtures_unchanged'] is not True or report['tracker_unchanged'] is not True
                or type(report['pid']) is not int or not report['origin'] or not report['interpreter']
                or [r['id'] for r in report['cases']] != list(FAULTS)):
            return False
        for expected, row in zip(corpus['cases'], report['cases']):
            data = row['result']; result = data['model_resolution']
            if (data['model_override'] != {'provider': expected['provider'], 'spec': corpus['spec']}
                    or result['status'] != expected['expected_status'] or result['reason'] != expected['expected_reason']
                    or row['calls'] != {'discover': 1, 'workers': expected['expected_workers']}
                    or row['healthy_after']['model_resolution']['status'] != 'valid'
                    or row['healthy_after']['model_override'] != {'provider':'qt1408_healthy','spec':corpus['spec']}
                    or row['healthy_calls'] != {'discover':1,'workers':1}):
                return False
            if result['status'] != 'valid' and result['description'] is not None:
                return False
            if result['status'] == 'valid' and result['description'] != {'raw': corpus['spec']}:
                return False
            for worker in row['workers']:
                if (type(worker['pid']) is not int or worker['leader_reaped'] is not True
                        or worker['direct_child_already_reaped'] is not True or worker['cleanup_errors']
                        or worker['stdout_bytes'] > worker['capture_limit'] or worker['stderr_bytes'] > worker['capture_limit']):
                    return False
            if len(row['workers']) != expected['expected_workers'] + 1:
                return False
        all_workers = report['all_worker_observations']
        if len(all_workers) != sum(r['expected_workers'] for r in corpus['cases']) + len(FAULTS) + 3:
            return False
        for worker in all_workers:
            if (worker['leader_reaped'] is not True or worker['direct_child_already_reaped'] is not True
                    or worker['cleanup_errors'] or worker['stdout_bytes'] > worker['capture_limit']
                    or worker['stderr_bytes'] > worker['capture_limit']):
                return False
        work = report['bounded_work']
        if (work['requests'] != 64 or work['workers'] != 1 or work['discoveries'] != 128
                or work['hits'] != 63 or work['retained_entries'] != 1
                or work['retained_bytes'] > work['byte_limit'] or work['detached'] is not True
                or work['failed_retries_workers'] != 2 or work['closed_entries'] != 0):
            return False
        if report['fast_paths'] != {'requests': 30, 'discoveries': 0, 'workers': 0}:
            return False
        if report['fd_observation']['available'] and report['fd_observation']['after'] > report['fd_observation']['before']:
            return False
        return True
    except (KeyError, TypeError, ValueError, AttributeError):
        return False
