"""Worker-only loading of reviewed bytes; a normal-import guard, not a sandbox."""
from __future__ import annotations
import hashlib
import importlib
from importlib.machinery import ModuleSpec,SourceFileLoader
from importlib.util import spec_from_loader
import os
from pathlib import Path
import stat
import sys
import tempfile
from .provider_artifacts import ArtifactError,ARTIFACT_WIRE_MAX_BYTES,decode_artifact,artifact_module

class UnapprovedDependencyError(ImportError):pass

class _CapturedLoader(SourceFileLoader):
    def __init__(self,name,path,source,files):
        super().__init__(name,str(path));self.source=source;self.files=files
    def get_code(self,fullname):return compile(self.source,self.path,'exec',dont_inherit=True)
    def get_data(self,path):
        try:return self.files[str(Path(path))]
        except KeyError as error:raise FileNotFoundError(path) from error

class _ArtifactFinder:
    def __init__(self,root,artifact):
        self.root=root;self.modules={};self.namespaces=set()
        self.files={str(root/f.path):f.content for f in artifact.files}
        for f in artifact.files:
            if not f.path.endswith('.py'):continue
            name,package=artifact_module(artifact.identity,f.path)
            self.modules[name]=(f,package)
            parts=name.split('.')
            for i in range(1,len(parts)):self.namespaces.add('.'.join(parts[:i]))
        if any(n in sys.modules for n in self.modules):raise ArtifactError('artifact_module_conflict')
        if any(n in self.modules and not self.modules[n][1] for n in self.namespaces):raise ArtifactError('artifact_module_conflict')
    def find_spec(self,fullname,path=None,target=None):
        if fullname in self.modules:
            f,package=self.modules[fullname]
            return spec_from_loader(fullname,_CapturedLoader(fullname,self.root/f.path,f.content,self.files),is_package=package)
        if fullname in self.namespaces:
            spec=ModuleSpec(fullname,loader=None,is_package=True)
            spec.submodule_search_locations=[str(self.root/Path(*fullname.split('.')))];return spec
        top=fullname.split('.')[0]
        if top=='queuetie' or top in sys.stdlib_module_names:return None
        raise UnapprovedDependencyError('provider attempted an undeclared dependency')

def load_artifact(target):
    fd=os.open(target.target,os.O_RDONLY|os.O_NONBLOCK|os.O_NOFOLLOW|os.O_CLOEXEC)
    with os.fdopen(fd,'rb') as stream:
        s=os.fstat(stream.fileno())
        if not stat.S_ISREG(s.st_mode) or s.st_size>ARTIFACT_WIRE_MAX_BYTES:raise ArtifactError('invalid_artifact_document')
        raw=stream.read(ARTIFACT_WIRE_MAX_BYTES+1)
    if len(raw)>ARTIFACT_WIRE_MAX_BYTES or hashlib.sha256(raw).hexdigest()!=target.sha256:raise ArtifactError('artifact_changed')
    artifact=decode_artifact(raw)
    if artifact.identity['provider']!=target.provider_id:raise ArtifactError('provider_identity_mismatch')
    root=Path(tempfile.mkdtemp(prefix='captured-',dir=os.getcwd()))
    for f in artifact.files:
        p=root/f.path;p.parent.mkdir(parents=True,exist_ok=True,mode=0o700)
        with p.open('xb') as stream:stream.write(f.content)
        p.chmod(0o400)
    sys.meta_path.insert(0,_ArtifactFinder(root,artifact))
    return importlib.import_module(artifact.identity['entry']),artifact.identity['export']
