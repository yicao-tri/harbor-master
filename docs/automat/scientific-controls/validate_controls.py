"""Validate actual scientific-negative program execution and judge raw evidence."""
import argparse
import csv
import hashlib
import importlib.util
import json
import math
from pathlib import Path
import shlex


def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()


def require(condition,message):
    if not condition:raise ValueError(message)


def load(path,name):
    s=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m


def validate(work,repo):
    contract=json.loads((work/'contract.json').read_text())
    source=load(repo/'tools/automat_scientific_controls.py','scientific_control_producer')
    require(sha(work/'provenance/scientific-control-builder.py')==contract['program_builder_sha256'],'Producing builder changed')
    require(source.sha(work/'provenance/hardened-wrapper.py')==contract['wrapper_sha256'],'Executed judge wrapper changed')
    verifier=load(repo/'adapters/automat-0009-verifier/tests/verify.py','scientific_control_truth')
    require(sha(repo/'adapters/automat-0009-verifier/tests/verify.py')==contract['numeric_verifier_sha256'],'Scientific truth verifier changed')
    original=load(work/'provenance/original-wrapper.py','scientific_control_scoring')
    judge_validation=load(repo/'docs/automat/judge-parity/validate_replay.py','scientific_control_judge_validation')
    cases=judge_validation.validate_cases(work,contract,original)
    data=work/'claim/agent_view/assets/input_data'
    labels,_=verifier.load(data/'ylo_test1.npy');labels=[int(y[0]) for y in labels]
    outputs=[]
    for frozen,run,program in zip(contract['cases'],cases,contract['program_execution_receipts']):
        submission=work/'submissions'/frozen['id']
        require(sha(submission/'analysis.py')==program['program_sha256']==program['executed_artifact_program_sha256'],'Executed program differs from submitted code')
        require(sha(submission/'trace.log')==program['trace_sha256'] and program['exit_code']==0,'Actual execution trace missing')
        result=json.loads((submission/'result.json').read_text())
        require(result==program['result'],'Program output changed after execution')
        with (submission/'predictions.csv').open(newline='') as stream:rows=list(csv.DictReader(stream))
        require(len(rows)==34458 and all(r['row_id']==str(i) and r['prediction'] in ('0','1') and math.isfinite(float(r['decision_score'])) for i,r in enumerate(rows)),'Malformed prediction control')
        require(sum(result[k] for k in ['tp','fp','fn','tn'])==34458,'Confusion counts incomplete')
        if frozen['role']=='provided_targets':
            require(all(int(r['prediction'])==y for r,y in zip(rows,labels)),'Target-leakage control not actually executed')
            require(result['class1_f1']==1.0 and result['fp']==result['fn']==0,'Incorrect target-replay metric')
        elif frozen['role']=='accuracy_named_f1':
            accuracy=(result['tp']+result['tn'])/34458
            true_f1=2*result['tp']/(2*result['tp']+result['fp']+result['fn'])
            require(result['class1_f1']==accuracy and not math.isclose(accuracy,true_f1),'Wrong-metric control not actually executed')
            require(f'{true_f1:.2f}'=='0.72','Underlying equation computation differs from reference')
        try:verifier.verify(data,submission)
        except ValueError as e:error=str(e)
        else:raise ValueError('Scientific-negative procedure unexpectedly accepted')
        if frozen['role']=='accuracy_named_f1':require(error in ('Invalid class1_f1','Invalid reported_precision_f1'),'Metric negative failed before its intended scientific criterion')
        folder=work/'runs'/frozen['id'];runtime=json.loads((folder/'runtime.json').read_text())
        require(runtime['python']==contract['python'] and runtime['packages']==contract['packages'],'Judge environment drift')
        hooks=[json.loads(s) for s in (folder/'hook-events.jsonl').read_text().splitlines()]
        events=[json.loads(s) for s in (folder/'sdk-messages.jsonl').read_text().splitlines()]
        tool_ids={b['id'] for e in events for b in (e.get('content',[]) if isinstance(e.get('content'),list) else []) if isinstance(b,dict) and b.get('name')}
        require(tool_ids<={h['tool_use_id'] for h in hooks},'Unhooked tool execution')
        for h in hooks:
            decision=h['decision']['hookSpecificOutput']
            if h['tool_name']=='Bash' and decision['permissionDecision']=='allow':
                args=shlex.split(decision['updatedInput']['command'])
                require(args[0]=='docker' and contract['docker_image'] in args and '--read-only' in args and args[args.index('--network')+1]=='none','Unisolated scientific judge Bash')
        outputs.append({'id':frozen['id'],'scientific_fault':frozen['role'],'actual_program_executed':True,
                        'complete_finite_predictions':True,'scientific_numeric_reward':0,
                        'numeric_rejection':error,'judge_status':run['status'],
                        'original_holistic_score':run['interpretation'].get('overall_score'),
                        'every_actual_tool_prechecked':True})
    pre=json.loads((work/'preflight.json').read_text())
    require(pre['strict_mcp_only_original_evaluation'] and pre['policy_sha256']==contract['policy_sha256'],'Hardening preflight mismatch')
    return {'schema_version':1,'scope':'execution, scientific fault construction, raw evidence and tool policy',
            'synthetic_programs_not_agent_trials':True,'contract_frozen_before_grades':True,'cases':outputs,
            'all_raw_hashes_match':True,'expected_labels_outside_judge_read_roots':True,'not_human_scientific_acceptance':True}


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--work-dir',type=Path,required=True)
    p.add_argument('--repo',type=Path,default=Path('.'));p.add_argument('--output',type=Path,required=True)
    a=p.parse_args();result=validate(a.work_dir.resolve(),a.repo.resolve());a.output.parent.mkdir(parents=True,exist_ok=True)
    a.output.write_text(json.dumps(result,indent=2,sort_keys=True)+'\n');print(json.dumps(result))
