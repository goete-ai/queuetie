"""Immutable, bounded snapshots of explicitly declared provider code and data.

No import, dependency resolver, manifest execution, trust grant or network access
occurs here. Filesystem Python providers can pin local pure-Python dependencies;
installed registrations additionally pin their observed distribution metadata.
The running Python/stdlib and queuetie installation are the trusted runtime, not
included in these content fingerprints. Native/ZIP dependency execution is not
silently enabled by an approval of one Python source file.
"""
from __future__ import annotations

from dataclasses import dataclass, field
import hashlib
import json
import os
from pathlib import Path
import sys
import unicodedata

from ._provider_fs import (ProviderTrustError, absolute_path, relative_path,
    open_directory, verify_directory, directory_identity, generation, read_relative)
from .provider_registry import RegistryCandidate

ARTIFACT_MAX_FILES = 256
ARTIFACT_FILE_MAX_BYTES = 1_048_576
ARTIFACT_MAX_BYTES = 8_388_608
_LOADER = '_queuetie_capture_loader.py'


def _encode(value: object) -> bytes:
    return json.dumps(value, ensure_ascii=True, sort_keys=True, allow_nan=False,
                      separators=(',', ':')).encode('ascii')


def _hash(value: bytes) -> str:
    return hashlib.sha256(value).hexdigest()


@dataclass(frozen=True, slots=True)
class ArtifactFile:
    path: str
    content: bytes = field(repr=False)
    mode: int

    def as_dict(self) -> dict:
        return dict(path=self.path, sha256=_hash(self.content), size=len(self.content), mode=self.mode)


@dataclass(frozen=True, slots=True)
class ProviderArtifact:
    """A reviewed snapshot, not permission. Reports contain hashes, never source."""

    candidate: RegistryCandidate
    root: str
    project_root: str | None
    entry_file: str
    object_target: str | None
    files: tuple[ArtifactFile, ...]
    _manifest: bytes = field(repr=False)

    @property
    def fingerprint(self) -> str:
        return _hash(self._manifest)

    def as_dict(self) -> dict:
        return dict(fingerprint=self.fingerprint, manifest=json.loads(self._manifest))

    def file_bytes(self, relative: str) -> bytes:
        for item in self.files:
            if item.path == relative:
                return item.content
        raise ProviderTrustError('undeclared_file')

    def verify_integrity(self) -> None:
        validate_artifact_manifest(json.loads(self._manifest))
        data = json.loads(self._manifest)
        if (type(self.files) is not tuple or any(type(f) is not ArtifactFile or type(f.content) is not bytes for f in self.files)
                or data['files'] != [f.as_dict() for f in self.files]
                or data['root'] != self.root or data['project_root'] != self.project_root
                or data['entry_file'] != self.entry_file or data['object_target'] != self.object_target
                or data['candidate_id'] != self.candidate.candidate_id
                or data['provider'] != self.candidate.provider_id or data['source'] != self.candidate.source):
            raise ProviderTrustError('artifact_integrity_failed')

    def verify_current(self) -> None:
        self.verify_integrity()
        other = capture_provider_artifact(self.candidate,
            declared_files=tuple(f.path for f in self.files), project_root=self.project_root)
        if self.fingerprint != other.fingerprint:
            raise ProviderTrustError('artifact_changed')


def _files(value) -> tuple[str, ...]:
    if type(value) not in (tuple, list) or len(value) > ARTIFACT_MAX_FILES:
        raise ProviderTrustError('invalid_declarations')
    names = tuple(relative_path(v) for v in value)
    if len(set(names)) != len(names):
        raise ProviderTrustError('duplicate_declaration')
    for name in names:
        parts = Path(name).parts
        # No import-time path hooks, bytecode/native loaders or opaque archives.
        if (name == _LOADER or any(p == '__pycache__' for p in parts)
                or name.lower().endswith(('.pyc', '.pyo', '.so', '.dll', '.pyd', '.pth', '.zip', '.egg'))
                or parts[0] == 'queuetie'):
            raise ProviderTrustError('unsupported_dependency_file')
    folded = [unicodedata.normalize('NFC', n).casefold() for n in names]
    if len(set(folded)) != len(names):
        raise ProviderTrustError('colliding_declarations')
    if any('/'.join(Path(n).parts[:i]) in names for n in names for i in range(1, len(Path(n).parts))):
        raise ProviderTrustError('colliding_declarations')
    return tuple(sorted(names))


