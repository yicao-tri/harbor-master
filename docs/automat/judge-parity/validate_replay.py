"""Fail-closed hash, pairing and execution-policy validation of judge evidence.

Requires private raw roots; validates integrity rather than judge accuracy or
human scientific acceptance. Timeouts remain outcomes, never imputed scores.
"""
import argparse
import ast
import hashlib
import importlib.util
import json
from pathlib import Path
import shlex


def require(condition, reason):
    if not condition:raise ValueError(reason)


def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()


def tree(path):
    return {p.relative_to(path).as_posix():sha(p) for p in sorted(path.rglob('*'))
            if p.is_file() and '__pycache__' not in p.parts and not p.name.endswith('.pyc')}


def original_helpers(work):
    p=work/'wrapper-snapshot.py'
    spec=importlib.util.spec_from_file_location('judge_evidence_original',p)
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    return module


def validate_cases(work, contract, helper):
    require(json.loads((work/'run-manifest.json').read_text())['status']=='terminal','Run not terminal')
    rows=[]
    for case in contract['cases']:
        folder=work/'runs'/case['id'];row=json.loads((folder/'receipt.json').read_text())
        for path,digest in row['raw_hashes'].items():require(sha(folder/path)==digest,'Raw judge output changed')
        require(tree(work/'submissions'/case['id'])==case['input_hashes'],'Frozen submission changed')
        require(tree(work/'claim')==contract['claim_hashes'],'Frozen claim changed')
        require(row['input_unchanged'] and row['claim_unchanged'],'Judge mutated evidence')
        result=json.loads((folder/'original-result.json').read_text()) if (folder/'original-result.json').exists() else {}
        require(row['interpretation']==helper.interpretation(result),'Score interpretation differs from original result')
        if row['status']=='timeout':require(row['interpretation']['auxiliary_binary'] is None,'Timeout imputed as score')
        rows.append(row)
    return rows


def validate(original, hardened):
    oc=json.loads((original/'contract.json').read_text());hc=json.loads((hardened/'contract.json').read_text())
    helper=original_helpers(original)
    require(sha(original/'wrapper-snapshot.py')==oc['wrapper_sha256'],'Original producing wrapper changed')
    require(sha(original/'contract.json')==hc['original_contract_sha256'],'Original pairing contract changed')
    require(oc['cases']==hc['cases'] and oc['claim_hashes']==hc['claim_hashes'],'Original and hardened cases differ')
    for work,source in [(original,oc['upstream_source_sha256']),(hardened,hc['source_sha256'])]:
        for name,digest in source.items():require(sha(work/'upstream'/name)==digest,'Original scientific source changed')
    for name,key in [('hardened-wrapper.py','wrapper_sha256'),('original-wrapper.py','original_wrapper_sha256'),('hardened_runtime.py','policy_sha256')]:
        require(sha(hardened/'provenance'/name)==hc[key],'Hardened frozen source changed')
    raw_original=validate_cases(original,oc,helper);raw_hardened=validate_cases(hardened,hc,helper)
    pre=json.loads((hardened/'preflight.json').read_text())
    for name in ['real_container_controls_passed','strict_mcp_only_original_evaluation','cli_hooks_applied','cli_hook_on_failure_supported','sdk_registered_callback_negative_control']:
        require(pre[name] is True,'No successful hardening preflight')
    require(pre['policy_sha256']==hc['policy_sha256'],'Preflight policy differs from executed source')
    scientific_source=ast.parse((hardened/'upstream/harness/evaluators/llm_repro_evaluator.py').read_text())
    system_prompt=next(ast.literal_eval(n.value) for n in scientific_source.body if isinstance(n,ast.Assign)
                       and any(isinstance(t,ast.Name) and t.id=='REPRO_EVAL_SYSTEM_PROMPT' for t in n.targets))
    system_hash=hashlib.sha256(system_prompt.encode()).hexdigest()
    allowed={'Read','Glob','Grep','Bash','ToolSearch','mcp__evaluation__submit_evaluation'}
    policy=[]
    for row in raw_hardened:
        folder=hardened/'runs'/row['id']
        runtime=json.loads((folder/'runtime.json').read_text())
        require(runtime['python']==hc['python'] and runtime['interpreter_sha256']==hc['interpreter_sha256'] and runtime['packages']==hc['packages'],'Session environment drift')
        options=json.loads((folder/'options.json').read_text())
        require(options['system_prompt_sha256']==system_hash and options['model']==hc['scientific_model'],'Scientific model/prompt changed')
        require(options['strict_mcp_config'] and options['hook_on_failure']=='block' and options['max_turns']==50,'Execution policy missing')
        events=[json.loads(s) for s in (folder/'sdk-messages.jsonl').read_text().splitlines()]
        hooks=[json.loads(s) for s in (folder/'hook-events.jsonl').read_text().splitlines()]
        hook_ids={h['tool_use_id'] for h in hooks}
        tool_calls=[]
        for event in events:
            if event.get('subtype')=='init':
                data=event.get('data') or {}
                require(set(data['tools'])==allowed,'Unapproved tool advertised')
                require(all(s.get('name')=='evaluation' for s in data.get('mcp_servers',[])),'Account MCP exposed')
            for block in event.get('content',[]) if isinstance(event.get('content'),list) else []:
                if isinstance(block,dict) and block.get('name'):tool_calls.append(block)
        require(all(t['id'] in hook_ids for t in tool_calls),'Actual tool use lacks pre-execution hook')
        bash=0
        for h in hooks:
            decision=h['decision']['hookSpecificOutput']
            require(decision['permissionDecision'] in ('allow','deny'),'Unresolved tool permission')
            if h['tool_name']=='Bash' and decision['permissionDecision']=='allow':
                args=shlex.split(decision['updatedInput']['command']);bash+=1
                require(args[0]=='docker' and hc['docker_image'] in args,'Bash escaped frozen container image')
                require(args[args.index('--network')+1]=='none' and '--read-only' in args,'Bash network/write isolation absent')
                require(args[args.index('--user')+1]=='65534:65534' and args[args.index('--pull')+1]=='never','Unexpected container user or image pull')
                volumes=[args[i+1] for i,v in enumerate(args) if v=='-v']
                require(len(volumes)==2 and all(v.endswith(':ro') for v in volumes),'Unexpected writable or credential mount')
        policy.append({'case':row['id'],'actual_tool_calls':len(tool_calls),'hook_events':len(hooks),
                       'every_actual_tool_prechecked':True,'isolated_bash_calls':bash})
    return {'schema_version':1,'original_scheduled':len(raw_original),'original_completed':sum(r['status']=='completed' for r in raw_original),
            'original_timeouts':sum(r['status']=='timeout' for r in raw_original),'hardened_scheduled':len(raw_hardened),
            'hardened_completed':sum(r['status']=='completed' for r in raw_hardened),
            'all_frozen_submissions_paired':True,'all_raw_hashes_match':True,'scientific_source_prompt_model_preserved':True,
            'hardened_policy':policy,'scope':'integrity, pairing, executed tool policy; not human scientific acceptance or population judge accuracy'}


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--original-work',type=Path,required=True)
    p.add_argument('--hardened-work',type=Path,required=True);p.add_argument('--output',type=Path,required=True)
    a=p.parse_args();result=validate(a.original_work.resolve(),a.hardened_work.resolve())
    a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(json.dumps(result,indent=2,sort_keys=True)+'\n');print(json.dumps(result))
