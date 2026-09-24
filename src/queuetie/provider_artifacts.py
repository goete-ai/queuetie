"""Bounded, non-executing provider captures. A review is not authorization."""
from __future__ import annotations
import base64
from dataclasses import dataclass, field
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import stat
import sys
from .provider_discovery import _open_directory_no_follow, bundled_provider_directory
from .provider_registry import RegistryCandidate
from .provider_json import decode_json_object, ResultBoundaryError
from .model_overrides import PROVIDER

ARTIFACT_MAX_FILES=128
ARTIFACT_MAX_BYTES=4*1024*1024
ARTIFACT_FILE_MAX_BYTES=1024*1024
ARTIFACT_WIRE_MAX_BYTES=8*1024*1024
DECLARATION_MAX_BYTES=65536

class ArtifactError(ValueError):
    def __init__(self,code):
        self.code=code
        super().__init__('provider artifact could not be captured or verified: '+code)

def _json(value):
    return json.dumps(value,ensure_ascii=True,sort_keys=True,allow_nan=False,separators=(',',':')).encode('ascii')

def _hash(value):return hashlib.sha256(value).hexdigest()

def absolute_path(value):
    if not isinstance(value,(str,Path)):raise ArtifactError('invalid_absolute_path')
    p=Path(value)
    if not p.is_absolute() or '..' in p.parts or '\0' in str(p) or any(0xd800<=ord(c)<=0xdfff for c in str(p)):
        raise ArtifactError('invalid_absolute_path')
    return p

def _relative(value):
    if type(value) is not str or not value or len(value)>1024 or '\\' in value or any(ord(c)<32 or 0xd800<=ord(c)<=0xdfff for c in value):
        raise ArtifactError('invalid_artifact_path')
    p=PurePosixPath(value)
    if p.is_absolute() or str(p)!=value or any(v in ('','.','..') for v in value.split('/')):
        raise ArtifactError('invalid_artifact_path')
    if '__pycache__' in p.parts or p.suffix in ('.pyc','.pyo','.so','.pyd','.dylib'):
        raise ArtifactError('unsupported_artifact_file')
    return value

def _generation(s):return s.st_dev,s.st_ino,s.st_size,s.st_mtime_ns,s.st_ctime_ns

def read_relative(root,relative,*,maximum=ARTIFACT_FILE_MAX_BYTES,optional=False):
    parts=_relative(relative).split('/');parent=os.dup(root);fd=None
    try:
        for part in parts[:-1]:
            child=os.open(part,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW|os.O_CLOEXEC,dir_fd=parent)
            os.close(parent);parent=child
        fd=os.open(parts[-1],os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK|os.O_CLOEXEC,dir_fd=parent)
        before=os.fstat(fd)
        if not stat.S_ISREG(before.st_mode):raise ArtifactError('unsafe_artifact_file')
        if before.st_size>maximum:raise ArtifactError('artifact_too_large')
        chunks=[];remaining=maximum+1
        while remaining:
            block=os.read(fd,min(remaining,65536))
            if not block:break
            chunks.append(block);remaining-=len(block)
        raw=b''.join(chunks)
        if len(raw)>maximum:raise ArtifactError('artifact_too_large')
        after=os.fstat(fd);named=os.stat(parts[-1],dir_fd=parent,follow_symlinks=False)
        if _generation(before)!=_generation(after) or _generation(after)!=_generation(named):raise ArtifactError('artifact_changed')
        return raw
    except FileNotFoundError as error:
        if optional:return None
        raise ArtifactError('artifact_file_missing') from error
    except OSError as error:raise ArtifactError('unsafe_or_unreadable_artifact') from error
    finally:
        if fd is not None:os.close(fd)
        os.close(parent)

@dataclass(frozen=True,slots=True)
class ArtifactFile:
    path:str
    content:bytes=field(repr=False)
    def as_dict(self):return dict(path=self.path,size=len(self.content),sha256=_hash(self.content))

@dataclass(frozen=True,slots=True)
class CapturedArtifact:
    _identity:bytes=field(repr=False)
    files:tuple[ArtifactFile,...]=field(repr=False)
    @property
    def identity(self):return json.loads(self._identity)
    @property
    def fingerprint(self):return _hash(_json(dict(identity=self.identity,files=[f.as_dict() for f in self.files])))
    def as_dict(self):return dict(schema_version=1,identity=self.identity,fingerprint=self.fingerprint,files=[f.as_dict() for f in self.files],dependency_scope='declared_files_only',runtime_scope='running_python_stdlib_and_queuetie')
    def bytes_for(self,path):
        for f in self.files:
            if f.path==path:return f.content
        raise KeyError(path)
    def wire_bytes(self):
        raw=_json(dict(schema_version=1,identity=self.identity,files=[dict(path=f.path,content=base64.b64encode(f.content).decode('ascii')) for f in self.files]))
        if len(raw)>ARTIFACT_WIRE_MAX_BYTES:raise ArtifactError('artifact_too_large')
        return raw

