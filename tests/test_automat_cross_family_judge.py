"""Cross-family evidence isolation and no-inference admission controls."""
import asyncio
import importlib.util
import json
from pathlib import Path
import shlex

import pytest

ROOT=Path(__file__).resolve().parents[1]


def load(path,name):
    spec=importlib.util.spec_from_file_location(name,path);module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module);return module


helper=load(ROOT/'tools/automat_cross_family_judge.py','cross_judge_test')
policy=load(ROOT/'docs/automat/judge-parity/hardened_runtime.py','cross_policy_test')


def test_case_specific_roots_cannot_read_the_other_family(tmp_path):
    for name in ['claim','claim-second','submissions/s01','submissions/s02']:(tmp_path/name).mkdir(parents=True)
    row={'claim_subdir':'claim','id':'s01'}
    p=helper.policy_for(tmp_path,row,{'docker_image':'sha256:'+'a'*64,'docker_host':'unix:///tmp/nonexistent-test'},policy)
    allow=asyncio.run(p.hook({'tool_name':'Read','tool_input':{'file_path':str(tmp_path/'claim/claim.txt')}},'test',{}))
    deny=asyncio.run(p.hook({'tool_name':'Read','tool_input':{'file_path':str(tmp_path/'claim-second/claim.txt')}},'test',{}))
    assert allow['hookSpecificOutput']['permissionDecision']=='allow'
    assert deny['hookSpecificOutput']['permissionDecision']=='deny'


def test_bash_metacharacters_remain_one_container_argument(tmp_path):
    p=policy.ReadonlyPolicy(tmp_path/'claim',tmp_path/'submission','sha256:'+'a'*64,'unix:///tmp/test')
    command='printf "%s" "$(cat /etc/passwd)"; touch /tmp/forbidden-host-file'
    arguments=shlex.split(p.bash(command))
    assert arguments[-1]==command
    assert arguments[arguments.index('--network')+1]=='none'
    assert '--read-only' in arguments and '--cap-drop' in arguments


def test_missing_preflight_stops_before_a_model_call(tmp_path):
    with pytest.raises(ValueError,match='preflight'):
        helper.require_preflight(tmp_path,{})


@pytest.fixture
def preflight(tmp_path):
    c={'policy_sha256':'expected','cases':[{'id':'s01'},{'id':'s02'}]}
    (tmp_path/'contract.json').write_text(json.dumps(c))
    v={'torch':'2.6.0+cpu','numpy':'2.2.6','sklearn':'1.6.1','pandas':'2.2.3','matplotlib':'3.10.3'}
    p={'real_container_controls_passed':True,'strict_mcp_only_original_evaluation':True,'cli_hooks_applied':True,'cli_hook_on_failure_supported':True,'sdk_registered_callback_negative_control':True,'model_queries':0,'strict_mcp_server_count':1,'policy_sha256':'expected','frozen_contract_sha256':helper.sha(tmp_path/'contract.json'),'family_controls':[{'id':id,'correct_claim_readable':True,'other_family_native_read_denied':True,'scientific_dependencies':v} for id in ['s01','s02']]}
    return tmp_path,c,p


def test_positive_admission_requires_both_family_controls(preflight):
    root,c,p=preflight;(root/'preflight.json').write_text(json.dumps(p));helper.require_preflight(root,c)


@pytest.mark.parametrize('defect',['connector','no_hook','missing_dependency','stale_contract','second_family_absent'])
def test_unsafe_runtime_receipt_cannot_authorize_model_execution(preflight,defect):
    root,c,p=preflight
    if defect=='connector':p['strict_mcp_server_count']=2
    elif defect=='no_hook':p['sdk_registered_callback_negative_control']=False
    elif defect=='missing_dependency':p['family_controls'][1]['scientific_dependencies']['sklearn']='missing'
    elif defect=='stale_contract':p['frozen_contract_sha256']='modified'
    else:p['family_controls']=p['family_controls'][:1]
    (root/'preflight.json').write_text(json.dumps(p))
    with pytest.raises(ValueError):helper.require_preflight(root,c)
