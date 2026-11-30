"""Consolidate phase2 receipts without rewriting their recorded outcomes.

Private-raw mode rehashes snapshots, results, artifacts, source downloads and
native traces. Additional trace/tree hashes are post-hoc observations, not launch
attestations. Original-judge and long-compute gates have separate validators.
"""
import argparse
from collections import Counter
import csv
from datetime import datetime, timezone
import hashlib
import json
import math
import re
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
CANONICAL={'automat-0053','automat-0069'}
PUBLIC={'automat-public-source-0009','automat-public-source-0053','automat-public-source-0069'}
SOURCE_FILES={
 '0009':{'10/Eval10.ipynb','10/xlo_test.npy','10/ylo_test1.npy'},
 '0069':{'26/Eval26.ipynb','26/checkpoint/model-211.pt','26/xlo_test.npy','26/ylo_test.npy'},
 '0053':{'11/Eval11.ipynb','11/checkpoint/model-87.pt','11/checkpoint/model-298.pt','11/xlo_test.npy','11/ylo_test.npy'},
}
INPUTS={
 'canonical':'docs/automat/phase2/run-receipt.json',
 'public':'docs/automat/phase2/public-build-receipt.json',
 'replay':'docs/automat/phase2/agent-replay-receipt.json',
 'canonical_contract':'docs/automat/phase2/experiment-contract.json',
 'public_contract':'docs/automat/phase2/public-build-contract.json',
 'source':'docs/automat/public-source/anonymous-audit.json',
 'variant':'docs/automat/public-source/variant-entry.json',
 'original_access':'docs/automat/phase2/target-index-preflight-v2.json',
}


def require(condition,message):
    if not condition:raise ValueError(message)


def sha(path):
    require(path.is_file(),'Missing file: '+str(path))
    h=hashlib.sha256()
    with path.open('rb') as stream:
        for block in iter(lambda:stream.read(1024*1024),b''):h.update(block)
    return h.hexdigest()


def digest_dir(path):
    """Same content/path hash as Harbor-Master's frozen-task model."""
    require(path.is_dir(),'Missing raw task snapshot: '+str(path))
    h=hashlib.sha256()
    for file in sorted(p for p in path.rglob('*') if p.is_file() and '__pycache__' not in p.parts):
        require(not file.is_symlink(),'Symlink in frozen task snapshot')
        h.update(str(file.relative_to(path)).encode());h.update(bytes.fromhex(sha(file)))
    return h.hexdigest()


def inventory(path):
    require(path.is_dir(),'Missing private raw directory: '+str(path))
    rows={}
    for file in sorted(path.rglob('*')):
        require(not file.is_symlink(),'Symlink in private raw inventory')
        if file.is_file():rows[file.relative_to(path).as_posix()]={'sha256':sha(file),'bytes':file.stat().st_size}
    return rows


def raw_path(path,root):
    path=Path(path).resolve();root=Path(root).resolve()
    require(path.is_relative_to(root),'Private raw path escapes its recorded root')
    return path


def finite_reward(value):return isinstance(value,(int,float)) and not isinstance(value,bool) and math.isfinite(value)