def capture_provider_artifact(candidate: RegistryCandidate, *, declared_files=(),
                              project_root: str | Path | None = None) -> ProviderArtifact:
    """Capture only declared files; initial source is implicit, helpers are not.

    Files are relative to the discovered provider root (or installation import
    root). Package parents' __init__.py and every dependency/data file must be
    explicit. Adding a declaration changes the reviewed fingerprint. Symlinks
    anywhere below/above the root are rejected rather than copied or followed.
    """
    if type(candidate) is not RegistryCandidate or candidate.identity_conflict:
        raise ProviderTrustError('invalid_candidate')
    raw = candidate.as_dict()['candidate']
    root = absolute_path(raw['distribution']['import_root'] if candidate.source == 'entry_point' else raw['root'])
    project = absolute_path(project_root) if project_root is not None else None
    project_identity = None
    if project is not None:
        with open_directory(project) as fd:
            project_identity = list(directory_identity(os.fstat(fd)))
    names = _files(declared_files)
    target = None; metadata = None
    with open_directory(root) as directory:
        before = os.fstat(directory)
        if candidate.source == 'entry_point':
            distribution = raw['distribution']
            if distribution['layout'] not in ('wheel', 'legacy', 'editable'):
                raise ProviderTrustError('unsupported_installation_layout')
            target = raw['registration']['object_target']
            module = target.split(':')[0].replace('.', '/')
            options = (module + '.py', module + '/__init__.py')
            # The root module is the only implicitly captured executable file.
            present = [n for n in options if read_relative(directory, n,
                maximum=ARTIFACT_FILE_MAX_BYTES, optional=True) is not None]
            if len(present) != 1:
                raise ProviderTrustError('ambiguous_or_missing_entry_source')
            entry = present[0]
            # Existing package initializers are dependencies, not implicit trust.
            parts = module.split('/')
            for i in range(1, len(parts)):
                parent = '/'.join(parts[:i]) + '/__init__.py'
                if parent not in names and read_relative(directory, parent,
                        maximum=ARTIFACT_FILE_MAX_BYTES, optional=True) is not None:
                    raise ProviderTrustError('undeclared_package_initializer')
            metadata = _capture_metadata(distribution)
        else:
            entry = Path(raw['path']).name
            if str(Path(root)/entry) != raw['path']:
                raise ProviderTrustError('candidate_outside_root')
        names = _files(tuple(sorted(set(names) | {entry})))
        captured = []; total = 0
        for name in names:
            content, mode = read_relative(directory, name, maximum=ARTIFACT_FILE_MAX_BYTES)
            total += len(content)
            if total > ARTIFACT_MAX_BYTES:
                raise ProviderTrustError('artifact_too_large')
            captured.append(ArtifactFile(name, content, mode))
        # Recapture to catch edits to earlier members during the snapshot.
        for item in captured:
            if read_relative(directory, item.path, maximum=ARTIFACT_FILE_MAX_BYTES) != (item.content, item.mode):
                raise ProviderTrustError('artifact_changed')
        if generation(before) != generation(os.fstat(directory)):
            raise ProviderTrustError('directory_changed')
        verify_directory(directory, root)
        if metadata is not None and metadata != _capture_metadata(raw['distribution']):
            raise ProviderTrustError('metadata_changed')
        manifest = dict(schema_version=1, provider=candidate.provider_id,
            candidate_id=candidate.candidate_id, source=candidate.source, root=root,
            root_identity=list(directory_identity(before)), project_root=project,
            project_identity=project_identity, entry_file=entry, object_target=target,
            dependency_policy='captured_only', files=[f.as_dict() for f in captured],
            registration=raw.get('registration'), distribution=metadata,
            runtime=dict(executable=str(Path(sys.executable).absolute()), prefix=sys.prefix,
                         base_prefix=sys.base_prefix, python=list(sys.version_info[:3])))
    validate_artifact_manifest(manifest)
    return ProviderArtifact(candidate, root, project, entry, target, tuple(captured), _encode(manifest))


