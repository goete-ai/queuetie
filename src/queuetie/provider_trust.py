"""Explicit user-local approval, separate from bindings and project configuration.

Content pins and directory policy are different visible grants. These records are
not signatures or capabilities against malicious same-user Python.
"""
from __future__ import annotations
from contextlib import contextmanager
from dataclasses import dataclass,field
import fcntl
import json
import os
from pathlib import Path
import stat
import tempfile
import time
import uuid
from ._provider_fs import resolve_host_aliases
from .provider_artifacts import ArtifactError,CapturedArtifact,absolute_path,recheck_artifact,_json,_hash,_relative
from .provider_discovery import _open_directory_no_follow,bundled_provider_directory
from .provider_json import decode_json_object,encode_json_object,ResultBoundaryError
from .provider_registry import CandidateTrust
from .model_overrides import PROVIDER
from .provider_worker import execute_provider, inspect_provider
from .provider_worker_protocol import WorkerTarget

TRUST_SCHEMA_VERSION=1
TRUST_MAX_BYTES=1024*1024
TRUST_MAX_RECORDS=1024
_STATE='provider-trust.json'
_LOCK='.provider-trust.lock'
_LOCK_CREATE_ATTEMPTS=8

class ProviderTrustError(ValueError):
    def __init__(self,code):
        self.code=code;super().__init__('provider authorization failed: '+code)

def _key(artifact):
    identity=artifact.identity
    return _hash(_json({k:identity[k] for k in ('provider','candidate_id','project_root')}))

def _empty():return dict(schema_version=1,approvals={},directories={})
def _hex(value,size):return type(value) is str and len(value)==size and all(c in '0123456789abcdef' for c in value)

def _validate_state(data):
    try:
        if type(data) is not dict or set(data)!={'schema_version','approvals','directories'} or type(data['schema_version']) is not int or data['schema_version']!=1:raise ValueError()
        for collection in ('approvals','directories'):
            if type(data[collection]) is not dict or len(data[collection])>TRUST_MAX_RECORDS:raise ValueError()
        for key,record in data['approvals'].items():
            if not _hex(key,64) or type(record) is not dict or set(record)!={'token','artifact','revoked'} or not _hex(record['token'],32) or type(record['revoked']) is not bool:raise ValueError()
            a=record['artifact']
            if type(a) is not dict or set(a)!={'schema_version','identity','fingerprint','files','dependency_scope','runtime_scope'} or type(a['schema_version']) is not int or a['schema_version']!=1 or not _hex(a['fingerprint'],64):raise ValueError()
            if a['dependency_scope']!='declared_files_only' or a['runtime_scope']!='running_python_stdlib_and_queuetie':raise ValueError()
            i=a['identity']
            if type(i) is not dict or set(i)!={'provider','candidate_id','source','root','project_root','entry','export','declaration','registration','metadata'}:raise ValueError()
            if (type(i['provider']) is not str or PROVIDER.fullmatch(i['provider']) is None
                    or type(i['source']) is not str or i['source'] not in ('file','entry_point','bundled')
                    or type(i['candidate_id']) is not str
                    or not i['candidate_id'].startswith(i['source']+':')
                    or not _hex(i['candidate_id'][len(i['source'])+1:],64)):
                raise ValueError()
            for path in (i['root'],i['project_root']):
                if path is not None:absolute_path(path)
            if _hash(_json({k:i[k] for k in ('provider','candidate_id','project_root')}))!=key:raise ValueError()
            if type(a['files']) is not list or not 1<=len(a['files'])<=128:raise ValueError()
            paths=[];total=0
            for f in a['files']:
                if type(f) is not dict or set(f)!={'path','size','sha256'} or type(f['size']) is not int or not 0<=f['size']<=1024*1024 or not _hex(f['sha256'],64):raise ValueError()
                paths.append(_relative(f['path']));total+=f['size']
            if paths!=sorted(set(paths)) or total>4*1024*1024 or _hash(_json(dict(identity=i,files=a['files'])))!=a['fingerprint']:raise ValueError()
        for key,record in data['directories'].items():
            if str(absolute_path(key))!=key or type(record) is not dict or set(record)!={'token','device','inode','revoked'} or not _hex(record['token'],32) or type(record['revoked']) is not bool:raise ValueError()
            if any(type(record[k]) is not int or record[k]<0 for k in ('device','inode')):raise ValueError()
    except (ValueError,TypeError,KeyError,RecursionError) as error:raise ProviderTrustError('invalid_trust_state') from error
    return data

