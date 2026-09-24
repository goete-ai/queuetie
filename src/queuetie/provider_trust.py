"""User-local, content-bound provider authorization. No project policy is read.

Python callers are trusted host code, not unforgeable capabilities. Approvals are
local identities, not signatures. A final authorization snapshot immediately
before launch is the revocation boundary; already authorized workers are not
retroactively killed. The user store is separate from all tracker publications.
"""
from __future__ import annotations

from contextlib import contextmanager
from dataclasses import dataclass, field
import fcntl
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import time
import uuid

from ._provider_fs import (ProviderTrustError, absolute_path, directory_identity,
    open_directory, private, read_relative, verify_directory)
from .provider_artifacts import ProviderArtifact, _encode, validate_artifact_manifest
from .provider_discovery import bundled_provider_directory
from .provider_registry import CandidateTrust
from .provider_json import ResultBoundaryError, decode_json_object, encode_json_object

STATE_MAX_BYTES = 1_048_576
_STATE = 'trust.json'
_LOCK = 'trust.lock'
_SHA = re.compile(r'[0-9a-f]{64}\Z', re.ASCII)
_CANDIDATE = re.compile(r'(?:file|entry_point):[0-9a-f]{64}\Z', re.ASCII)


def _digest(value: object) -> str:
    return hashlib.sha256(_encode(value)).hexdigest()


def user_trust_directory(*, environ=None) -> Path:
    """Capture a user location, never CWD/project TOML. Reading creates nothing."""
    env = dict(os.environ if environ is None else environ)
    base = env.get('XDG_STATE_HOME')
    if base is None or base == '':
        home = env.get('HOME')
        if not home:
            raise ProviderTrustError('user_home_unavailable')
        base = str(Path(absolute_path(home))/'.local/state')
    return Path(absolute_path(base))/'queuetie/provider-trust'


def _overlap(a: str, b: str) -> bool:
    return Path(a).is_relative_to(b) or Path(b).is_relative_to(a)


def _empty() -> dict:
    return dict(schema_version=1, revision=0, pins={}, denied=[], directories={})


def _context(artifact: ProviderArtifact) -> dict:
    return dict(provider=artifact.candidate.provider_id, candidate_id=artifact.candidate.candidate_id,
                project_root=artifact.project_root)


def _key(artifact: ProviderArtifact) -> str:
    return _digest(_context(artifact))


def _validate_state(data: dict) -> dict:
    def fail():
        raise ProviderTrustError('malformed_trust_state')
    if (set(data) != {'schema_version', 'revision', 'pins', 'denied', 'directories'}
            or type(data['schema_version']) is not int or data['schema_version'] != 1
            or type(data['revision']) is not int or not 0 <= data['revision'] < 2**63
            or type(data['pins']) is not dict or type(data['denied']) is not list
            or type(data['directories']) is not dict):
        fail()
    if (len(data['pins']) > 1024 or len(data['denied']) > 4096 or len(data['directories']) > 128
            or len(set(map(str, data['denied']))) != len(data['denied'])):
        fail()
    for key in [*data['pins'], *data['denied'], *data['directories']]:
        if type(key) is not str or _SHA.fullmatch(key) is None:
            fail()
    for key, record in data['pins'].items():
        if (type(record) is not dict or set(record) != {'context', 'fingerprint', 'manifest'}
                or type(record['context']) is not dict
                or set(record['context']) != {'provider', 'candidate_id', 'project_root'}
                or type(record['fingerprint']) is not str or _SHA.fullmatch(record['fingerprint']) is None
                or type(record['manifest']) is not dict or _digest(record['manifest']) != record['fingerprint']
                or _digest(record['context']) != key):
            fail()
        context = record['context']
        if (type(context['candidate_id']) is not str or _CANDIDATE.fullmatch(context['candidate_id']) is None
                or type(context['provider']) is not str
                or re.fullmatch(r'[a-z][a-z0-9_-]{0,63}', context['provider'], flags=re.ASCII) is None):
            fail()
        if context['project_root'] is not None:
            try:
                absolute_path(context['project_root'])
            except ProviderTrustError:
                fail()
        manifest = record['manifest']
        validate_artifact_manifest(manifest)
        if (manifest.get('candidate_id') != context['candidate_id']
                or manifest.get('provider') != context['provider']
                or manifest.get('project_root') != context['project_root']
                or manifest.get('dependency_policy') != 'captured_only'):
            fail()
    for key, review in data['directories'].items():
        if (type(review) is not dict or set(review) != {'scope', 'path', 'identity', 'uid'}
                or review['scope'] != 'user_directory' or _digest(review) != key
                or type(review['identity']) is not list or len(review['identity']) != 2
                or any(type(i) is not int or i < 0 for i in review['identity'])
                or type(review['uid']) is not int or review['uid'] < 0):
            fail()
        try:
            absolute_path(review['path'])
        except ProviderTrustError:
            fail()
    if set(data['pins']) & set(data['denied']):
        fail()
    return data