def validate_artifact_manifest(data: dict) -> None:
    """Strict persisted schema; this validates identities, never reads files."""
    import re
    from .model_overrides import PROVIDER
    def fail():
        raise ProviderTrustError('malformed_artifact_manifest')
    required = {'schema_version', 'provider', 'candidate_id', 'source', 'root', 'root_identity',
        'project_root', 'project_identity', 'entry_file', 'object_target', 'dependency_policy',
        'files', 'registration', 'distribution', 'runtime'}
    if (type(data) is not dict or set(data) != required or type(data['schema_version']) is not int
            or data['schema_version'] != 1 or data['dependency_policy'] != 'captured_only'
            or type(data['provider']) is not str or PROVIDER.fullmatch(data['provider']) is None
            or data['source'] not in ('file', 'entry_point', 'bundled')
            or type(data['candidate_id']) is not str
            or re.fullmatch(r'(file|entry_point|bundled):[0-9a-f]{64}', data['candidate_id']) is None):
        fail()
    if not data['candidate_id'].startswith(data['source'] + ':'):
        fail()
    absolute_path(data['root'])
    if data['project_root'] is not None:
        absolute_path(data['project_root'])
    for key in ('root_identity', 'project_identity'):
        identity = data[key]
        if key == 'project_identity' and identity is None and data['project_root'] is None:
            continue
        if type(identity) is not list or len(identity) != 2 or any(type(n) is not int or n < 0 for n in identity):
            fail()
    if (data['project_root'] is None) != (data['project_identity'] is None):
        fail()
    rows = data['files']
    if type(rows) is not list or not 1 <= len(rows) <= ARTIFACT_MAX_FILES:
        fail()
    for row in rows:
        if (type(row) is not dict or set(row) != {'path', 'sha256', 'size', 'mode'}
                or type(row['sha256']) is not str or re.fullmatch(r'[0-9a-f]{64}', row['sha256']) is None
                or type(row['size']) is not int or not 0 <= row['size'] <= ARTIFACT_FILE_MAX_BYTES
                or type(row['mode']) is not int or not 0 <= row['mode'] <= 0o7777):
            fail()
    names = tuple(r['path'] for r in rows)
    if _files(names) != names or sum(r['size'] for r in rows) > ARTIFACT_MAX_BYTES or data['entry_file'] not in names:
        fail()
    if data['source'] == 'entry_point':
        from .provider_worker_protocol import WorkerTarget
        try:
            WorkerTarget(data['provider'], 'entry_point', data['object_target'], import_root=data['root'])
        except ValueError:
            fail()
        if type(data['registration']) is not dict or type(data['distribution']) is not dict:
            fail()
    elif any(data[k] is not None for k in ('object_target', 'registration', 'distribution')):
        fail()
    runtime = data['runtime']
    if (type(runtime) is not dict or set(runtime) != {'executable', 'prefix', 'base_prefix', 'python'}
            or type(runtime['python']) is not list or len(runtime['python']) != 3
            or any(type(v) is not int or v < 0 for v in runtime['python'])):
        fail()
    for field in ('executable', 'prefix', 'base_prefix'):
        absolute_path(runtime[field])


def _capture_metadata(distribution: dict) -> dict:
    path = absolute_path(distribution['metadata_location'])
    receipts = []
    with open_directory(path) as fd:
        before = generation(os.fstat(fd))
        for receipt in distribution['receipts']:
            result = read_relative(fd, receipt['filename'], maximum=ARTIFACT_FILE_MAX_BYTES, optional=True)
            digest, size = (None, None) if result is None else (_hash(result[0]), len(result[0]))
            if digest != receipt['sha256'] or size != receipt['size']:
                raise ProviderTrustError('metadata_changed')
            receipts.append(dict(filename=receipt['filename'], sha256=digest, size=size))
        if before != generation(os.fstat(fd)):
            raise ProviderTrustError('metadata_changed')
        verify_directory(fd, path)
    return dict(name=distribution['name'], version=distribution['version'], path=path,
                requires_dist=distribution['requires_dist'], requires_python=distribution['requires_python'],
                receipts=receipts)


__all__ = ['ArtifactFile', 'ProviderArtifact', 'ProviderTrustError', 'capture_provider_artifact']
