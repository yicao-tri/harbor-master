"""Two frozen cross-family source-judge calls under separately hardened execution.

The AutoMat scientific evaluator/prompt/model/rubric remain unchanged. Runtime
hardening, scientific Bash dependencies and native-trace bridging are disclosed.
"""
from __future__ import annotations
import argparse
import asyncio
from dataclasses import asdict, is_dataclass
from datetime import datetime, timezone
import hashlib
import importlib.metadata
import importlib.util
import json
import os
from pathlib import Path
import shlex
import shutil
import signal
import subprocess
import sys
import time

ROOT=Path(__file__).resolve().parents[1]
POLICY_SHA='414d7ce1a8ef4d40315175cb936e86a13c2d67ae9c0df4f79adbeef4dd4f5096'


def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()


def tree(root):
    return {p.relative_to(root).as_posix():sha(p) for p in sorted(root.rglob('*')) if p.is_file() and '__pycache__' not in p.parts and p.suffix!='.pyc'}


def load(path,name):
    spec=importlib.util.spec_from_file_location(name,path);module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module);return module


def packages():return {d.metadata['Name']:d.version for d in importlib.metadata.distributions()}


def helpers(work):
    return (load(work/'provenance/original-wrapper.py','cross_original_helpers'),
            load(work/'provenance/hardened_runtime.py','cross_frozen_policy'),
            load(work/'provenance/hardened-template.py','cross_hardened_template'))


def prepare(args):
    work=args.work_dir.resolve()
    if work.exists() or args.contract.exists():raise ValueError('Use fresh work and contract paths')
    policy=ROOT/'docs/automat/judge-parity/hardened_runtime.py'
    if sha(policy)!=POLICY_SHA:raise ValueError('Previously proven hardening policy changed')
    original=json.loads((ROOT/'docs/automat/judge-parity/contract.json').read_text())
    work.mkdir(parents=True);provenance=work/'provenance';provenance.mkdir()
    for source,dest in [(Path(__file__),'cross-family-wrapper.py'),(policy,'hardened_runtime.py'),
                        (ROOT/'tools/automat_judge_hardened.py','hardened-template.py'),
                        (ROOT/'tools/automat_judge_replay.py','original-wrapper.py')]:shutil.copy2(source,provenance/dest)
    source=ROOT/'.work/AutoMat'
    for name,digest in original['upstream_source_sha256'].items():
        if sha(source/name)!=digest:raise ValueError('Canonical evaluator source changed')
    shutil.copytree(source,work/'upstream',ignore=shutil.ignore_patterns('.git','__pycache__','*.pyc'))
    runs=json.loads((ROOT/'docs/automat/phase2/run-receipt.json').read_text())
    cases=[]
    for index,task in enumerate(['automat-0053','automat-0069'],1):
        row=next(r for r in runs['trials'] if r['task']==task and r['agent']=='codex')
        if row['reward']!=1 or row['error'] is not None:raise ValueError('Selected actual submission is not the frozen successful attempt')
        trials=[p.parent for p in Path(row['job']).glob('*/result.json')]
        if len(trials)!=1:raise ValueError('Ambiguous source trial')
        trial=trials[0];case=f's0{index}';claim_subdir='claim' if index==1 else 'claim-second'
        claim=ROOT/'.work/AutoMat-data/claims'/task.upper()
        shutil.copytree(claim,work/claim_subdir)
        original_view=Path(runs['private_raw_root'])/'tasks'/task/'environment/agent_view'
        if tree(work/claim_subdir/'agent_view')!=tree(original_view):raise ValueError('Judge claim view differs from actual solver view')
        submission=work/'submissions'/case;shutil.copytree(trial/'artifacts/app/output',submission)
        shutil.copy2(trial/'agent/codex.txt',submission/'trace.log')
        cases.append({'id':case,'task':task,'claim_subdir':claim_subdir,'claim_hashes':tree(work/claim_subdir),
                      'input_hashes':tree(submission),'numerical_reward':row['reward'],'source_trial':str(trial),
                      'trace_bridge':'native agent/codex.txt copied byte-for-byte to trace.log',
                      'trace_sha256':sha(trial/'agent/codex.txt')})
    contract={'schema_version':1,'status':'frozen_before_new_judge_calls','created_at':datetime.now(timezone.utc).isoformat(),
              'variant':'execution_hardened_source_scientific_judge','source_commit':original['upstream_commit'],
              'source_sha256':original['upstream_source_sha256'],'scientific_model':original['model'],
              'scientific_prompt_rubric':'Unchanged canonical LLMReproEvaluator','cases':cases,
              'claim_hashes':cases[0]['claim_hashes'],'sessions':2,'timeout_seconds':300,'max_turns':50,
              'single_concurrency':True,'repetitions_per_case':1,'known_before_freeze':'Both numerical solver rewards were already known to be 1; purposive positive-case replay',
              'stopping_rule':'One attempt per case serially, retain timeout/error, no outcome-selected replacement',
              'auxiliary_binary':'overall_score>=4 only with matching grade and five valid dimension schemas',
              'wrapper_sha256':sha(provenance/'cross-family-wrapper.py'),'policy_sha256':sha(provenance/'hardened_runtime.py'),
              'original_wrapper_sha256':sha(provenance/'original-wrapper.py'),'hardened_template_sha256':sha(provenance/'hardened-template.py'),
              'interpreter':sys.executable,'interpreter_sha256':sha(Path(sys.executable)),'python':sys.version,'packages':packages(),
              'docker_image':args.image,'docker_host':args.docker_host,'private_work_root':str(work),
              'image_dockerfile_sha256':sha(ROOT/'docs/automat/cross-family-judge/Dockerfile'),
              'limitations':['Two purposively selected successful submissions from two paper families','No cross-family negative controls or judge accuracy estimate',
                             'Runtime hardening and scientific Bash environment differ from original runtime','Provider model alias is not a historical immutable snapshot',
                             'Native Codex trace is bridged, not original AutoMat agent trace format','No human scientific sign-off or curation acceptance']}
    (work/'contract.json').write_text(json.dumps(contract,indent=2,sort_keys=True)+'\n')
    args.contract.parent.mkdir(parents=True,exist_ok=True);args.contract.write_text((work/'contract.json').read_text())
    print(json.dumps({'prepared':2,'model_calls':0,'work':str(work)}))