def artifact_module(identity,path):
    if identity['source'] in ('file','bundled') and path==identity['provider']+'.py':return identity['entry'],False
    parts=path[:-3].split('/');package=parts[-1]=='__init__'
    if package:parts.pop()
    return '.'.join(parts),package

def _make(identity,files):
    keys={'provider','candidate_id','source','root','project_root','entry','export','declaration','registration','metadata'}
    if type(identity) is not dict or set(identity)!=keys:raise ArtifactError('invalid_artifact_identity')
    if type(identity['provider']) is not str or PROVIDER.fullmatch(identity['provider']) is None:raise ArtifactError('invalid_artifact_identity')
    if identity['source'] not in ('file','bundled','entry_point') or type(identity['registration']) is not dict:raise ArtifactError('invalid_artifact_identity')
    absolute_path(identity['root'])
    if identity['project_root'] is not None:absolute_path(identity['project_root'])
    for key in ('candidate_id','entry','export','declaration'):
        if type(identity[key]) is not str or not identity[key]:raise ArtifactError('invalid_artifact_identity')
    _relative(identity['declaration'])
    if type(files) is not tuple or not 1<=len(files)<=ARTIFACT_MAX_FILES or any(type(f) is not ArtifactFile or type(f.content) is not bytes for f in files):raise ArtifactError('invalid_artifact_files')
    paths=[_relative(f.path) for f in files]
    if paths!=sorted(set(paths)):raise ArtifactError('duplicate_artifact_file')
    if sum(len(f.content) for f in files)>ARTIFACT_MAX_BYTES or any(len(f.content)>ARTIFACT_FILE_MAX_BYTES for f in files):raise ArtifactError('artifact_too_large')
    modules=set()
    for path in paths:
        if any(other.startswith(path+'/') for other in paths):raise ArtifactError('artifact_path_conflict')
        if path.endswith('.py'):
            name,_=artifact_module(identity,path);parts=name.split('.')
            if any(not p.isidentifier() or not p.isascii() for p in parts):raise ArtifactError('invalid_artifact_module')
            if name in modules:raise ArtifactError('artifact_module_conflict')
            if parts[0]=='queuetie' or parts[0] in sys.stdlib_module_names:raise ArtifactError('artifact_runtime_shadow')
            modules.add(name)
    if identity['entry'] not in modules or any(not p.isidentifier() or not p.isascii() for p in identity['export'].split('.')):raise ArtifactError('invalid_artifact_entry')
    return CapturedArtifact(_json(identity),files)

def decode_artifact(raw):
    if type(raw) is not bytes or len(raw)>ARTIFACT_WIRE_MAX_BYTES:raise ArtifactError('artifact_too_large')
    def pairs(items):
        out={}
        for k,v in items:
            if k in out:raise ValueError()
            out[k]=v
        return out
    try:
        data=json.loads(raw.decode('utf-8'),object_pairs_hook=pairs,parse_constant=lambda _:(_ for _ in ()).throw(ValueError()))
        if type(data) is not dict or set(data)!={'schema_version','identity','files'} or type(data['schema_version']) is not int or data['schema_version']!=1 or type(data['files']) is not list or len(data['files'])>ARTIFACT_MAX_FILES:raise ValueError()
        files=[]
        for f in data['files']:
            if type(f) is not dict or set(f)!={'path','content'} or type(f['content']) is not str:raise ValueError()
            files.append(ArtifactFile(f['path'],base64.b64decode(f['content'],validate=True)))
        return _make(data['identity'],tuple(files))
    except (ValueError,TypeError,KeyError,UnicodeError,RecursionError) as error:
        if isinstance(error,ArtifactError):raise
        raise ArtifactError('invalid_artifact_document') from error

