#!/usr/bin/env python3
"""Build a complete reproducible source ZIP, including tests and self-tracking files."""
from __future__ import annotations

import argparse
import ast
import json
import os
from pathlib import Path, PurePosixPath
import re
import stat
import sys
import tempfile
import tomllib
import zipfile

from release_support import digest, manifest, unique_object

ROOT = Path(__file__).resolve().parents[1]
MANIFEST_NAME = 'BUNDLE-MANIFEST.json'
BUNDLED_PROVIDERS = ('codex', 'claude', 'grok', 'kimi', 'deepseek')
PROVIDER_DIRECTORY = 'src/queuetie/provider_plugins/'
PROVIDER_RESOURCES = ('capabilities.json', 'description-schema.json', 'sources.json')
PROVIDER_REQUIRED = frozenset({PROVIDER_DIRECTORY + '__init__.py'} | {
    PROVIDER_DIRECTORY + name
    for provider in BUNDLED_PROVIDERS
    for name in (provider + '.py', provider + '.provider.json',
                 *(provider + '_data/' + resource for resource in PROVIDER_RESOURCES))
})
REQUIRED = frozenset({'pyproject.toml', 'README.md', 'requirements.txt', 'requirements-dev.txt',
                      'MANIFEST.in', 'queuetie', 'scripts/bootstrap.py', 'scripts/test.py',
                      'src/queuetie/__init__.py', 'src/queuetie/cli.py', 'tests/test_workflow.py',
                      'TASKS.md', 'TODO.md', 'DONE.md', 'task-state.json', 'task-policy.json',
                      'queuetie.toml'}) | PROVIDER_REQUIRED


def _provider_json(root, relative, *, maximum=1024 * 1024):
    """Read build metadata without importing provider modules or their package."""
    def nonfinite(value):
        raise ValueError('non-finite JSON constant: ' + value)

    try:
        data = (root / relative).read_bytes()
        if len(data) > maximum:
            raise ValueError('JSON document exceeds its size limit')
        value = json.loads(data.decode('utf-8'), object_pairs_hook=unique_object,
                           parse_constant=nonfinite)
        if type(value) is not dict:
            raise ValueError('expected a JSON object')
        return value
    except (OSError, UnicodeError, ValueError, RecursionError) as error:
        raise ValueError(f'invalid first-party provider metadata {relative}: {error}') from error


def _provider_file(name):
    if (type(name) is not str or not name or len(name) > 1024
            or '\\' in name or ':' in name
            or any(ord(c) < 32 or 0xd800 <= ord(c) <= 0xdfff for c in name)):
        raise ValueError(f'unsafe declared provider file: {name!r}')
    path = PurePosixPath(name)
    if (path.is_absolute() or str(path) != name or '..' in path.parts
            or any(part in {'', '.', '.git', '__pycache__'} for part in name.split('/'))
            or path.suffix in {'.pyc', '.pyo', '.so', '.pyd', '.dylib'}):
        raise ValueError(f'unsafe declared provider file: {name!r}')
    return PROVIDER_DIRECTORY + name


def verify_provider_inputs(root, inputs):
    """Require the complete first-party set and every declared interpretation input.

    This is a source completeness check, not provider execution or a grammar
    audit. Revisions are read from the delivered data, never frozen as hashes in
    the builder. The distribution qualification exercises their actual loaders.
    """
    for provider in BUNDLED_PROVIDERS:
        declaration_path = PROVIDER_DIRECTORY + provider + '.provider.json'
        declaration = _provider_json(root, declaration_path, maximum=65536)
        if (set(declaration) != {'schema_version', 'files'}
                or type(declaration['schema_version']) is not int
                or declaration['schema_version'] != 1
                or type(declaration['files']) is not list
                or not 1 <= len(declaration['files']) <= 128):
            raise ValueError(f'invalid first-party provider declaration: {declaration_path}')
        declared = [_provider_file(name) for name in declaration['files']]
        if len(declared) != len(set(declared)):
            raise ValueError(f'duplicate declared provider files: {declaration_path}')
        required_data = {PROVIDER_DIRECTORY + provider + '_data/' + resource
                         for resource in PROVIDER_RESOURCES}
        omitted = required_data - set(declared)
        if omitted:
            raise ValueError(f'provider {provider} declaration omits revisioned resources: {sorted(omitted)}')
        missing = set(declared) - inputs.keys()
        if missing:
            raise ValueError(f'provider {provider} declares missing source inputs: {sorted(missing)}')
        data_root = PROVIDER_DIRECTORY + provider + '_data/'
        capabilities = _provider_json(root, data_root + 'capabilities.json')
        sources = _provider_json(root, data_root + 'sources.json')
        schema = _provider_json(root, data_root + 'description-schema.json')
        revision = capabilities.get('revision')
        if (type(revision) is not str or not revision.strip()
                or sources.get('review_revision') != revision):
            raise ValueError(f'provider {provider} capability and source review revisions must match')
        if type(schema.get('$id')) is not str or not schema['$id'].strip():
            raise ValueError(f'provider {provider} description schema needs a versioned identity')


