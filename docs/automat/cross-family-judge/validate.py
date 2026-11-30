"""Validate cross-family source-judge inputs, native tool policy and raw receipts."""
import argparse
from collections import Counter
import hashlib
import importlib.util
import json
from pathlib import Path
import shlex


def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()


def require(condition,message):
    if not condition:raise ValueError(message)


def load(path,name):
    spec=importlib.util.spec_from_file_location(name,path);module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module);return module


def validate(work):
    c=json.loads((work/'contract.json').read_text())
    helper=load(work/'provenance/cross-family-wrapper.py','cross_validator_helper')
    # Interpreter package equality is a run-time admission check, not a requirement
    # for a reader validating saved evidence from a separate Python environment.
    for name,key in [('cross-family-wrapper.py','wrapper_sha256'),('hardened_runtime.py','policy_sha256'),('original-wrapper.py','original_wrapper_sha256'),('hardened-template.py','hardened_template_sha256')]:
        require(sha(work/'provenance'/name)==c[key],'Frozen producing source changed')
    for name,digest in c['source_sha256'].items():require(sha(work/'upstream'/name)==digest,'Original scientific source changed')
    helper.require_preflight(work,c)
    hard=load(work/'provenance/hardened_runtime.py','cross_validator_policy')
    import ast
    evaluator=ast.parse((work/'upstream/harness/evaluators/llm_repro_evaluator.py').read_text())
    system=next(ast.literal_eval(n.value) for n in evaluator.body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='REPRO_EVAL_SYSTEM_PROMPT' for t in n.targets))
    cases=[]
    for row in c['cases']:
        require(helper.tree(work/'submissions'/row['id'])==row['input_hashes'],'Submission changed')
        require(helper.tree(work/row['claim_subdir'])==row['claim_hashes'],'Claim changed')
        require(sha(work/'submissions'/row['id']/'trace.log')==row['trace_sha256'],'Native trace bridge changed')
        folder=work/'runs'/row['id'];receipt=json.loads((folder/'receipt.json').read_text())
        for name,digest in receipt['raw_hashes'].items():require(sha(folder/name)==digest,'Raw runtime output changed')
        options=json.loads((folder/'options.json').read_text())
        require(options['model']==c['scientific_model'] and options['max_turns']==50,'Scientific model/turn limit changed')
        require(options['system_prompt_sha256']==hashlib.sha256(system.encode()).hexdigest(),'Scientific prompt changed')
        require(options['strict_mcp_config'] is True and options['hook_on_failure']=='block' and options['scientific_fields_preserved'] is True,'Runtime hardening absent')
        hooks=[json.loads(line) for line in (folder/'hook-events.jsonl').read_text().splitlines()] if (folder/'hook-events.jsonl').exists() else []
        events=[json.loads(line) for line in (folder/'sdk-messages.jsonl').read_text().splitlines()] if (folder/'sdk-messages.jsonl').exists() else []
        calls=[];init=[]
        for event in events:
            if event.get('subtype')=='init':init.append(event)
            for item in event.get('content',[]) if isinstance(event.get('content'),list) else []:
                if isinstance(item,dict) and 'id' in item and 'name' in item and 'input' in item:calls.append(item)
        expected=set(hard.NATIVE_TOOLS)|{hard.SUBMIT}
        if receipt['status']=='completed' or calls:require(init,'No actual initialization evidence')
        require(all(not (set((event.get('data') or {}).get('tools',[]))-expected) for event in init),'Unexpected advertised tools')
        ids={h['tool_use_id'] for h in hooks}
        require(all(call['id'] in ids for call in calls),'Unintercepted model tool use')
        for event in hooks:
            require(event['tool_name'] in expected,'Unexpected tool executed')
            decision=event['decision']['hookSpecificOutput']
            if event['tool_name']=='Bash' and decision.get('permissionDecision')=='allow':
                args=shlex.split(decision['updatedInput']['command'])
                require(args[:1]==['docker'] and args[args.index('--network')+1]=='none' and '--read-only' in args,'Bash escaped Docker policy')
                require(args[args.index('--user')+1]=='65534:65534' and '--cap-drop' in args,'Bash privilege restriction absent')
                require(args[-4]==c['docker_image'] and args[-3:-1]==['bash','-lc'],'Bash image/command wrapping changed')
        require(receipt['input_unchanged'] and receipt['claim_unchanged'],'Post-run integrity failed')
        cases.append({'id':row['id'],'task':row['task'],'status':receipt['status'],'model_tool_calls':len(calls),'hook_events':len(hooks),'model_tool_types':dict(Counter(event['tool_name'] for event in hooks)),'bash_tool_calls':sum(event['tool_name']=='Bash' for event in hooks),'runtime_denials':sum(event['decision']['hookSpecificOutput'].get('permissionDecision')=='deny' for event in hooks),'all_tool_calls_intercepted':True,'advertisement_within_explicit_scope':True,'interpretation':receipt['interpretation']})
    return {'schema_version':1,'passed':True,'scope':'integrity and executed tool isolation; not population judge accuracy or human scientific sign-off','contract_sha256':sha(work/'contract.json'),'cases':cases,'scientific_source_unchanged':True,'curation_eligible':False}


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--work-dir',type=Path,required=True);p.add_argument('--output',type=Path,required=True)
    a=p.parse_args();result=validate(a.work_dir.resolve());a.output.write_text(json.dumps(result,indent=2,sort_keys=True)+'\n');print(json.dumps(result))


if __name__=='__main__':main()