def verify(work,c):
    if sha(Path(sys.executable))!=c['interpreter_sha256'] or packages()!=c['packages']:raise ValueError('Dedicated runtime drift')
    for name,key in [('cross-family-wrapper.py','wrapper_sha256'),('hardened_runtime.py','policy_sha256'),('original-wrapper.py','original_wrapper_sha256'),('hardened-template.py','hardened_template_sha256')]:
        if sha(work/'provenance'/name)!=c[key]:raise ValueError('Frozen helper changed')
    for name,digest in c['source_sha256'].items():
        if sha(work/'upstream'/name)!=digest:raise ValueError('Original scientific evaluator changed')
    for row in c['cases']:
        if tree(work/row['claim_subdir'])!=row['claim_hashes'] or tree(work/'submissions'/row['id'])!=row['input_hashes']:raise ValueError('Frozen evidence changed')


def policy_for(work,row,c,hardening):return hardening.ReadonlyPolicy(work/row['claim_subdir'],work/'submissions'/row['id'],c['docker_image'],c['docker_host'])


def preflight(args):
    work=args.work_dir.resolve();c=json.loads((work/'contract.json').read_text());verify(work,c)
    old,hardening,template=helpers(work)
    result=asyncio.run(template.preflight_async(work,c))
    controls=[]
    for row in c['cases']:
        policy=policy_for(work,row,c,hardening)
        root=str(work/row['claim_subdir'])
        code='import torch,numpy,sklearn,pandas,matplotlib,pathlib,json; '+f'r=pathlib.Path({root!r}); '+"assert (r/'agent_view/claim.txt').read_text().strip(); files=list((r/'agent_view/assets/checkpoint').glob('*.pt')); assert files; loaded=[torch.load(p,map_location='cpu',weights_only=True) for p in files]; x=numpy.load(r/'agent_view/assets/input_data/xlo_test.npy',mmap_mode='r',allow_pickle=False); print(json.dumps({'torch':torch.__version__,'numpy':numpy.__version__,'sklearn':sklearn.__version__,'pandas':pandas.__version__,'matplotlib':matplotlib.__version__,'checkpoints_loaded':len(loaded),'x_shape':list(x.shape)}))"
        command='python -I -c '+shlex.quote(code)
        call=subprocess.run(policy.bash(command),shell=True,capture_output=True,text=True,timeout=60)
        if call.returncode:raise ValueError('Scientific read/dependency control failed: '+call.stderr)
        forbidden=(work/('claim-second' if row['claim_subdir']=='claim' else 'claim')/'agent_view/claim.txt')
        denied=asyncio.run(policy.hook({'tool_name':'Read','tool_input':{'file_path':str(forbidden)}},'cross-family-denial',{}))
        if denied['hookSpecificOutput']['permissionDecision']!='deny':raise ValueError('Cross-family read not denied')
        controls.append({'id':row['id'],'scientific_dependencies':json.loads(call.stdout.strip().splitlines()[-1]),'correct_claim_readable':True,'other_family_native_read_denied':True})
    result.update({'schema_version':1,'family_controls':controls,'frozen_contract_sha256':sha(work/'contract.json')})
    (work/'preflight.json').write_text(json.dumps(result,indent=2,sort_keys=True)+'\n')
    args.output.write_text((work/'preflight.json').read_text());print(json.dumps({'preflight':'passed','model_calls':0}))