def _capture(candidate,project_root):
    candidate={k:v for k,v in candidate.items() if k not in {'disabled','trust'}}
    source=candidate['source'];provider=candidate['provider_id'];root=absolute_path(candidate['root'])
    if source=='bundled' and root!=bundled_provider_directory():raise ArtifactError('not_running_installation')
    if source not in ('bundled','file','entry_point'):raise ArtifactError('unsupported_artifact_source')
    metadata=None
    if source=='entry_point':
        metadata=candidate['distribution']
        if metadata['layout'] not in ('wheel','legacy'):raise ArtifactError('unsupported_installation_layout')
        root=absolute_path(metadata['import_root']);location=absolute_path(metadata['metadata_location'])
        if not location.is_relative_to(root):raise ArtifactError('artifact_outside_root')
        metadata_relative=location.relative_to(root).as_posix()
        entry,export=candidate['registration']['object_target'].split(':')
    else:
        path=absolute_path(candidate['path'])
        if path.parent!=root or path.name!=provider+'.py':raise ArtifactError('artifact_outside_root')
        entry=provider if provider.isidentifier() and provider not in sys.stdlib_module_names and provider!='queuetie' else '_queuetie_provider_'+_hash(provider.encode())[:20]
        export='plugin'
    try:fd=_open_directory_no_follow(root)
    except OSError as error:raise ArtifactError('unsafe_artifact_root') from error
    try:
        initial=os.fstat(fd);observed={};files={}
        if source=='entry_point':
            module_path=entry.replace('.','/')
            package_file=module_path+'/__init__.py'
            package=read_relative(fd,package_file,optional=True);observed[package_file]=package
            entry_file=package_file if package is not None else module_path+'.py'
            declaration=str(PurePosixPath(entry_file).parent/(provider+'.provider.json'))
        else:entry_file=provider+'.py';declaration=provider+'.provider.json'
        declared=read_relative(fd,declaration,maximum=DECLARATION_MAX_BYTES,optional=True);observed[declaration]=declared
        extra=[]
        if declared is not None:
            try:data=decode_json_object(declared,max_bytes=DECLARATION_MAX_BYTES)
            except ResultBoundaryError as error:raise ArtifactError('invalid_artifact_declaration') from error
            if set(data)!={'schema_version','files'} or type(data['schema_version']) is not int or data['schema_version']!=1 or type(data['files']) is not list:raise ArtifactError('invalid_artifact_declaration')
            extra=[_relative(v) for v in data['files']]
            if len(extra)!=len(set(extra)) or len(extra)>ARTIFACT_MAX_FILES:raise ArtifactError('invalid_artifact_declaration')
        def include(name):
            if name in files:return
            raw=read_relative(fd,name)
            if len(files)>=ARTIFACT_MAX_FILES or sum(map(len,files.values()))+len(raw)>ARTIFACT_MAX_BYTES:raise ArtifactError('artifact_too_large')
            files[name]=raw;observed[name]=raw
        if source=='entry_point':
            for receipt in metadata['receipts']:
                name=metadata_relative+'/'+receipt['filename'];raw=read_relative(fd,name,optional=True);observed[name]=raw
                if (None if raw is None else _hash(raw))!=receipt['sha256']:raise ArtifactError('registration_changed')
            if metadata.get('requires_dist') and declared is None:raise ArtifactError('dependency_declaration_required')
        for name in [entry_file,*extra]:
            include(name)
            if name.endswith('.py'):
                parts=name.split('/')
                for i in range(1,len(parts)):
                    initializer='/'.join(parts[:i])+'/__init__.py'
                    value=read_relative(fd,initializer,optional=True);observed[initializer]=value
                    if value is not None:include(initializer)
        if declared is not None:files[declaration]=declared
        for name,raw in observed.items():
            if read_relative(fd,name,maximum=DECLARATION_MAX_BYTES if name==declaration else ARTIFACT_FILE_MAX_BYTES,optional=True)!=raw:raise ArtifactError('artifact_changed')
        verify=_open_directory_no_follow(root)
        try:
            current=os.fstat(verify)
            if (initial.st_dev,initial.st_ino)!=(current.st_dev,current.st_ino):raise ArtifactError('artifact_changed')
        finally:os.close(verify)
    except OSError as error:raise ArtifactError('unsafe_or_unreadable_artifact') from error
    finally:os.close(fd)
    identity=dict(provider=provider,candidate_id=candidate['candidate_id'],source=source,root=str(root),project_root=project_root,entry=entry,export=export,declaration=declaration,registration=candidate,metadata=metadata)
    return _make(identity,tuple(ArtifactFile(p,files[p]) for p in sorted(files)))

def capture_artifact(candidate:RegistryCandidate,*,project_root=None)->CapturedArtifact:
    if type(candidate) is not RegistryCandidate or candidate.identity_conflict:raise ArtifactError('invalid_registry_candidate')
    project=None
    if project_root is not None:
        try:project=str(absolute_path(project_root).resolve(strict=True))
        except OSError as error:raise ArtifactError('invalid_project_root') from error
        if not Path(project).is_dir():raise ArtifactError('invalid_project_root')
    return _capture(candidate.as_dict()['candidate'],project)

def recheck_artifact(artifact:CapturedArtifact)->CapturedArtifact:
    if type(artifact) is not CapturedArtifact:raise ArtifactError('invalid_artifact')
    checked=_make(artifact.identity,artifact.files)
    fresh=_capture(checked.identity['registration'],checked.identity['project_root'])
    if fresh.fingerprint!=checked.fingerprint:raise ArtifactError('artifact_changed')
    return fresh
