"""Offline deterministic conversion from a pinned public-author source view."""
import hashlib
import json
from pathlib import Path
import re
import shutil

PACKAGE=Path(__file__).parent
TEMPLATE=PACKAGE/'task-template'
MANIFEST=json.loads((PACKAGE/'source-manifest.json').read_text())


def sha(data):return hashlib.sha256(data).hexdigest()


def checked_file(root,relative):
    path=root/relative
    for part in [path,*path.parents]:
        if part==root.parent:break
        if part.is_symlink():raise ValueError('Source/blueprint path must not contain symlinks: '+relative)
    if not path.is_file():raise ValueError('Missing required source file: '+relative)
    return path


def revision(root):
    marker=root/'.hm-pinned'
    if marker.is_file():return checked_file(root,'.hm-pinned').read_text().strip()
    git=root/'.git'
    if not git.is_dir() or git.is_symlink():raise ValueError('Source needs a trusted .hm-pinned marker or ordinary .git directory')
    head=checked_file(root,'.git/HEAD').read_text().strip()
    if not head.startswith('ref: '):return head
    ref=head[5:]
    if not re.fullmatch(r'refs/[A-Za-z0-9_./-]+',ref) or '..' in Path(ref).parts:raise ValueError('Unsafe Git HEAD ref')
    loose=git/ref
    if loose.is_file():return checked_file(root,'.git/'+ref).read_text().strip()
    packed=git/'packed-refs'
    if packed.is_file():
        for line in checked_file(root,'.git/packed-refs').read_text().splitlines():
            if line and not line.startswith(('#','^')):
                oid,name=line.split(' ',1)
                if name==ref:return oid
    raise ValueError('Pinned Git HEAD ref unavailable; supply native fetch marker')


def source_evidence(root,task):
    evidence={}
    for item in task['files']:
        data=checked_file(root,item['path']).read_bytes();pointer=item.get('lfs')
        if data.startswith(b'version https://git-lfs.github.com/spec/v1\n'):
            if not pointer:raise ValueError('Unexpected LFS pointer for '+item['path'])
            text=data.decode('ascii');oid=re.search(r'^oid sha256:([0-9a-f]{64})$',text,re.M);size=re.search(r'^size ([0-9]+)$',text,re.M)
            if not oid or not size or oid.group(1)!=item['sha256'] or int(size.group(1))!=item['bytes']:raise ValueError('LFS pointer identity mismatch: '+item['path'])
            representation='git-lfs-pointer'
        else:
            if sha(data)!=item['sha256'] or len(data)!=item['bytes']:raise ValueError('Source content mismatch: '+item['path'])
            representation='materialized-public-file'
        evidence[item['path']]={'sha256':item['sha256'],'bytes':item['bytes'],'observed_source_sha256':sha(data),'representation':representation}
    return evidence


def blueprint_files(root):
    if root.is_symlink():raise ValueError('Blueprint root must not be a symlink')
    files=[]
    for path in sorted(root.rglob('*')):
        if path.is_symlink() or not(path.is_dir() or path.is_file()):raise ValueError('Unsafe blueprint file')
        if path.is_file() and '__pycache__' not in path.parts and path.suffix!='.pyc':files.append(path)
    return files


class Adapter:
    def __init__(self,output_dir,source_dir,limit=None,overwrite=False,task_ids=None,**kwargs):
        self.output_dir=Path(output_dir);self.source_dir=Path(source_dir)
        self.limit=limit;self.overwrite=overwrite;self.task_ids=task_ids

    def run(self):
        if self.source_dir.is_symlink() or self.output_dir.is_symlink():raise ValueError('Source/output root must not be symlinks')
        source=self.source_dir.resolve();output=self.output_dir.resolve();template=TEMPLATE.resolve()
        for protected in [source,template]:
            if protected==output or protected in output.parents or output in protected.parents:raise ValueError('Unsafe source/template/output overlap')
        if self.limit is not None and (isinstance(self.limit,bool) or not isinstance(self.limit,int) or self.limit<0):raise ValueError('limit must be a nonnegative integer')
        if revision(source)!=MANIFEST['source_commit']:raise ValueError('Source commit does not match the pinned public author release')
        tasks=sorted(MANIFEST['tasks'],key=lambda t:t['task_name']);available={t['task_name'] for t in tasks}
        if self.task_ids is not None:
            wanted=set(self.task_ids)
            if wanted-available:raise ValueError('Unknown preview task IDs: '+', '.join(sorted(wanted-available)))
            tasks=[t for t in tasks if t['task_name'] in wanted]
        if self.limit is not None:tasks=tasks[:self.limit]
        prepared=[]
        for task in tasks:
            name=task['task_name'];target=output/name
            if target.is_symlink():raise ValueError('Output task must not be a symlink')
            if target.exists() and not self.overwrite:raise FileExistsError(target)
            evidence=source_evidence(source,task);blueprint=TEMPLATE/'variants'/name
            files=blueprint_files(blueprint)
            if not files:raise ValueError('Missing task blueprint')
            prepared.append((task,target,evidence,blueprint,files))
        for task,target,evidence,blueprint,files in prepared:
            if target.exists():shutil.rmtree(target)
            target.mkdir(parents=True)
            for file in files:
                dest=target/file.relative_to(blueprint);dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes(file.read_bytes())
            provenance={'adapter_schema':1,'variant_id':'automat-public-source-preview','task_id':task['task_name'],
                        'source_repository':MANIFEST['repository'],'source_commit':MANIFEST['source_commit'],
                        'validated_source_artifacts':evidence,'asset_license_status':'unspecified; no redistribution grant asserted',
                        'evaluation_status':'public-source-preview-review-required','production_ready':False,'curation_eligible':False,
                        'upstream_original_automat_parity_established':False}
            (target/'adaptation.json').write_text(json.dumps(provenance,sort_keys=True,indent=2)+'\n')