def trial_matrix(receipt,tasks,oracle_count,model_count,group):
    trials=receipt.get('trials',[])
    require(set(receipt.get('task_digests',{}))==tasks,group+': task roster mismatch')
    expected={(task,agent,attempt) for task in tasks for agent,count in [('oracle',oracle_count),('nop',1),('codex',model_count)] for attempt in range(1,count+1)}
    actual=[(t.get('task'),t.get('agent'),t.get('attempt')) for t in trials]
    require(len(actual)==len(expected) and set(actual)==expected,group+': missing, duplicate or unplanned trial slots')
    summary=[]
    for t in trials:
        require(isinstance(t.get('attempt'),int) and not isinstance(t['attempt'],bool),'Trial attempt index must be an integer')
        require(t.get('status')=='terminal',group+': unfinished attempt')
        error=t.get('error');reward=t.get('reward');valid=not bool(error)
        if t['agent'] in ('oracle','nop'):
            require(valid,group+': reference/no-op qualification has infrastructure error')
            require(finite_reward(reward),group+': nonnumeric reference/no-op reward')
            require(reward==(1.0 if t['agent']=='oracle' else 0.0),group+': reference/no-op qualification outcome failed')
        elif valid:
            # A genuine model scientific failure is valid data, never a reason to
            # reject or silently replace a prespecified model attempt.
            require(finite_reward(reward) and reward in (0,1),group+': invalid binary model reward')
        if valid:
            verification=t.get('verification') or {}
            require(verification.get('status')==('pass' if reward==1 else 'fail'),group+': reward/verification disagreement')
            require(verification.get('curation_eligible') is False,group+': trial may not assert curation admission')
        summary.append({'cohort':group,'task':t['task'],'agent':t['agent'],'attempt':t['attempt'],
                        'reward':reward,'valid_opportunity':valid,'infrastructure_error':bool(error),
                        'scientific_outcome':'not_assessed' if not valid else 'pass' if reward==1 else 'fail',
                        'harbor_cost_usd_estimate':(t.get('usage') or {}).get('cost_usd')})
    require(receipt.get('curation_eligible') is False,group+': receipt may not assert curation admission')
    return summary


def validate_trial_raw(t,root):
    job=raw_path(t['job'],root)
    require(sha(job/'result.json')==t['job_sha256'],'Raw job result changed: '+job.name)
    files=list(job.glob('*/result.json'))
    require(len(files)==1,'Expected exactly one trial result: '+job.name)
    trial=files[0].parent
    require(sha(files[0])==t['trial_sha256'],'Raw trial result changed: '+job.name)
    actual=json.loads(files[0].read_text())
    require(bool(actual.get('exception_info'))==bool(t.get('error')),'Raw exception/receipt disagreement')
    if not t.get('error'):
        reward=(actual.get('verifier_result') or {}).get('rewards',{}).get('reward')
        require(reward==t['reward'],'Raw reward/receipt disagreement')
    artifacts=inventory(trial/'artifacts')
    recorded=t.get('artifacts',{})
    require(set(artifacts)==set(recorded),'Artifact inventory missing or unrecorded files: '+job.name)
    for name,expected in recorded.items():require(artifacts[name]['sha256']==expected,'Raw artifact changed: '+name)
    verifier=trial/'verifier/verification.json'
    if t.get('verification') is not None:require(json.loads(verifier.read_text())==t['verification'],'Raw verifier report changed')
    # Includes config, lock, logs, native sessions, image traces and verifier files.
    # These hashes are derived now; they do not pretend to have been bound at launch.
    return {'job':str(job),'trial_directory':trial.name,'files':inventory(job)}


