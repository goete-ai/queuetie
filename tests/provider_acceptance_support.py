"""Data-only cross-provider acceptance index; never a core grammar registry.

Expected results are read from the independently maintained literal conformance
JSON. This module neither imports a provider nor generates expected descriptions.
"""
from collections import Counter
import hashlib
import json
from pathlib import Path, PurePosixPath

from queuetie.provider_conformance import read_suite


ROOT = Path(__file__).resolve().parents[1]
MANIFEST = 'tests/fixtures/provider_acceptance/manifest.json'
FIRST_PARTY = ('codex', 'claude', 'grok', 'kimi', 'deepseek')
THIRD_PARTY = ('demo_tokens', 'demo_json')
PROVIDERS = (*FIRST_PARTY, *THIRD_PARTY)
FACETS = ('versioned_descriptions', 'diagnostics', 'known_models', 'unknown_models',
          'aliases', 'omitted_and_default_controls', 'invalid_combinations')


def canonical(value):
    """Preserve JSON types, exact strings, list order and all description fields."""
    return json.dumps(value, ensure_ascii=True, allow_nan=False, sort_keys=True,
                      separators=(',', ':'))


def _unique(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError('duplicate acceptance key: ' + key)
        result[key] = value
    return result


def read_json(path):
    return json.loads(Path(path).read_text(encoding='utf-8'), object_pairs_hook=_unique)


def _require(condition, message):
    if not condition:
        raise ValueError(message)


def _path(root, name):
    _require(type(name) is str and bool(name), 'acceptance path must be a string')
    relative = PurePosixPath(name)
    _require(not relative.is_absolute() and '..' not in relative.parts
             and relative.as_posix() == name, 'acceptance path must be relative and normalized')
    path = root / name
    _require(path.is_file() and root in path.resolve().parents, 'acceptance input is missing or outside source')
    return path


def load_corpus(*, root=ROOT, document=None):
    """Validate complete membership/coverage before returning any runnable cases."""
    root = Path(root).resolve()
    document = read_json(root / MANIFEST) if document is None else document
    _require(type(document) is dict and set(document) == {'schema_version', 'scope', 'providers'},
             'acceptance manifest fields')
    _require(type(document['schema_version']) is int and document['schema_version'] == 1,
             'unsupported acceptance manifest version')
    _require(document['scope'] == 'frozen-offline-provider-interpretation', 'acceptance scope')
    entries = document['providers']
    _require(type(entries) is list and len(entries) == len(PROVIDERS), 'complete provider membership required')
    rows = {}
    grammars = set()
    for entry in entries:
        _require(type(entry) is dict and set(entry) == {
            'id', 'kind', 'grammar', 'identity', 'direct_corpus', 'conformance_index',
            'description_schema', 'suites', 'counts', 'coverage'}, 'acceptance provider fields')
        provider = entry['id']
        _require(provider in PROVIDERS and provider not in rows, 'duplicate or unknown acceptance provider')
        first_party = provider in FIRST_PARTY
        _require(entry['kind'] == ('first_party' if first_party else 'third_party'), 'provider kind')
        _require(type(entry['grammar']) is str and bool(entry['grammar']), 'grammar identity')
        if not first_party:
            _require(entry['grammar'] not in grammars, 'third-party grammars must be distinct')
            grammars.add(entry['grammar'])
        paths = entry['suites']
        _require(type(paths) is list and bool(paths) and len(set(paths)) == len(paths), 'conformance suite paths')
        suites = {name: read_suite(_path(root, name)) for name in paths}
        wire_cases = {}
        for name, suite in suites.items():
            value = suite.to_dict()
            _require(value['provider'] == provider
                     and canonical(value['identity']) == canonical(entry['identity']),
                     'provider version identity differs from literal conformance corpus')
            for case in value['cases']:
                wire_cases[(name, case['id'])] = case
        files = set(paths)
        if first_party:
            direct_path = _path(root, entry['direct_corpus'])
            direct = read_json(direct_path)
            original = {case['id']: case for case in direct['cases']}
            _require(len(original) == len(direct['cases']), 'duplicate direct case')
            index = read_json(_path(root, entry['conformance_index']))
            mapping = index['mapped']
            direct_only = index['direct_only']
            unmapped_ids = [case.get('id', case.get('fixture_id')) for case in direct_only]
            all_ids = [case['fixture_id'] for case in mapping] + unmapped_ids
            _require(Counter(all_ids) == Counter(original.keys()), 'incomplete direct/conformance partition')
            _require(all(type(case['reason']) is str and case['reason'] for case in direct_only),
                     'direct-only boundary reason required')
            cases = {}
            mapped_wire = []
            for link in mapping:
                name = (PurePosixPath(entry['conformance_index']).parent / link['suite']).as_posix()
                key = (name, link['case_id'])
                _require(key in wire_cases, 'missing indexed conformance case')
                case = wire_cases[key]
                source = original[link['fixture_id']]
                _require(canonical(case['spec']) == canonical(source['raw_spec'])
                         and canonical(case['config']) == canonical(source['config']), 'indexed raw input changed')
                cases[link['fixture_id']] = case
                mapped_wire.append(key)
            _require(Counter(mapped_wire) == Counter(wire_cases.keys()), 'unindexed or repeated conformance case')
            schema = read_json(_path(root, entry['description_schema']))
            _require(schema['properties']['schema']['const'] == entry['identity']['description_schema']
                     and direct['description_schema'] == entry['identity']['description_schema'],
                     'description schema is not the pinned provider version')
            files.update((entry['direct_corpus'], entry['conformance_index'], entry['description_schema']))
            counts = {'direct': len(original), 'worker': len(cases), 'direct_only': len(direct_only)}
        else:
            _require(entry['direct_corpus'] is None and entry['conformance_index'] is None
                     and entry['description_schema'] is None, 'examples have provider-owned description shapes')
            cases = {case['id']: case for case in wire_cases.values()}
            _require(len(cases) == len(wire_cases), 'duplicate example case')
            counts = {'direct': len(cases), 'worker': len(cases), 'direct_only': 0}
        _require(canonical(entry['counts']) == canonical(counts), 'acceptance case counts changed')
        coverage = entry['coverage']
        _require(type(coverage) is dict and set(coverage) == set(FACETS), 'incomplete acceptance facets')
        for facet, evidence in coverage.items():
            _require(type(evidence) is dict and set(evidence) == {'case_ids', 'interpretation'},
                     'acceptance facet fields')
            ids = evidence['case_ids']
            _require(type(ids) is list and bool(ids) and len(set(ids)) == len(ids)
                     and all(case_id in cases for case_id in ids), 'facet lacks runnable literal cases: ' + facet)
            _require(type(evidence['interpretation']) is str and bool(evidence['interpretation'].strip()),
                     'facet interpretation boundary required')
        fingerprint = hashlib.sha256(canonical(entry).encode('ascii'))
        for name in sorted(files):
            fingerprint.update(name.encode('utf-8') + b'\0')
            fingerprint.update(hashlib.sha256((root/name).read_bytes()).digest())
        rows[provider] = {'entry': entry, 'suites': suites, 'cases': cases, 'counts': counts,
                          'fingerprint': fingerprint.hexdigest()}
    _require(set(rows) == set(PROVIDERS), 'complete first-party and third-party membership required')
    return rows
