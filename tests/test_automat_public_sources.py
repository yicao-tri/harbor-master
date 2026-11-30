"""Public-source evidence cannot be inferred from gated local access or a flag."""
import copy
import hashlib
import importlib.util
import io
import json
from pathlib import Path
from types import SimpleNamespace

import pytest

ROOT=Path(__file__).resolve().parents[1]


def module(name,path):
    spec=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m


public=module('public_sources',ROOT/'tools/automat_public_sources.py')
fetcher=module('public_fetcher',ROOT/'adapters/automat-public-source/fetch_public.py')
source_verify=module('public_source_verify',ROOT/'adapters/automat-public-source/verify_sources.py')


def pointer(data):return f'version https://git-lfs.github.com/spec/v1\noid sha256:{hashlib.sha256(data).hexdigest()}\nsize {len(data)}\n'.encode()


def test_anonymous_lfs_payload_is_hash_verified():
    blob=b'public source bytes';p=pointer(blob);calls=[]
    def get(url):calls.append(url);return p if 'raw.githubusercontent' in url else blob
    sha=hashlib.sha1(b'blob '+str(len(p)).encode()+b'\0'+p).hexdigest()
    data,row=public.public_artifact(SimpleNamespace(get=get),'a'*40,'26/data.npy',sha)
    assert data==blob and row['anonymous_http_200']
    assert len(calls)==2 and calls[-1].startswith('https://media.githubusercontent.com/')


def test_lfs_mismatched_bytes_cannot_pass():
    p=pointer(b'expected')
    with pytest.raises(ValueError,match='LFS payload mismatch'):
        public.public_artifact(SimpleNamespace(get=lambda url:p if 'raw.githubusercontent' in url else b'forged'),'a'*40,'26/data.npy')


def test_git_blob_identity_is_checked():
    with pytest.raises(ValueError,match='Git blob identity'):
        public.public_artifact(SimpleNamespace(get=lambda url:b'wrong'),'a'*40,'26/code.py','0'*40)


def test_malformed_lfs_pointer_is_not_treated_as_data():
    with pytest.raises(ValueError):public.parse_lfs(b'version https://git-lfs.github.com/spec/v1\nsize 4\n')


def test_anonymous_transport_ignores_account_environment(monkeypatch):
    monkeypatch.setenv('HF_TOKEN','synthetic-hf-secret');monkeypatch.setenv('GH_TOKEN','synthetic-github-secret')
    requests=[]
    class Response(io.BytesIO):status=200
    def open(request,timeout):requests.append(request);return Response(b'ok')
    client=public.AnonymousHTTP();client.opener=SimpleNamespace(open=open)
    assert client.get('https://raw.githubusercontent.com/a/b/commit/file')==b'ok'
    headers={key.lower():value for key,value in requests[0].header_items()}
    assert 'authorization' not in headers and 'cookie' not in headers
    assert 'synthetic' not in str(headers)


def test_download_budget_fails_closed():
    class Response(io.BytesIO):status=200
    client=public.AnonymousHTTP(max_bytes=3);client.opener=SimpleNamespace(open=lambda req,timeout:Response(b'too large'))
    with pytest.raises(ValueError,match='budget'):client.get('https://raw.githubusercontent.com/a/b/commit/file')


@pytest.fixture
def receipt():return json.loads((ROOT/'docs/automat/public-source/anonymous-audit.json').read_text())


def test_all_public_assets_do_not_imply_redistribution_licence(receipt):
    entry=public.variant_entry(receipt)
    assert entry['access']=='public' and entry['curation_eligible'] is False
    assert entry['asset_redistribution_rights']=='not_established'
    assert entry['license']!='MIT'
    assert receipt['rights_cleared_for_redistribution'] is False


@pytest.mark.parametrize('attack',['missing_artifact','unpinned','not_downloaded','unsafe_namespace'])
def test_stage_refuses_incomplete_or_unproven_source(receipt,attack):
    if attack=='missing_artifact':receipt['tasks'][0]['files'].pop()
    elif attack=='unpinned':receipt['source_commit']='main'
    elif attack=='not_downloaded':receipt['tasks'][0]['files'][0]['anonymous_http_200']=False
    else:receipt['tasks'][0]['task_name']='../../escape'
    with pytest.raises(ValueError):public.variant_entry(receipt)


def test_staged_pack_contains_only_code_and_manifests(receipt,tmp_path,monkeypatch):
    monkeypatch.delenv('HF_TOKEN',raising=False);monkeypatch.delenv('GH_TOKEN',raising=False)
    output=tmp_path/'public-tasks';public.stage(receipt,output)
    assert not any(p.suffix in ['.npy','.pt','.pdf'] for p in output.rglob('*'))
    for task in receipt['tasks']:
        root=output/task['task_name']
        assert not (root/'environment/agent_view').exists()
        docker=(root/'environment/Dockerfile').read_text()
        assert 'fetch_public.py' in docker and 'huggingface.co' not in docker
        assert (root/'tests/source-manifest.json').read_bytes()==(root/'environment/source-manifest.json').read_bytes()
        assert 'verify_sources.py' in (root/'tests/test.sh').read_text()


def test_source_tampering_rejected(tmp_path):
    p=tmp_path/'assets/input.npy';p.parent.mkdir();p.write_bytes(b'original')
    manifest={'files':[{'destination':'assets/input.npy','bytes':8,'sha256':hashlib.sha256(b'original').hexdigest()}]}
    source_verify.verify(manifest,tmp_path)
    p.write_bytes(b'changed!')
    with pytest.raises(ValueError,match='modified'):source_verify.verify(manifest,tmp_path)


def test_fetcher_rejects_gated_or_unknown_hosts(tmp_path):
    manifest={'files':[{'url':'https://huggingface.co/gated/data','destination':'data','bytes':1,'sha256':'0'*64}]}
    with pytest.raises(ValueError,match='host'):fetcher.fetch(manifest,tmp_path)