def validate_sources(source,raw):
    require(source.get('variant_id')=='automat-public-source-preview','Wrong public variant identity')
    require(source.get('all_required_artifacts_public') is True and source.get('contains_gated_downloads') is False,'Public-source scope not established')
    require(source.get('rights_cleared_for_redistribution') is False,'Anonymous availability may not imply redistribution rights')
    require(source.get('curation_eligible') is False,'Public source audit may not assert curation admission')
    require(bool(re.fullmatch('[0-9a-f]{40}',source.get('source_commit',''))),'Public author source not commit-pinned')
    tasks=source.get('tasks',[])
    require({t.get('task_name') for t in tasks}==PUBLIC and len(tasks)==3,'Public source task roster mismatch')
    binary=[];derived=[]
    for task in tasks:
        require(task.get('all_required_source_artifacts_anonymously_downloaded') is True,'Missing anonymous artifact evidence')
        require(task.get('task_name')=='automat-public-source-'+task.get('task_suffix',''),'Public task suffix mismatch')
        require({f['path'] for f in task['files']}==SOURCE_FILES.get(task.get('task_suffix')),'Required public artifact roster mismatch')
        for f in task['files']:
            expected_urls={f"https://raw.githubusercontent.com/ashargh1/LLM/{source['source_commit']}/{f['path']}",f"https://media.githubusercontent.com/media/ashargh1/LLM/{source['source_commit']}/{f['path']}"}
            require(f.get('url') in expected_urls,'Public artifact URL not an anonymously audited pinned author URL')
            require(f.get('anonymous_http_200') is True and f.get('commit')==source['source_commit'],'Unverified/unpinned public artifact')
            if f.get('role')!='public_author_notebook':binary.append(f)
            if source.get('canonical_comparison_requested') and f.get('role')!='public_author_notebook':require(f.get('canonical_byte_equal') is True,'Public/canonical binary mismatch')
            if raw:
                rel=Path(*Path(f['path']).parts[1:]);p=raw_path(Path(source['raw_cache'])/'downloads'/task['task_suffix']/rel,source['raw_cache'])
                require(sha(p)==f['sha256'] and p.stat().st_size==f['bytes'],'Public anonymous cache bytes changed')
                derived.append({'path':str(p),'sha256':sha(p),'bytes':p.stat().st_size})
        paper=task['paper']
        require(bool(re.fullmatch(r'\d{4}\.\d{4,5}v\d+',paper.get('arxiv',''))) and paper.get('url')=='https://arxiv.org/pdf/'+paper.get('arxiv',''),'OA paper URL must identify an exact version')
        require(paper.get('anonymous_http_200') is True,'OA paper was not anonymously verified')
        if raw:
            p=raw_path(Path(source['raw_cache'])/'downloads'/task['task_suffix']/(paper['arxiv']+'.pdf'),source['raw_cache'])
            require(sha(p)==paper['sha256'] and p.stat().st_size==paper['bytes'],'Public OA paper cache changed')
            derived.append({'path':str(p),'sha256':sha(p),'bytes':p.stat().st_size})
    require(len(binary)==9,'Expected nine public binary assets')
    requests=source.get('anonymous_requests',[]);require(bool(requests),'Anonymous request evidence absent')
    require(all(r.get('status')==200 and r.get('authorization_header_sent') is False and r.get('cookies_sent') is False for r in requests),'Anonymous access claim inconsistent')
    return {'binary_assets':9,'canonical_binary_byte_matches':9 if source.get('canonical_comparison_requested') else None,'private_files_rehashed':derived}