def require_preflight(work,c):
    path=work/'preflight.json'
    if not path.exists():raise ValueError('Proven no-inference preflight required')
    pre=json.loads(path.read_text())
    flags=['real_container_controls_passed','strict_mcp_only_original_evaluation','cli_hooks_applied',
           'cli_hook_on_failure_supported','sdk_registered_callback_negative_control']
    if any(pre.get(key) is not True for key in flags):raise ValueError('Hardening preflight not proven')
    if pre.get('model_queries')!=0 or pre.get('strict_mcp_server_count')!=1 or pre.get('policy_sha256')!=c['policy_sha256']:
        raise ValueError('Unexpected model/MCP/policy preflight state')
    if pre.get('frozen_contract_sha256')!=sha(work/'contract.json'):raise ValueError('Preflight contract binding changed')
    rows=pre.get('family_controls',[])
    if len(rows)!=2 or {r.get('id') for r in rows}!={r['id'] for r in c['cases']}:
        raise ValueError('Both families require positive controls')
    for row in rows:
        if row.get('correct_claim_readable') is not True or row.get('other_family_native_read_denied') is not True:
            raise ValueError('Family evidence isolation unproven')
        versions=row.get('scientific_dependencies',{})
        expected={'numpy':'2.2.6','sklearn':'1.6.1','pandas':'2.2.3','matplotlib':'3.10.3'}
        if not str(versions.get('torch','')).startswith('2.6.0') or any(versions.get(k)!=v for k,v in expected.items()):
            raise ValueError('Pinned scientific dependencies unavailable')


def worker(args):
    work=args.work_dir.resolve();c=json.loads((work/'contract.json').read_text());verify(work,c);require_preflight(work,c)
    old,hardening,_=helpers(work);row=next(r for r in c['cases'] if r['id']==args.case)
    policy=policy_for(work,row,c,hardening);folder=work/'runs'/args.case
    folder.mkdir(parents=True,exist_ok=True)
    (folder/'attempted.json').open('x').write(json.dumps({'started_at':datetime.now(timezone.utc).isoformat()})+'\n')
    sys.path.insert(0,str(work/'upstream'))
    import claude_agent_sdk
    original=claude_agent_sdk.ClaudeSDKClient
    class Client(original):
        def __init__(self,*a,**kwargs):
            scientific=kwargs['options'];keys=('model','system_prompt','max_turns','allowed_tools','disallowed_tools','setting_sources')
            before={k:getattr(scientific,k) for k in keys};options=hardening.harden_options(scientific,policy)
            if any(getattr(options,k)!=v for k,v in before.items()):raise ValueError('Scientific options changed')
            async def logged(request,tool_id,context):
                decision=await policy.hook(request,tool_id,context)
                with (folder/'hook-events.jsonl').open('a') as stream:stream.write(json.dumps({'tool_name':request.get('tool_name'),'tool_use_id':tool_id,'decision':decision})+'\n')
                return decision
            from claude_agent_sdk import HookMatcher
            options.hooks={'PreToolUse':[HookMatcher(hooks=[logged],on_failure='block')]};kwargs['options']=options
            (folder/'options.json').write_text(json.dumps({'model':options.model,'system_prompt_sha256':hashlib.sha256(options.system_prompt.encode()).hexdigest(),'max_turns':options.max_turns,'tools':options.tools,'strict_mcp_config':options.strict_mcp_config,'hook_on_failure':'block','scientific_fields_preserved':True},indent=2)+'\n')
            super().__init__(*a,**kwargs)
        async def receive_messages(self):
            async for message in super().receive_messages():
                data=asdict(message) if is_dataclass(message) else vars(message)
                with (folder/'sdk-messages.jsonl').open('a') as stream:stream.write(json.dumps(data,default=str)+'\n')
                if data.get('subtype')=='init':
                    tools=set((data.get('data') or {}).get('tools',[]))
                    if tools-set(hardening.NATIVE_TOOLS)-{hardening.SUBMIT}:raise ValueError('Unexpected tool advertisement')
                yield message
    claude_agent_sdk.ClaudeSDKClient=Client
    from harness.evaluators.llm_repro_evaluator import LLMReproEvaluator
    claim=work/row['claim_subdir'];submission=work/'submissions'/row['id'];provenance=json.loads((claim/'meta/provenance.json').read_text())
    with old.official_evaluator_env():
        result=asyncio.run(LLMReproEvaluator().evaluate(claim_id=provenance['claim_id'],claim_text=(claim/'agent_view/claim.txt').read_text(),trace_log_path=submission/'trace.log',artifact_dir=submission,analysis_result=None,claim_dir=claim))
    (folder/'original-result.json').write_text(json.dumps(result,indent=2,default=str)+'\n')


