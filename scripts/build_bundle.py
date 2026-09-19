#!/usr/bin/env python3
"""Build a complete reproducible source ZIP, including tests and self-tracking files."""
from __future__ import annotations

import argparse
import ast
import json
import os
from pathlib import Path
import re
import stat
import sys
import tempfile
import tomllib
import zipfile

from release_support import digest, manifest

ROOT = Path(__file__).resolve().parents[1]
MANIFEST_NAME = 'BUNDLE-MANIFEST.json'
REQUIRED = frozenset({'pyproject.toml', 'README.md', 'requirements.txt', 'requirements-dev.txt',
                      'MANIFEST.in', 'queuetie', 'scripts/bootstrap.py', 'scripts/test.py',
                      'src/queuetie/__init__.py', 'src/queuetie/cli.py', 'tests/test_workflow.py',
                      'TASKS.md', 'TODO.md', 'DONE.md', 'task-state.json', 'task-policy.json',
                      'queuetie.toml'})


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