def version_of(root):
    version = tomllib.loads((root / 'pyproject.toml').read_text(encoding='utf-8'))['project']['version']
    if not isinstance(version, str) or not re.fullmatch(r'[0-9]+\.[0-9]+\.[0-9]+', version):
        raise ValueError('source bundle requires an explicit numeric major.minor.patch version')
    tree = ast.parse((root / 'src/queuetie/__init__.py').read_text(encoding='utf-8'))
    declared = [ast.literal_eval(node.value) for node in tree.body if isinstance(node, ast.Assign)
                and any(isinstance(t, ast.Name) and t.id == '__version__' for t in node.targets)]
    if declared != [version]:
        raise ValueError('pyproject and runtime versions do not match')
    return version


def zip_entry(name, mode):
    # Fixed timestamp/order and explicit permissions make identical inputs yield
    # identical bytes on the same compressor; no fake source commit/time is added.
    info = zipfile.ZipInfo(name, date_time=(1980, 1, 1, 0, 0, 0))
    info.create_system = 3
    info.external_attr = (stat.S_IFREG | mode) << 16
    info.compress_type = zipfile.ZIP_DEFLATED
    return info


def build(root, destination):
    root, destination = Path(root).resolve(), Path(destination).resolve()
    if destination == root or root in destination.parents:
        raise ValueError('write the bundle outside the source tree')
    if destination.suffix != '.zip':
        raise ValueError('bundle output must have the .zip extension')
    checksum = destination.with_suffix('.zip.sha256')
    if destination.exists() or checksum.exists():
        raise FileExistsError('refusing to overwrite existing release output')
    inputs = manifest(root, evidence=True)
    missing = REQUIRED - inputs.keys()
    if missing:
        raise ValueError(f'incomplete source tree; missing {sorted(missing)}')
    if inputs['queuetie']['mode'] & 0o111 != 0o111:
        raise ValueError('the source wrapper must be executable')
    verify_provider_inputs(root, inputs)
    version = version_of(root)
    prefix = 'queuetie-' + version
    index = dict(schema=1, project='queuetie', version=version, files=inputs)
    destination.parent.mkdir(parents=True, exist_ok=True)
    fd, temporary = tempfile.mkstemp(prefix='.' + destination.name + '-', dir=destination.parent)
    os.close(fd)
    try:
        with zipfile.ZipFile(temporary, 'w', compression=zipfile.ZIP_DEFLATED, compresslevel=9) as archive:
            for name, entry in inputs.items():
                data = (root / name).read_bytes()
                if digest(data) != entry['sha256']:
                    raise ValueError(f'source changed during packaging: {name}')
                archive.writestr(zip_entry(prefix + '/' + name, entry['mode']), data, compresslevel=9)
            archive.writestr(zip_entry(prefix + '/' + MANIFEST_NAME, 0o644),
                             json.dumps(index, ensure_ascii=False, indent=2, sort_keys=True) + '\n', compresslevel=9)
        if inputs != manifest(root, evidence=True):
            raise ValueError('source changed during packaging; final output was not published')
        # link is an atomic no-clobber publication on the same filesystem. Another
        # builder cannot replace an already published bundle between our checks.
        os.link(temporary, destination)
    finally:
        if os.path.exists(temporary):
            os.unlink(temporary)
    sha = digest(destination.read_bytes())
    with checksum.open('x', encoding='utf-8') as stream:
        stream.write(sha + '  ' + destination.name + '\n')
    return dict(archive=str(destination), version=version, sha256=sha,
                input_files=len(inputs), bytes=destination.stat().st_size)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args(argv)
    try:
        result = build(ROOT, args.output)
    except (OSError, ValueError, KeyError) as error:
        print(f'build_bundle: {error}', file=sys.stderr)
        return 2
    print(json.dumps(result, indent=2))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
