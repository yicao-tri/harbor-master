"""Offline adapter plumbing on synthetic source bytes; no scientific execution."""
import hashlib
import importlib.util
import json
from pathlib import Path
import shutil

import pytest
from harbor.models.task.config import TaskConfig
from harbor_master.tasks import adapter as native

ROOT=Path(__file__).resolve().parents[1]
ADAPTER=ROOT/'adapters/automat-public-source-preview'
PACKAGE='automat_public_source_preview'


def load(path):
    spec=importlib.util.spec_from_file_location('public_adapter_test',path);module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module);return module


@pytest.fixture
def source_fixture(tmp_path):
    """Genuine code-only blueprints; deliberately synthetic source validation bytes."""
    copy=tmp_path/'adapter';shutil.copytree(ADAPTER,copy,ignore=shutil.ignore_patterns('__pycache__','*.pyc'))
    pkg=copy/'src'/PACKAGE;manifest=json.loads((pkg/'source-manifest.json').read_text())
    source=tmp_path/'source';source.mkdir();(source/'.hm-pinned').write_text(manifest['source_commit']+'\n')
    for task in manifest['tasks']:
        for item in task['files']:
            payload=('Synthetic adapter-only fixture: '+item['path']).encode()
            item['sha256']=hashlib.sha256(payload).hexdigest();item['bytes']=len(payload)
            if item['path'].endswith('.npy'):
                item['lfs']={'sha256':item['sha256'],'bytes':len(payload)}
                content=f'version https://git-lfs.github.com/spec/v1\noid sha256:{item["sha256"]}\nsize {len(payload)}\n'.encode()
            else:item['lfs']=None;content=payload
            file=source/item['path'];file.parent.mkdir(parents=True,exist_ok=True);file.write_bytes(content)
    (pkg/'source-manifest.json').write_text(json.dumps(manifest))
    return copy,source,load(pkg/'adapter.py'),manifest


def test_actual_adapter_structure_is_standard_and_stdlib_only():
    assert native.structure(ADAPTER)==[]


def test_native_generate_check_digest_and_harbor_schema(source_fixture,tmp_path):
    adapter,source,_,manifest=source_fixture
    before={str(p.relative_to(source)):p.read_bytes() for p in source.rglob('*') if p.is_file()}
    problems,notes,out=native.check(adapter,source,tmp_path/'check',expected=3,sandbox=False)
    assert problems==[] and notes==[] and len(native.digests(out))==3
    for config in out.glob('*/task.toml'):
        TaskConfig.model_validate_toml(config.read_text())
        assert 'production_ready = false' in config.read_text()
    assert before=={str(p.relative_to(source)):p.read_bytes() for p in source.rglob('*') if p.is_file()}
    assert not any(p.suffix in ['.npy','.pt','.pdf'] for p in out.rglob('*'))


def test_selection_limit_overwrite_and_determinism(source_fixture,tmp_path):
    _,source,module,manifest=source_fixture;out=tmp_path/'tasks';name='automat-public-source-0069'
    module.Adapter(out,source,task_ids=[name],limit=1).run();first=native.digests(out)
    assert set(first)=={name}
    with pytest.raises(FileExistsError):module.Adapter(out,source,task_ids=[name]).run()
    module.Adapter(out,source,task_ids=[name],overwrite=True).run()
    assert native.digests(out)==first
    evidence=json.loads((out/name/'adaptation.json').read_text())
    assert evidence['source_commit']==manifest['source_commit'] and evidence['curation_eligible'] is False
    assert evidence['validated_source_artifacts']


@pytest.mark.parametrize('problem',['pin','source_hash','pointer_oid','source_symlink','output_overlap','unsafe_id','negative_limit'])
def test_unsafe_or_unpinned_source_is_rejected(source_fixture,tmp_path,problem):
    _,source,module,manifest=source_fixture;out=tmp_path/'tasks';kwargs={}
    if problem=='pin':(source/'.hm-pinned').write_text('b'*40)
    elif problem=='source_hash':(source/'10/Eval10.ipynb').write_text('corrupt')
    elif problem=='pointer_oid':
        p=source/'10/xlo_test.npy';p.write_text(p.read_text().replace('oid sha256:','oid sha256:0'))
    elif problem=='source_symlink':
        p=source/'10/Eval10.ipynb';copy=tmp_path/'outside';copy.write_bytes(p.read_bytes());p.unlink();p.symlink_to(copy)
    elif problem=='output_overlap':out=source/'generated'
    elif problem=='unsafe_id':kwargs['task_ids']=['../../escape']
    else:kwargs['limit']=-1
    with pytest.raises(ValueError):module.Adapter(out,source,**kwargs).run()


def test_native_git_head_can_be_read_without_git_binary(source_fixture,tmp_path):
    _,source,module,manifest=source_fixture;(source/'.hm-pinned').unlink()
    git=source/'.git';(git/'refs/heads').mkdir(parents=True);(git/'HEAD').write_text('ref: refs/heads/main\n');(git/'refs/heads/main').write_text(manifest['source_commit']+'\n')
    module.Adapter(tmp_path/'tasks',source,limit=1).run()


def test_materialized_lfs_file_also_validates(source_fixture,tmp_path):
    _,source,module,manifest=source_fixture
    path=source/'10/xlo_test.npy';path.write_bytes(b'Synthetic adapter-only fixture: 10/xlo_test.npy')
    module.Adapter(tmp_path/'tasks',source,task_ids=['automat-public-source-0009']).run()