def validate(project=ROOT,require_private_raw=False):
    project=Path(project).resolve();paths={key:project/rel for key,rel in INPUTS.items()}
    data={key:json.loads(path.read_text()) for key,path in paths.items()}
    canonical=data['canonical'];public=data['public'];replay=data['replay']
    summary=trial_matrix(canonical,CANONICAL,3,1,'canonical')+trial_matrix(public,PUBLIC,1,0,'public-source-preview')
    for group,contract in [('canonical','canonical_contract'),('public','public_contract')]:
        require(data[group]['contract_sha256']==sha(paths[contract]),'Contract changed: '+group)
        require(data[group]['task_digests']==data[contract]['task_digests'],'Contract/task digest disagreement')
    require(replay.get('source_receipt_sha256')==sha(paths['canonical']),'Replay does not bind the canonical source receipt')
    require(replay.get('network')=='none' and replay.get('credentials_mounted') is False,'Agent replay isolation claim changed')
    require(replay.get('curation_eligible') is False,'Replay cannot assert curation admission')
    replays=replay.get('replays',[])
    require(len(replays)==2 and {r['task'] for r in replays}==CANONICAL,'Expected two distinct submitted-code replays')
    model_trials={t['task']:t for t in canonical['trials'] if t['agent']=='codex'}
    replay_rows=[]
    for r in replays:
        original=model_trials[r['task']]['artifacts']
        require(r.get('input_analysis_reused') is True,'Submitted analysis must be identified as reused input')
        require(set(r['regenerated_files'])=={'predictions.npz','result.json','report.md'},'Unexpected replay output contract')
        require(set(r['output_sha256'])==set(r['byte_identity'])==set(r['regenerated_files'])|{'analysis.py'},'Replay hash coverage incomplete')
        require(r['source_analysis_sha256']==original['app/output/analysis.py'],'Replay analysis differs from actual submitted program')
        for name,digest in r['output_sha256'].items():
            identical=digest==original['app/output/'+name]
            require(r['byte_identity'][name] is identical,'Replay byte-identity statement inconsistent')
            if require_private_raw:
                p=raw_path(Path(replay['private_raw_root'])/r['task']/name,replay['private_raw_root'])
                require(sha(p)==digest,'Replay output bytes changed')
        if require_private_raw:
            v=Path(replay['private_raw_root'])/r['task']/'replay-verification.json'
            require(json.loads(v.read_text())==r['verification'],'Replay verifier record changed')
        replay_rows.append({'task':r['task'],'all_recorded_outputs_identical':all(r['byte_identity'].values()),'verification_status':r['verification'].get('status')})
    sources=validate_sources(data['source'],require_private_raw)
    original=data['original_access'];variant=data['variant']
    require(original['benchmark_entry']['access']=='gated' and original['benchmark_entry']['id']=='automat','Original gated-source identity was relabeled')
    require(variant.get('id')=='automat-public-source-preview' and variant.get('access')=='public','Wrong new public-source variant identity')
    require(variant.get('curation_eligible') is False and variant.get('asset_redistribution_rights')=='not_established','Public preview scope/rights boundary changed')
    raw_inventory={}
    if require_private_raw:
        for group in ('canonical','public'):
            receipt=data[group];root=Path(receipt['private_raw_root'])
            for task,expected in receipt['task_digests'].items():require(digest_dir(root/'tasks'/task)==expected,'Frozen task snapshot changed: '+task)
            raw_inventory[group]=[validate_trial_raw(t,root) for t in receipt['trials']]
        raw_inventory['agent_replay']={'root':replay['private_raw_root'],'files':inventory(Path(replay['private_raw_root']))}
    return {'schema_version':1,'created_at_utc':datetime.now(timezone.utc).isoformat(),
            'scope':'phase2 receipt and private artifact integrity; not scientific sign-off, judge parity or formal curation',
            'private_raw_verified':require_private_raw,'counts':{'canonical_trials':10,'public_build_trials':6,'model_attempts':2,'submitted_code_replays':2,'public_binary_assets':9},
            'input_receipt_sha256':{key:sha(path) for key,path in paths.items()},'summary_rows':summary,'agent_replays':replay_rows,
            'public_sources':sources,'access_scope':{'original_automat':'gated dataset; original target policy result retained','new_variant':'public-author-source reconstruction preview; separately defined tasks','same_benchmark_setting':False,'asset_redistribution_rights':'not established'},
            'derived_raw_hash_inventory':raw_inventory,
            'inventory_timing':'post-hoc observation at validation time; additional trace/tree hashes are not launch attestations',
            'not_validated_here':['original LLM judge comparisons and scientific-control calls','Slurm long-compute acceptance and scientific claims','historical accepted index entries','human scientific sign-off and official index admission']}


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--project-dir',type=Path,default=ROOT);p.add_argument('--require-private-raw',action='store_true');p.add_argument('--output',type=Path);p.add_argument('--summary-csv',type=Path)
    a=p.parse_args();result=validate(a.project_dir,a.require_private_raw)
    inputs={(a.project_dir/rel).resolve() for rel in INPUTS.values()}
    for output in [a.output,a.summary_csv]:
        if output:require(output.resolve() not in inputs,'Refusing to overwrite an input receipt')
    if a.output:a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(json.dumps(result,indent=2)+'\n')
    if a.summary_csv:
        a.summary_csv.parent.mkdir(parents=True,exist_ok=True)
        with a.summary_csv.open('w',newline='') as stream:
            writer=csv.DictWriter(stream,fieldnames=list(result['summary_rows'][0]),lineterminator='\n');writer.writeheader();writer.writerows(result['summary_rows'])
    print(json.dumps({'counts':result['counts'],'private_raw_verified':result['private_raw_verified'],'model_outcomes':[r for r in result['summary_rows'] if r['agent']=='codex'],'output':str(a.output) if a.output else None}))


if __name__=='__main__':main()
