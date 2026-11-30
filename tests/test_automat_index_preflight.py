"""Actual policy/contributor checks use local fixtures and never contact services."""
import importlib.util
import json
from pathlib import Path
import tomllib

import pytest
import tomli_w

ROOT=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location('automat_index_preflight',ROOT/'tools/automat_index_preflight.py')
preflight=importlib.util.module_from_spec(spec);spec.loader.exec_module(preflight)


@pytest.fixture
def no_services(monkeypatch):
    def forbidden(*args,**kwargs):raise AssertionError('Admission-only fixture must not invoke external service')
    monkeypatch.setattr(preflight.subprocess,'run',forbidden)
    monkeypatch.setattr(preflight.keys,'get',lambda key:None)


def test_authorized_local_download_does_not_make_gated_benchmark_public(workspace,tmp_path,ident,no_services):
    source=tmp_path/'authorized-source';source.mkdir();(source/'README.md').write_text('Locally downloaded by an authorized operator')
    result=preflight.inspect(workspace,source,github_login=ident.github,live=False)
    access=next(check for check in result['actual_code_checks'] if check['key']=='access')
    assert access['status']=='fail'
    assert 'benchmark_check:access' in result['blockers']
    assert not result['formal_curation_ready']
    assert result['mutations_performed'] is False
    assert result['task_scientific_eligibility'] == 'not_assessed'
    assert any('live' in blocker for blocker in result['blockers'])
    assert all(check['key']!='images' for check in result['actual_code_checks'])


def test_github_handle_absence_is_not_contributor_membership(workspace,tmp_path,no_services):
    result=preflight.inspect(workspace,tmp_path,github_login='not-on-contributor-list',live=False)
    assert result['contributor_entry_registered'] is False
    assert 'signed_contributor_membership_missing' in result['blockers']


def test_handle_without_signing_key_is_not_eligible(workspace,tmp_path,no_services):
    path=workspace/'contributors.toml';people=tomllib.loads(path.read_text())['contributor']
    people.append({'github':'candidate','name':'Candidate','key':''})
    path.write_text(tomli_w.dumps({'contributor':people}))
    result=preflight.inspect(workspace,tmp_path,github_login='candidate',live=False)
    assert not result['contributor_entry_registered']
    assert 'signed_contributor_membership_missing' in result['blockers']


def test_complete_entry_satisfies_entry_membership_but_not_scientific_policy(workspace,tmp_path,ident,no_services):
    result=preflight.inspect(workspace,tmp_path,github_login=ident.github,live=False)
    assert result['contributor_entry_registered'] is True
    assert 'signed_contributor_membership_missing' not in result['blockers']
    assert 'benchmark_check:access' in result['blockers']
    assert 'original_llm_judge_not_allowed_by_target_protocol' in result['blockers']
    assert result['target_limits']['allow_llm_judge_verifier'] is False


def test_allowed_llm_policy_still_cannot_override_gated_access(workspace,tmp_path,ident,no_services):
    path=workspace/'protocol.toml';protocol=tomllib.loads(path.read_text())
    protocol['triage']['allow_llm_judge_verifier']=True
    path.write_text(tomli_w.dumps(protocol))
    result=preflight.inspect(workspace,tmp_path,github_login=ident.github,live=False)
    assert 'original_llm_judge_not_allowed_by_target_protocol' not in result['blockers']
    assert 'benchmark_check:access' in result['blockers']
    assert result['formal_curation_ready'] is False


def test_credential_is_represented_only_as_presence(workspace,tmp_path,ident,no_services,monkeypatch):
    secret='synthetic-secret-value-never-serialize'
    monkeypatch.setattr(preflight.keys,'get',lambda key:secret if key=='OPENROUTER_API_KEY' else None)
    result=preflight.inspect(workspace,tmp_path,github_login=ident.github,live=False)
    assert 'decision_tier_credential_missing' not in result['blockers']
    assert secret not in json.dumps(result)