@dataclass(frozen=True, slots=True)
class UserDirectoryReview:
    path: str
    identity: tuple[int, int]
    uid: int

    def as_dict(self) -> dict:
        return dict(scope='user_directory', path=self.path, identity=list(self.identity), uid=self.uid)

    @property
    def fingerprint(self) -> str:
        return _digest(self.as_dict())


def review_user_directory(path: str | Path, *, project_root: str | Path | None = None) -> UserDirectoryReview:
    path = absolute_path(path)
    if project_root is not None and _overlap(path, absolute_path(project_root)):
        raise ProviderTrustError('project_cannot_be_trusted_user_directory')
    with open_directory(path) as fd:
        info = os.fstat(fd)
        if info.st_uid != os.geteuid() or info.st_mode & 0o022:
            raise ProviderTrustError('unsafe_user_directory')
        verify_directory(fd, path)
        return UserDirectoryReview(path, directory_identity(info), info.st_uid)


@dataclass(frozen=True, slots=True)
class TrustDecision:
    authorized: bool
    reason: str
    scope: str | None
    provider_id: str
    candidate_id: str
    fingerprint: str
    revision: int | None
    _context: bytes = field(repr=False)

    def as_dict(self) -> dict:
        return dict(authorized=self.authorized, reason=self.reason, scope=self.scope,
                    provider=self.provider_id, candidate_id=self.candidate_id,
                    fingerprint=self.fingerprint, policy_revision=self.revision,
                    context=json.loads(self._context))

    def candidate_trust(self) -> CandidateTrust:
        if not self.authorized or self.scope == 'bundled_installation':
            raise ProviderTrustError('no_external_trust_assertion')
        return CandidateTrust(self.provider_id, self.candidate_id, self.scope)