def _owned(s,directory=False):
    return s.st_uid==os.geteuid() and (stat.S_ISDIR(s.st_mode) if directory else stat.S_ISREG(s.st_mode)) and stat.S_IMODE(s.st_mode)==(0o700 if directory else 0o600) and (directory or s.st_nlink==1)

def _read_state(fd):
    child=None
    try:
        child=os.open(_STATE,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK|os.O_CLOEXEC,dir_fd=fd)
        before=os.fstat(child)
        if not _owned(before):raise ProviderTrustError('unsafe_trust_state')
        if before.st_size>TRUST_MAX_BYTES:raise ProviderTrustError('invalid_trust_state')
        parts=[];left=TRUST_MAX_BYTES+1
        while left:
            block=os.read(child,min(left,65536))
            if not block:break
            parts.append(block);left-=len(block)
        raw=b''.join(parts);after=os.fstat(child);named=os.stat(_STATE,dir_fd=fd,follow_symlinks=False)
        def g(s):return s.st_dev,s.st_ino,s.st_size,s.st_mtime_ns,s.st_ctime_ns
        if g(before)!=g(after) or g(after)!=g(named):raise ProviderTrustError('trust_state_changed')
        try:parsed=decode_json_object(raw,max_bytes=TRUST_MAX_BYTES)
        except ResultBoundaryError as error:raise ProviderTrustError('invalid_trust_state') from error
        return _validate_state(parsed),raw
    except FileNotFoundError:return _empty(),None
    except OSError as error:raise ProviderTrustError('unsafe_or_unreadable_trust_state') from error
    finally:
        if child is not None:os.close(child)

@dataclass(frozen=True,slots=True)
class TrustDecision:
    trusted:bool
    reason:str
    scope:str|None
    token:str|None
    artifact_fingerprint:str
    candidate_id:str
    provider_id:str
    policy_path:str|None=None
    def as_dict(self):return dict(trusted=self.trusted,reason=self.reason,scope=self.scope,token=self.token,artifact_fingerprint=self.artifact_fingerprint,candidate_id=self.candidate_id,provider=self.provider_id,policy_path=self.policy_path)
    def registry_assertion(self):
        if not self.trusted:raise ProviderTrustError(self.reason)
        return None if self.scope=='bundled_installation' else CandidateTrust(self.provider_id,self.candidate_id,self.scope)

@dataclass(frozen=True,slots=True)
class AuthorizedArtifact:
    artifact:CapturedArtifact=field(repr=False)
    decision:TrustDecision
    _store:UserTrustStore=field(repr=False)
    def recheck(self):
        new=self._store.inspect(self.artifact)
        if not new.trusted or new!=self.decision:raise ProviderTrustError(new.reason if not new.trusted else 'authorization_changed')
    def inspect(self, **options):
        """Load the approved artifact's interface without inventing a model request."""
        if 'approved' in options or 'target' in options:
            raise ProviderTrustError('invalid_execution_options')
        self.recheck()
        payload = self.artifact.wire_bytes()
        with tempfile.TemporaryDirectory(prefix='queuetie-approved-') as directory:
            path = Path(directory) / 'artifact.json'
            with path.open('xb') as stream:
                stream.write(payload)
            path.chmod(0o400)
            self.recheck()
            result = inspect_provider(WorkerTarget(self.decision.provider_id, 'artifact', str(path),
                sha256=_hash(payload)), approved=True, **options)
        self.recheck()
        return result

    def execute(self,*,model_override:dict,config:dict,**options):
        """Revoke during parsing discards the result, not code already executed."""
        if 'approved' in options or 'target' in options:raise ProviderTrustError('invalid_execution_options')
        self.recheck();payload=self.artifact.wire_bytes()
        with tempfile.TemporaryDirectory(prefix='queuetie-approved-') as directory:
            path=Path(directory)/'artifact.json'
            with path.open('xb') as stream:stream.write(payload)
            path.chmod(0o400);self.recheck()
            result=execute_provider(WorkerTarget(self.decision.provider_id,'artifact',str(path),sha256=_hash(payload)),model_override=model_override,config=config,approved=True,**options)
        self.recheck()
        return result

