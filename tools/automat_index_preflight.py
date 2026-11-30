"""Read-only qualification of an actual target index; never signs or publishes.

GitHub repository permission, signed curation contributor membership, task-store
permission and scientific eligibility are separate gates. No token is serialized.
"""
import argparse
from dataclasses import asdict
import hashlib
import json
from pathlib import Path
import subprocess

from harbor_master import ledger, skills
from harbor_master.core import config, keys
from harbor_master.tasks import checks

ENTRY = dict(id='automat', name='AutoMat', description='Claim-level reproduction of computational materials science papers',
             github='https://github.com/JHU-CLSP/AutoMat', ref='c16a60b0a65ef065ba4715a4e8146baf95327c92',
             commit='c16a60b0a65ef065ba4715a4e8146baf95327c92', version='2026-06-15', released='2026-06-15',
             paper='https://arxiv.org/abs/2605.00803', tasks='claims', task_count=74, format='other',
             access='gated', grading='llm_judge', solutions='some', task_kind='agentic', license='CC-BY-4.0')


def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()


def inspect(index, source, github_login='yicao-elina', live=False):
    cfg=config.load(index)
    people=ledger.load_contributors(index)
    eligible=any(p.get('github')==github_login and ledger.can_contribute(p) for p in people)
    observed=checks.run(ENTRY,source,cfg,simulate=True)
    # simulate=True skips only image-registry requests in this cheap checker. It
    # does not use mocked answers: each included check reads the actual protocol.
    failed=[c.key for c in observed if c.failed]
    missing=skills.missing(index/'skills')
    wrong=skills.problems(index/'skills')
    blockers=[]
    if not eligible:blockers.append('signed_contributor_membership_missing')
    blockers += ['benchmark_check:'+key for key in failed]
    if missing or wrong:blockers.append('index_skill_compatibility')
    if not cfg.triage.allow_llm_judge_verifier:blockers.append('original_llm_judge_not_allowed_by_target_protocol')
    if not keys.get('OPENROUTER_API_KEY'):blockers.append('decision_tier_credential_missing')
    result={'schema_version':1,'target_repository':'https://github.com/Open-SSI/index.git',
            'github_login_expected':github_login,'contributor_entry_registered':eligible,
            'formal_readiness_scope':'admission prerequisites only; scientific task eligibility is not assessed',
            'task_scientific_eligibility':'not_assessed',
            'protocol_file_sha256':sha(index/'protocol.toml'),'computed_protocol':cfg.protocol,
            'benchmark_entry':ENTRY,'actual_code_checks':[asdict(c) for c in observed],
            'image_registry_checks':'not run by this admission-only audit',
            'missing_skill_paths':missing,'invalid_skill_details':wrong,
            'target_limits':{'allow_llm_judge_verifier':cfg.triage.allow_llm_judge_verifier,
                             'build_seconds':cfg.triage.max_build_seconds,'verifier_seconds':cfg.triage.max_verifier_seconds,
                             'oracle_minutes':cfg.triage.max_verify_minutes,'agent_hours':cfg.difficulty.max_agent_hours},
            'blockers':blockers,'formal_curation_ready':not blockers,'mutations_performed':False,
            'interpretation':'actual local target-index checks; not an accepted benchmark, signed verdict or task-store upload'}
    if not live:
        result['blockers'].append('live_repository_and_store_access_not_checked')
        result['formal_curation_ready']=False
    if live:
        gh='/Users/yicao/.local/bin/gh-rsi'
        login=subprocess.run([gh,'api','user','--jq','.login'],check=True,capture_output=True,text=True).stdout.strip()
        if login!=github_login:raise ValueError('Wrong authenticated GitHub account')
        details=json.loads(subprocess.run([gh,'api','repos/Open-SSI/index','--jq','{full_name,private,permissions}'],check=True,capture_output=True,text=True).stdout)
        if not (details.get('permissions') or {}).get('push'):
            result['blockers'].append('github_repository_push_permission_missing')
        result['github_repository_access']=details
        result['github_login_verified']=login
        result['index_commit']=subprocess.run(['git','-C',str(index),'rev-parse','HEAD'],check=True,capture_output=True,text=True).stdout.strip()
        try:
            from huggingface_hub import HfApi
            HfApi().auth_check(cfg.about.tasks,repo_type='dataset',write=True)
            result['task_store_write_permission']='verified_without_mutation'
        except Exception as exc:
            result['task_store_write_permission']='unverified_or_refused:'+type(exc).__name__
            result['blockers'].append('task_store_write_permission_not_verified')
        result['formal_curation_ready']=not result['blockers']
    return result


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--index-dir',type=Path,required=True)
    p.add_argument('--source-dir',type=Path,required=True);p.add_argument('--output',type=Path,required=True);p.add_argument('--live-access-checks',action='store_true')
    a=p.parse_args()
    if a.output.exists():p.error('Use a fresh receipt path')
    result=inspect(a.index_dir,a.source_dir,live=a.live_access_checks)
    a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps({'formal_curation_ready':result['formal_curation_ready'],'blockers':result['blockers'],'receipt':str(a.output)}))
if __name__=='__main__':main()