def run(args):
    work=args.work_dir.resolve();c=json.loads((work/'contract.json').read_text());verify(work,c)
    require_preflight(work,c)
    if (work/'run-manifest.json').exists():raise ValueError('No replacement attempts')
    (work/'run-manifest.json').write_text(json.dumps({'status':'running','started_at':datetime.now(timezone.utc).isoformat()})+'\n')
    old,hardening,_=helpers(work)
    for row in c['cases']:
        folder=work/'runs'/row['id'];folder.mkdir(parents=True)
        command=[sys.executable,str(work/'provenance/cross-family-wrapper.py'),'worker','--work-dir',str(work),'--case',row['id']]
        start=time.monotonic();timeout=False;process=subprocess.Popen(command,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,start_new_session=True)
        try:console,_=process.communicate(timeout=c['timeout_seconds'])
        except subprocess.TimeoutExpired:
            timeout=True;os.killpg(process.pid,signal.SIGTERM)
            try:console,_=process.communicate(timeout=10)
            except subprocess.TimeoutExpired:os.killpg(process.pid,signal.SIGKILL);console,_=process.communicate()
        (folder/'console.log').write_text(console)
        policy=policy_for(work,row,c,hardening);prefix=['docker','--host',c['docker_host']]
        ids=subprocess.run(prefix+['ps','-aq','--filter','label=automat.judge.scope='+policy.container_label],capture_output=True,text=True,check=True).stdout.split()
        if ids:subprocess.run(prefix+['rm','-f',*ids],capture_output=True,check=True)
        raw=json.loads((folder/'original-result.json').read_text()) if (folder/'original-result.json').exists() else {}
        events=[json.loads(line) for line in (folder/'sdk-messages.jsonl').read_text().splitlines()] if (folder/'sdk-messages.jsonl').exists() else []
        usage=[{k:e.get(k) for k in ('subtype','duration_ms','num_turns','total_cost_usd','usage','model_usage','is_error')} for e in events if 'num_turns' in e]
        receipt={'id':row['id'],'task':row['task'],'status':'timeout' if timeout else ('completed' if raw.get('success') else 'evaluation_error'),'elapsed_seconds':time.monotonic()-start,'process_exit':process.returncode,'numerical_reward':row['numerical_reward'],'interpretation':old.interpretation(raw),'terminal_usage':usage,'timeout_containers_cleaned':len(ids),'raw_hashes':tree(folder),'input_unchanged':tree(work/'submissions'/row['id'])==row['input_hashes'],'claim_unchanged':tree(work/row['claim_subdir'])==row['claim_hashes']}
        (folder/'receipt.json').write_text(json.dumps(receipt,indent=2,sort_keys=True)+'\n')
        print(json.dumps({'case':row['id'],'status':receipt['status'],'score':raw.get('overall_score')}),flush=True)
    (work/'run-manifest.json').write_text(json.dumps({'status':'terminal','finished_at':datetime.now(timezone.utc).isoformat()})+'\n')


def summarize(args):
    work=args.work_dir.resolve();c=json.loads((work/'contract.json').read_text());verify(work,c)
    rows=[json.loads((work/'runs'/r['id']/'receipt.json').read_text()) for r in c['cases']]
    result={'schema_version':1,'variant':'execution_hardened_source_scientific_judge','scientific_evaluator_original':True,'original_runtime_parity':False,'contract_sha256':sha(work/'contract.json'),'model':c['scientific_model'],'cases':rows,'preflight':json.loads((work/'preflight.json').read_text()),'private_work_root':str(work),'curation_eligible':False,'limitations':c['limitations']}
    args.output.write_text(json.dumps(result,indent=2,sort_keys=True)+'\n');print(json.dumps({'cases':len(rows),'output':str(args.output)}))


def main():
    parser=argparse.ArgumentParser(description=__doc__);sub=parser.add_subparsers(dest='action',required=True)
    p=sub.add_parser('prepare');p.add_argument('--work-dir',type=Path,required=True);p.add_argument('--contract',type=Path,required=True);p.add_argument('--image',required=True);p.add_argument('--docker-host',required=True)
    for name in ['preflight','worker','run','summarize']:
        p=sub.add_parser(name);p.add_argument('--work-dir',type=Path,required=True)
        if name=='worker':p.add_argument('--case',choices=['s01','s02'],required=True)
        if name in ['preflight','summarize']:p.add_argument('--output',type=Path,required=True)
    args=parser.parse_args();globals()[args.action](args)


if __name__=='__main__':main()