@dataclass(frozen=True,slots=True)
class UserTrustStore:
    """Trusted host input only; never construct its path from project TOML."""
    directory:Path
    project_root:Path|None=None
    def __post_init__(self):
        # Canonical host-alias spelling, so project containment and the no-follow
        # walk see the same path (macOS /var/... is /private/var/...).
        directory=resolve_host_aliases(absolute_path(self.directory))
        if directory.parent==directory:raise ProviderTrustError('invalid_trust_directory')
        project=None
        if self.project_root is not None:
            try:project=absolute_path(self.project_root).resolve(strict=True)
            except OSError as error:raise ProviderTrustError('invalid_project_root') from error
            if not project.is_dir():raise ProviderTrustError('invalid_project_root')
        object.__setattr__(self,'directory',directory);object.__setattr__(self,'project_root',project)
        self._outside_project()
    @classmethod
    def from_user_environment(cls,*,project_root=None,environment=None):
        env=dict(os.environ if environment is None else environment)
        if env.get('XDG_STATE_HOME'):
            path=absolute_path(env['XDG_STATE_HOME'])/'queuetie'
        elif env.get('HOME'):
            path=absolute_path(env['HOME'])/'.local/state/queuetie'
        else:raise ProviderTrustError('user_home_unavailable')
        return cls(path,project_root)
    def _outside_project(self,artifact=None):
        if artifact is not None and type(artifact) is not CapturedArtifact:raise ProviderTrustError('invalid_artifact')
        paths=[self.project_root]
        if artifact is not None:paths.extend([artifact.identity['root'],artifact.identity['project_root']])
        if any(p is not None and self.directory.is_relative_to(Path(p)) for p in paths):raise ProviderTrustError('project_controlled_trust_store')
    def _open(self,create=False):
        self._outside_project();flags=os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW|os.O_CLOEXEC
        fd=os.open(self.directory.anchor,flags)
        try:
            for i,part in enumerate(self.directory.parts[1:]):
                final=i==len(self.directory.parts)-2
                try:child=os.open(part,flags,dir_fd=fd)
                except FileNotFoundError:
                    if not create:return None
                    try:os.mkdir(part,0o700,dir_fd=fd)
                    except FileExistsError:pass
                    os.fsync(fd);child=os.open(part,flags,dir_fd=fd)
                s=os.fstat(child)
                if (final and not _owned(s,True)) or (not final and (s.st_uid not in (0,os.geteuid()) or (s.st_mode&0o022 and not (s.st_uid==0 and s.st_mode&stat.S_ISVTX)))):
                    os.close(child);raise ProviderTrustError('unsafe_trust_directory')
                os.close(fd);fd=child
            result,fd=fd,None;return result
        except OSError as error:raise ProviderTrustError('unsafe_or_unreadable_trust_directory') from error
        finally:
            if fd is not None:os.close(fd)
    def _same_directory(self,fd):
        other=self._open()
        if other is None:raise ProviderTrustError('trust_state_changed')
        try:
            a,b=os.fstat(fd),os.fstat(other)
            if (a.st_dev,a.st_ino)!=(b.st_dev,b.st_ino):raise ProviderTrustError('trust_state_changed')
        finally:os.close(other)
    @staticmethod
    def _open_lock(fd,write):
        flags=os.O_RDWR|os.O_NOFOLLOW|os.O_NONBLOCK|os.O_CLOEXEC|(os.O_CREAT if write else 0)
        for attempt in range(_LOCK_CREATE_ATTEMPTS if write else 1):
            try:return os.open(_LOCK,flags,0o600,dir_fd=fd)
            except FileNotFoundError:
                if not write or attempt==_LOCK_CREATE_ATTEMPTS-1:raise
                time.sleep(0.005*(attempt+1))
    @contextmanager
    def _locked(self,write=False):
        fd=self._open(create=write)
        if fd is None:yield None;return
        lock=None
        try:
            try:lock=self._open_lock(fd,write)
            except FileNotFoundError:
                # A writer must never continue unlocked: macOS can report ENOENT for
                # O_CREAT while another process is creating the same lock file.
                if write:raise ProviderTrustError('trust_lock_unavailable')
                if _read_state(fd)[1] is not None:raise ProviderTrustError('missing_trust_lock')
                self._same_directory(fd);yield fd;return
            if not _owned(os.fstat(lock)):raise ProviderTrustError('unsafe_trust_lock')
            fcntl.flock(lock,fcntl.LOCK_EX if write else fcntl.LOCK_SH)
            self._same_directory(fd);a,b=os.fstat(lock),os.stat(_LOCK,dir_fd=fd,follow_symlinks=False)
            if (a.st_dev,a.st_ino)!=(b.st_dev,b.st_ino):raise ProviderTrustError('trust_state_changed')
            yield fd
        except OSError as error:raise ProviderTrustError('trust_store_io_failed') from error
        finally:
            if lock is not None:os.close(lock)
            os.close(fd)
    def snapshot(self):
        with self._locked() as fd:return _empty() if fd is None else _read_state(fd)[0]
    def _mutate(self,change):
        with self._locked(write=True) as fd:
            data,old=_read_state(fd);lock=os.stat(_LOCK,dir_fd=fd,follow_symlinks=False)
            result=change(data);_validate_state(data)
            try:raw=encode_json_object(data,max_bytes=TRUST_MAX_BYTES)+b'\n'
            except ResultBoundaryError as error:raise ProviderTrustError('trust_store_full') from error
            if len(raw)>TRUST_MAX_BYTES:raise ProviderTrustError('trust_store_full')
            if old is not None and data==json.loads(old):return result
            temporary='.provider-trust-'+uuid.uuid4().hex;child=None
            try:
                child=os.open(temporary,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600,dir_fd=fd)
                pending=memoryview(raw)
                while pending:
                    n=os.write(child,pending)
                    if n<=0:raise ProviderTrustError('trust_store_io_failed')
                    pending=pending[n:]
                os.fsync(child);os.close(child);child=None
                self._same_directory(fd);named=os.stat(_LOCK,dir_fd=fd,follow_symlinks=False)
                if (lock.st_dev,lock.st_ino)!=(named.st_dev,named.st_ino) or _read_state(fd)[1]!=old:raise ProviderTrustError('trust_state_changed')
                os.replace(temporary,_STATE,src_dir_fd=fd,dst_dir_fd=fd);os.fsync(fd)
            finally:
                if child is not None:os.close(child)
                try:os.unlink(temporary,dir_fd=fd)
                except FileNotFoundError:pass
            return result
    def approve(self,artifact):
        self._outside_project(artifact)
        if artifact.identity['source']=='bundled':raise ProviderTrustError('bundled_approval_not_applicable')
        reviewed=artifact.as_dict()
        def change(data):
            recheck_artifact(artifact);key=_key(artifact);old=data['approvals'].get(key)
            if old and not old['revoked'] and old['artifact']==reviewed:return dict(changed=False,key=key)
            data['approvals'][key]=dict(token=uuid.uuid4().hex,artifact=reviewed,revoked=False)
            return dict(changed=True,key=key)
        return self._mutate(change)
    def revoke(self,artifact):
        self._outside_project(artifact)
        if artifact.identity['source']=='bundled':raise ProviderTrustError('bundled_approval_not_applicable')
        key=_key(artifact)
        def change(data):
            old=data['approvals'].get(key)
            if old and old['revoked']:return dict(changed=False,key=key)
            data['approvals'][key]=dict(token=uuid.uuid4().hex,artifact=artifact.as_dict(),revoked=True)
            return dict(changed=True,key=key)
        return self._mutate(change)
    def revoke_approval(self, key: str, *, expected_fingerprint: str | None = None):
        """Revoke a recorded approval key; missing code need not be rediscovered."""
        if expected_fingerprint is not None and not _hex(expected_fingerprint, 64):
            raise ProviderTrustError('invalid_approval_fingerprint')
        if not _hex(key, 64):
            raise ProviderTrustError('invalid_approval_key')
        def change(data):
            old = data['approvals'].get(key)
            if old is None:
                raise ProviderTrustError('approval_missing')
            if old['artifact']['identity']['source'] == 'bundled':
                raise ProviderTrustError('bundled_approval_not_applicable')
            project = str(self.project_root) if self.project_root is not None else None
            if old['artifact']['identity']['project_root'] != project:
                raise ProviderTrustError('approval_project_mismatch')
            if expected_fingerprint is not None and old['artifact']['fingerprint'] != expected_fingerprint:
                raise ProviderTrustError('approval_changed')
            if old['revoked']:
                return dict(changed=False, key=key)
            old.update(token=uuid.uuid4().hex, revoked=True)
            return dict(changed=True, key=key)
        # Unknown keys must not create an empty store as an error side effect.
        if key not in self.snapshot()['approvals']:
            raise ProviderTrustError('approval_missing')
        return self._mutate(change)

    def trust_directory(self,directory):
        path=resolve_host_aliases(absolute_path(directory))
        if self.project_root is not None and (path.is_relative_to(self.project_root) or self.project_root.is_relative_to(path)):raise ProviderTrustError('project_directory_policy_forbidden')
        if path==bundled_provider_directory():raise ProviderTrustError('bundled_approval_not_applicable')
        def change(data):
            fd=_open_directory_no_follow(path)
            try:
                s=os.fstat(fd)
                if s.st_uid!=os.geteuid() or s.st_mode&0o022:raise ProviderTrustError('unsafe_user_provider_directory')
                old=data['directories'].get(str(path))
                if old and not old['revoked'] and (old['device'],old['inode'])==(s.st_dev,s.st_ino):return dict(changed=False,path=str(path))
                data['directories'][str(path)]=dict(token=uuid.uuid4().hex,device=s.st_dev,inode=s.st_ino,revoked=False)
                return dict(changed=True,path=str(path))
            finally:os.close(fd)
        return self._mutate(change)
    def revoke_directory(self,directory):
        resolved=resolve_host_aliases(absolute_path(directory))
        if resolved==bundled_provider_directory():raise ProviderTrustError('bundled_approval_not_applicable')
        path=str(resolved)
        if path not in self.snapshot()['directories']:
            return dict(changed=False,path=path)
        def change(data):
            old=data['directories'].get(path)
            if not old or old['revoked']:return dict(changed=False,path=path)
            old.update(token=uuid.uuid4().hex,revoked=True);return dict(changed=True,path=path)
        return self._mutate(change)
    def inspect(self,artifact):
        self._outside_project(artifact);i=artifact.identity
        def decision(yes,reason,scope=None,token=None,path=None):return TrustDecision(yes,reason,scope,token,artifact.fingerprint,i['candidate_id'],i['provider'],path)
        try:recheck_artifact(artifact)
        except ArtifactError:return decision(False,'artifact_changed')
        if i['source']=='bundled':
            if Path(i['root'])!=bundled_provider_directory():return decision(False,'not_running_installation')
            return decision(True,'running_installation','bundled_installation',artifact.fingerprint)
        data=self.snapshot();pin=data['approvals'].get(_key(artifact))
        if pin:
            if pin['revoked']:return decision(False,'approval_revoked')
            if pin['artifact']!=artifact.as_dict():return decision(False,'artifact_changed')
            return decision(True,'pinned_artifact','pinned_artifact',pin['token'])
        root=Path(i['root']);rule=data['directories'].get(str(root))
        if rule and not rule['revoked'] and i['source']=='file':
            projects=[Path(p) for p in (self.project_root,i['project_root']) if p is not None]
            if any(root.is_relative_to(p) or p.is_relative_to(root) for p in projects):return decision(False,'project_directory_policy_forbidden')
            fd=None
            try:
                fd=_open_directory_no_follow(root);s=os.fstat(fd)
                if (s.st_dev,s.st_ino)!=(rule['device'],rule['inode']):return decision(False,'directory_replaced')
                if s.st_uid!=os.geteuid() or s.st_mode&0o022:return decision(False,'unsafe_user_provider_directory')
                checked=set()
                for f in artifact.files:
                    for parent in (root/f.path).parents:
                        if parent==root:break
                        if parent in checked:continue
                        child=_open_directory_no_follow(parent)
                        try:
                            s=os.fstat(child)
                            if s.st_uid!=os.geteuid() or s.st_mode&0o022:return decision(False,'unsafe_user_provider_directory')
                        finally:os.close(child)
                        checked.add(parent)
                    s=(root/f.path).stat(follow_symlinks=False)
                    if s.st_uid!=os.geteuid() or s.st_mode&0o022:return decision(False,'unsafe_user_provider_file')
            except OSError:return decision(False,'unsafe_user_provider_directory')
            finally:
                if fd is not None:os.close(fd)
            return decision(True,'user_directory','user_directory',rule['token'],str(root))
        return decision(False,'provider_untrusted')
    def authorize(self,artifact):
        result=self.inspect(artifact)
        if not result.trusted:raise ProviderTrustError(result.reason)
        return AuthorizedArtifact(artifact,result,self)

__all__=['UserTrustStore','TrustDecision','AuthorizedArtifact','ProviderTrustError']