class ProviderTrustStore:
    """Explicit user authority. All writes require a reviewed object/fingerprint.

    Do not instantiate from repository-supplied state paths. project_root provides
    an additional physical-location guard. Missing stores inspect as empty and
    are not created until an explicit write. Corruption never resets permissions.
    """

    def __init__(self, directory: str | Path, *, project_root: str | Path | None = None):
        self.directory = absolute_path(directory)
        self.project_root = absolute_path(project_root) if project_root is not None else None
        self._guard_project(self.project_root)

    def _guard_project(self, project: str | None) -> None:
        # Resolve ONLY to check containment. Actual I/O rejects symlink components.
        if project is not None and _overlap(str(Path(self.directory).resolve()), str(Path(project).resolve())):
            raise ProviderTrustError('trust_store_inside_project')

    @contextmanager
    def _locked(self, *, write: bool):
        # Handle a wholly missing path without even creating the lock on reads.
        if not write:
            try:
                with open_directory(self.directory):
                    pass
            except ProviderTrustError as error:
                if error.code == 'path_missing':
                    yield None
                    return
                raise
        with open_directory(self.directory, create=write) as directory:
            private(os.fstat(directory), directory=True)
            lock = None
            try:
                try:
                    lock = os.open(_LOCK, os.O_RDWR | os.O_NOFOLLOW | os.O_NONBLOCK | os.O_CLOEXEC, dir_fd=directory)
                except FileNotFoundError:
                    if read_relative(directory, _STATE, maximum=STATE_MAX_BYTES, optional=True, private_file=True) is not None:
                        raise ProviderTrustError('trust_lock_missing')
                    if not write:
                        yield None
                        return
                    try:
                        lock = os.open(_LOCK, os.O_RDWR | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW | os.O_CLOEXEC,
                                       0o600, dir_fd=directory)
                    except FileExistsError:
                        lock = os.open(_LOCK, os.O_RDWR | os.O_NOFOLLOW | os.O_NONBLOCK | os.O_CLOEXEC, dir_fd=directory)
                private(os.fstat(lock))
                deadline = time.monotonic() + 5.0
                while True:
                    try:
                        fcntl.flock(lock, (fcntl.LOCK_EX if write else fcntl.LOCK_SH) | fcntl.LOCK_NB)
                        break
                    except BlockingIOError:
                        if time.monotonic() >= deadline:
                            raise ProviderTrustError('trust_lock_timeout') from None
                        time.sleep(0.01)
                private(os.fstat(directory), directory=True)
                verify_directory(directory, self.directory)
                self._verify_lock(directory, lock)
                yield directory
                self._verify_lock(directory, lock)
            except OSError as error:
                raise ProviderTrustError('trust_state_io_failed') from error
            finally:
                if lock is not None:
                    os.close(lock)

    @staticmethod
    def _verify_lock(directory, lock):
        info = os.stat(_LOCK, dir_fd=directory, follow_symlinks=False)
        private(info)
        if directory_identity(info) != directory_identity(os.fstat(lock)):
            raise ProviderTrustError('trust_lock_changed')

    @staticmethod
    def _read(directory) -> tuple[dict, bytes | None]:
        if directory is None:
            return _empty(), None
        result = read_relative(directory, _STATE, maximum=STATE_MAX_BYTES, optional=True, private_file=True)
        if result is None:
            return _empty(), None
        raw = result[0]
        try:
            return _validate_state(decode_json_object(raw)), raw
        except (ResultBoundaryError, TypeError, ValueError, RecursionError) as error:
            raise ProviderTrustError('malformed_trust_state') from error

    def inspect(self) -> dict:
        with self._locked(write=False) as directory:
            data, _ = self._read(directory)
            return data

    def _mutate(self, change) -> dict:
        with self._locked(write=True) as directory:
            data, before = self._read(directory)
            prior = _encode(data)
            lock_identity = directory_identity(os.stat(_LOCK, dir_fd=directory, follow_symlinks=False))
            change(data)
            _validate_state(data)
            if _encode(data) == prior:
                return data
            data['revision'] += 1
            try:
                payload = encode_json_object(_validate_state(data)) + b'\n'
            except ResultBoundaryError as error:
                raise ProviderTrustError('trust_store_full') from error
            if len(payload) > STATE_MAX_BYTES:
                raise ProviderTrustError('trust_store_full')
            name = '.trust-' + uuid.uuid4().hex
            created = False
            try:
                descriptor = os.open(name, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW | os.O_CLOEXEC,
                                     0o600, dir_fd=directory)
                created = True
                with os.fdopen(descriptor, 'wb') as stream:
                    stream.write(payload); stream.flush(); os.fsync(stream.fileno())
                verify_directory(directory, self.directory)
                lock_info = os.stat(_LOCK, dir_fd=directory, follow_symlinks=False)
                private(lock_info)
                if directory_identity(lock_info) != lock_identity:
                    raise ProviderTrustError('trust_lock_changed')
                _, current = self._read(directory)
                if current != before:
                    raise ProviderTrustError('trust_state_changed')
                os.replace(name, _STATE, src_dir_fd=directory, dst_dir_fd=directory)
                created = False
                os.fsync(directory)
            finally:
                if created:
                    os.unlink(name, dir_fd=directory)
            return data

    def approve(self, artifact: ProviderArtifact, *, reviewed_fingerprint: str) -> dict:
        self._artifact(artifact)
        if reviewed_fingerprint != artifact.fingerprint:
            raise ProviderTrustError('review_mismatch')
        if artifact.candidate.source == 'bundled':
            raise ProviderTrustError('bundled_trust_is_installation_owned')
        artifact.verify_current()
        key = _key(artifact)
        def change(data):
            data['pins'][key] = dict(context=_context(artifact), fingerprint=artifact.fingerprint,
                                     manifest=artifact.as_dict()['manifest'])
            data['denied'] = [item for item in data['denied'] if item != key]
        return self._mutate(change)

    def revoke(self, artifact: ProviderArtifact) -> dict:
        """Revoke even a missing/changed artifact; retain a deny tombstone.

        The tombstone prevents a trusted-directory policy from silently restoring
        this candidate's authority. Only explicit approval clears the tombstone.
        """
        self._artifact(artifact)
        if artifact.candidate.source == 'bundled':
            raise ProviderTrustError('bundled_trust_is_installation_owned')
        key = _key(artifact)
        def change(data):
            data['pins'].pop(key, None)
            data['denied'] = sorted(set(data['denied']) | {key})
        return self._mutate(change)

    def revoke_approval(self, approval_id: str) -> dict:
        """Revoke a persisted pin by inspect() key, even when its files are gone."""
        if type(approval_id) is not str or _SHA.fullmatch(approval_id) is None:
            raise ProviderTrustError('invalid_approval_id')
        def change(data):
            if approval_id not in data['pins'] and approval_id not in data['denied']:
                raise ProviderTrustError('approval_not_found')
            data['pins'].pop(approval_id, None)
            data['denied'] = sorted(set(data['denied']) | {approval_id})
        return self._mutate(change)

    def revoke_directory_approval(self, policy_id: str) -> dict:
        """Remove a directory policy by inspect() key without touching its path."""
        if type(policy_id) is not str or _SHA.fullmatch(policy_id) is None:
            raise ProviderTrustError('invalid_approval_id')
        def change(data):
            data['directories'].pop(policy_id, None)
        return self._mutate(change)

    def approve_directory(self, review: UserDirectoryReview, *, reviewed_fingerprint: str) -> dict:
        if type(review) is not UserDirectoryReview or review.fingerprint != reviewed_fingerprint:
            raise ProviderTrustError('review_mismatch')
        self._guard_project(self.project_root)
        current = review_user_directory(review.path, project_root=self.project_root)
        if current != review:
            raise ProviderTrustError('directory_changed')
        if _overlap(self.directory, review.path):
            raise ProviderTrustError('directory_overlaps_trust_store')
        def change(data):
            # One policy for a path; replacing the directory requires reapproval.
            data['directories'] = {k: v for k, v in data['directories'].items() if v['path'] != review.path}
            data['directories'][review.fingerprint] = review.as_dict()
        return self._mutate(change)

    def revoke_directory(self, review: UserDirectoryReview) -> dict:
        if type(review) is not UserDirectoryReview:
            raise ProviderTrustError('invalid_directory_review')
        def change(data):
            data['directories'].pop(review.fingerprint, None)
        return self._mutate(change)

    def _artifact(self, artifact):
        if type(artifact) is not ProviderArtifact:
            raise ProviderTrustError('invalid_artifact')
        artifact.verify_integrity()
        self._guard_project(artifact.project_root)
        if _overlap(self.directory, artifact.root):
            raise ProviderTrustError('artifact_overlaps_trust_store')

    def authorize(self, artifact: ProviderArtifact) -> TrustDecision:
        """Refresh source and state. A stale registry assertion is not sufficient."""
        self._artifact(artifact)
        def decision(allowed, reason, scope=None, revision=None):
            return TrustDecision(allowed, reason, scope, artifact.candidate.provider_id,
                artifact.candidate.candidate_id, artifact.fingerprint, revision, _encode(_context(artifact)))
        try:
            artifact.verify_current()
        except ProviderTrustError as error:
            return decision(False, error.code)
        if artifact.candidate.source == 'bundled':
            if (artifact.root != str(bundled_provider_directory()) or not artifact.candidate.trusted
                    or artifact.candidate.trust_scope != 'bundled_installation'):
                return decision(False, 'invalid_bundled_origin')
            return decision(True, 'installation_owned', 'bundled_installation')
        data = self.inspect(); key = _key(artifact); revision = data['revision']
        if key in data['denied']:
            return decision(False, 'approval_revoked', revision=revision)
        if key in data['pins']:
            if data['pins'][key]['fingerprint'] != artifact.fingerprint:
                return decision(False, 'approval_changed', revision=revision)
            return decision(True, 'pinned_artifact', 'pinned_artifact', revision)
        for record in data['directories'].values():
            if artifact.root != record['path'] or artifact.candidate.source != 'file':
                continue
            try:
                review = review_user_directory(record['path'], project_root=artifact.project_root)
                if review.as_dict() != record:
                    return decision(False, 'directory_changed', revision=revision)
                # Mutable-directory authority does not extend to files others can modify.
                for item in artifact.files:
                    relative = Path(item.path)
                    # Every helper's containing directory is subject to the same
                    # ownership/write policy, not just the top-level provider.
                    for i in range(len(relative.parts)):
                        parent = Path(artifact.root).joinpath(*relative.parts[:i])
                        review_user_directory(parent)
                    with open_directory(Path(artifact.root)/relative.parent) as directory:
                        info = os.stat(relative.name, dir_fd=directory, follow_symlinks=False)
                        if (not stat.S_ISREG(info.st_mode) or info.st_uid != os.geteuid()
                                or info.st_mode & 0o022):
                            return decision(False, 'unsafe_user_directory', revision=revision)
            except (ProviderTrustError, OSError):
                return decision(False, 'directory_changed', revision=revision)
            return decision(True, 'user_directory', 'user_directory', revision)
        return decision(False, 'provider_untrusted', revision=revision)


__all__ = ['ProviderTrustError', 'ProviderTrustStore', 'TrustDecision',
           'UserDirectoryReview', 'review_user_directory', 'user_trust_directory']
