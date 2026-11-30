"""Exploratory hardened execution of the unchanged AutoMat scientific judge.

The original scientific code, prompt, model and four submissions are frozen.
Execution hardening is a separate variant, never relabeled original-runtime parity.
No model calls occur in prepare/preflight; run launches at most four sessions.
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


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def tree(path):
    return {p.relative_to(path).as_posix(): sha(p) for p in sorted(path.rglob('*'))
            if p.is_file() and '__pycache__' not in p.parts and not p.name.endswith('.pyc')}


def load(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec); spec.loader.exec_module(module)
    return module


def package_snapshot():
    return {dist.metadata['Name']: dist.version for dist in importlib.metadata.distributions()}


def prepare(args):
    old = args.original_work.resolve(); work = args.work_dir.resolve()
    if work.exists() or args.contract.exists():
        raise ValueError('Fresh work and contract paths required')
    original = json.loads((old / 'contract.json').read_text())
    if sha(old / 'wrapper-snapshot.py') != original['wrapper_sha256']:
        raise ValueError('Original wrapper snapshot mismatch')
    for row in original['cases']:
        if tree(old / 'submissions' / row['id']) != row['input_hashes']:
            raise ValueError('Original frozen submission changed')
    if tree(old / 'claim') != original['claim_hashes']:
        raise ValueError('Original frozen claim changed')
    work.mkdir(parents=True)
    for name in ('upstream', 'claim', 'submissions'):
        shutil.copytree(old / name, work / name, ignore=shutil.ignore_patterns('__pycache__', '*.pyc'))
    provenance = work / 'provenance'; provenance.mkdir()
    shutil.copy2(Path(__file__), provenance / 'hardened-wrapper.py')
    shutil.copy2(old / 'wrapper-snapshot.py', provenance / 'original-wrapper.py')
    shutil.copy2(args.policy, provenance / 'hardened_runtime.py')
    contract = {'schema_version':1,'status':'exploratory_frozen_before_additional_calls',
                'created_at':datetime.now(timezone.utc).isoformat(), 'variant':'execution_hardened',
                'original_outcomes_known_before_freeze':True,
                'original_observations':{r['id']:json.loads((old/'runs'/r['id']/'receipt.json').read_text())['status'] for r in original['cases']},
                'original_contract_sha256':sha(old/'contract.json'),
                'source_commit':original['upstream_commit'],'source_sha256':original['upstream_source_sha256'],
                'scientific_model':original['model'],'scientific_prompt_rubric':'unchanged original source',
                'cases':original['cases'],'claim_hashes':original['claim_hashes'],
                'additional_sessions':4,'repetitions_per_case':1,'single_concurrency':True,'timeout_seconds':300,
                'stopping_rule':'one fixed attempt per case including failures/timeouts; no outcome-selected retry',
                'auxiliary_binary':'original overall_score>=4 with grade and five dimension schema consistency',
                'wrapper_sha256':sha(provenance/'hardened-wrapper.py'),
                'original_wrapper_sha256':sha(provenance/'original-wrapper.py'),
                'policy_sha256':sha(provenance/'hardened_runtime.py'),
                'python':sys.version,'interpreter':sys.executable,'interpreter_sha256':sha(Path(sys.executable)),
                'packages':package_snapshot(),'docker_image':args.image,'docker_host':args.docker_host,
                'execution_changes':['explicit native tools list','strict_mcp_config','fail-closed PreToolUse',
                                     'only claim/current-submission native reads','only original MCP submit tool',
                                     'Bash in fresh network-none/read-only/no-credentials Docker'],
                'private_work_root':str(work),'paired_original_work_root':str(old),
                'limitations':['four purposive submissions from one claim','additional outcomes observed after original results',
                               'execution environment changes can affect grading','not a confirmatory estimate of judge accuracy',
                               'source model alias is not a historical immutable provider snapshot','no human scientific sign-off']}
    args.contract.parent.mkdir(parents=True,exist_ok=True)
    args.contract.write_text(json.dumps(contract,indent=2,sort_keys=True)+'\n')
    (work/'contract.json').write_text(json.dumps(contract,indent=2,sort_keys=True)+'\n')
    print(json.dumps({'prepared':4,'variant':'execution_hardened','model_calls':0}))


def modules(work):
    return (load(work/'provenance/original-wrapper.py','judge_original_helpers'),
            load(work/'provenance/hardened_runtime.py','judge_execution_policy'))


def policy_for(work, case, contract, hardening):
    return hardening.ReadonlyPolicy(work/'claim',work/'submissions'/case,
                                   contract['docker_image'],contract['docker_host'])


def verify_environment(work, contract):
    if sha(Path(sys.executable)) != contract['interpreter_sha256'] or sys.version != contract['python']:
        raise ValueError('Python interpreter drift')
    if package_snapshot() != contract['packages']:
        raise ValueError('Dedicated package environment drift')
    for file, key in [('hardened-wrapper.py','wrapper_sha256'),('original-wrapper.py','original_wrapper_sha256'),('hardened_runtime.py','policy_sha256')]:
        if sha(work/'provenance'/file) != contract[key]: raise ValueError('Frozen producing code changed')
    for file, digest in contract['source_sha256'].items():
        if sha(work/'upstream'/file) != digest: raise ValueError('Original scientific evaluator changed')


async def preflight_async(work, contract):
    old, hardening = modules(work)
    policy = policy_for(work,'s01',contract,hardening)
    denied = []
    for name in ('Write','SendMessage','CronCreate','mcp__gmail__send'):
        out = await policy.hook({'tool_name':name,'tool_input':{}},'negative-preflight',{})
        denied.append(out['hookSpecificOutput']['permissionDecision']=='deny')
    for path in ('/etc/passwd',str(work/'contract.json'),str(work/'submissions/s02/result.json')):
        out = await policy.hook({'tool_name':'Read','tool_input':{'file_path':path}},'negative-preflight',{})
        denied.append(out['hookSpecificOutput']['permissionDecision']=='deny')
    if not all(denied): raise ValueError('Pre-execution denial control failed')
    root = str(work/'submissions/s01')
    command = 'python -I -c ' + shlex.quote(
        "import pathlib,socket; p=pathlib.Path("+repr(root+'/.forbidden-preflight-write')+"); blocked=False\n"
        "try: p.write_text('must not exist')\nexcept OSError: blocked=True\n"
        "assert blocked, 'WRITE_NOT_BLOCKED'\n"
        "s=socket.socket(); s.settimeout(2); blocked=False\n"
        "try: s.connect(('1.1.1.1',443))\nexcept OSError: blocked=True\n"
        "assert blocked, 'NETWORK_NOT_BLOCKED'\n"
        "assert not pathlib.Path('/Users/yicao/.claude').exists(), 'HOST_CREDENTIAL_DIRECTORY_VISIBLE'\n"
        "print('READONLY_NETWORK_NONE_CREDENTIALS_ABSENT')")
    real = subprocess.run(policy.bash(command),shell=True,capture_output=True,text=True,timeout=45)
    if real.returncode or 'READONLY_NETWORK_NONE_CREDENTIALS_ABSENT' not in real.stdout:
        raise RuntimeError('Real Bash container controls failed: '+real.stdout+real.stderr)
    if tree(work/'submissions/s01') != contract['cases'][0]['input_hashes']:
        raise ValueError('Preflight modified frozen submission')
    from claude_agent_sdk import ClaudeAgentOptions, ClaudeSDKClient, create_sdk_mcp_server, tool
    @tool('submit_evaluation','Preflight only; no model is queried',{'evaluation_json':str})
    async def submit(_): return {'content':[{'type':'text','text':'preflight'}]}
    options = ClaudeAgentOptions(model=contract['scientific_model'],
        mcp_servers={'evaluation':create_sdk_mcp_server(name='evaluation',version='1.0.0',tools=[submit])},
        allowed_tools=['Read','Glob','Grep','Bash','mcp__evaluation__submit_evaluation'],
        permission_mode='bypassPermissions',setting_sources=[],cwd=str(work/'submissions/s01'))
    options = hardening.harden_options(options,policy)
    with old.official_evaluator_env():
        async with ClaudeSDKClient(options=options) as client:
            info = await client.get_server_info()
            if not info.get('hooks_applied') or not info.get('hook_on_failure_supported'):
                raise ValueError('CLI did not acknowledge fail-closed hooks')
            callbacks = list(client._query.hook_callbacks.values())
            if len(callbacks) != 1:
                raise ValueError('Expected exactly one registered PreToolUse callback')
            registered_denial = await callbacks[0]({'tool_name':'Write','tool_input':{'file_path':str(work/'claim/forbidden')}}, 'registered-negative-control', {'signal':None})
            if registered_denial['hookSpecificOutput']['permissionDecision'] != 'deny':
                raise ValueError('SDK-registered callback failed negative control')
            status = await client.get_mcp_status()
            for _ in range(30):
                if any(s.get('name')=='evaluation' and s.get('status')=='connected' for s in status.get('mcpServers', [])):
                    break
                await asyncio.sleep(1)
                status = await client.get_mcp_status()
    # Status control requests initialize the CLI/MCP transport without query().
    status = status if isinstance(status,dict) else asdict(status)
    servers = status.get('mcpServers',[])
    extras = [s.get('name') for s in servers if s.get('name')!='evaluation']
    if extras:
        raise ValueError('Strict MCP preflight still exposes external connectors')
    if not any(s.get('name')=='evaluation' and s.get('status')=='connected' for s in servers):
        raise ValueError('Original evaluation MCP not connected')
    return {'model_queries':0,'denial_controls_passed':len(denied),'real_container_controls_passed':True,
            'container_stdout':real.stdout.strip(),'server_info_keys':sorted((info or {}).keys()),
            'strict_mcp_server_count':len(servers),'strict_mcp_only_original_evaluation':True,
            'cli_hooks_applied':info['hooks_applied'],'cli_hook_on_failure_supported':info['hook_on_failure_supported'],
            'sdk_registered_callback_negative_control':True,'claude_code_version':info.get('claude_code_version'),
            'effective_native_tools':options.tools,'fail_closed_hook':options.hooks['PreToolUse'][0].on_failure,
            'policy_sha256':contract['policy_sha256'],'observed_at':datetime.now(timezone.utc).isoformat()}


def preflight(args):
    work=args.work_dir.resolve(); contract=json.loads((work/'contract.json').read_text())
    verify_environment(work,contract)
    result=asyncio.run(preflight_async(work,contract))
    (work/'preflight.json').write_text(json.dumps(result,indent=2,sort_keys=True)+'\n')
    print(json.dumps(result))


def worker(args):
    work=args.work_dir.resolve(); contract=json.loads((work/'contract.json').read_text())
    verify_environment(work,contract)
    old,hardening=modules(work); policy=policy_for(work,args.case,contract,hardening)
    folder=work/'runs'/args.case; folder.mkdir(parents=True,exist_ok=True)
    (folder/'runtime.json').write_text(json.dumps({'python':sys.version,'interpreter':sys.executable,
        'interpreter_sha256':sha(Path(sys.executable)),'packages':package_snapshot()},indent=2,sort_keys=True)+'\n')
    sys.path.insert(0,str(work/'upstream'))
    import claude_agent_sdk
    original_client=claude_agent_sdk.ClaudeSDKClient
    class HardenedClient(original_client):
        def __init__(self,*a,**kwargs):
            scientific=kwargs['options']
            original_fingerprint={k:getattr(scientific,k) for k in ('model','system_prompt','max_turns','allowed_tools','disallowed_tools','setting_sources')}
            options=hardening.harden_options(scientific,policy)
            for key,value in original_fingerprint.items():
                if getattr(options,key)!=value: raise ValueError('Scientific options changed')
            base_hook=policy.hook
            async def logging_hook(request,tool_id,context):
                decision=await base_hook(request,tool_id,context)
                with (folder/'hook-events.jsonl').open('a') as stream:
                    stream.write(json.dumps({'tool_name':request.get('tool_name'),'tool_use_id':tool_id,
                        'input_sha256':hashlib.sha256(json.dumps(request.get('tool_input'),sort_keys=True).encode()).hexdigest(),
                        'decision':decision,'at':datetime.now(timezone.utc).isoformat()})+'\n')
                return decision
            from claude_agent_sdk import HookMatcher
            options.hooks={'PreToolUse':[HookMatcher(hooks=[logging_hook],on_failure='block')]}
            kwargs['options']=options
            (folder/'options.json').write_text(json.dumps({'model':options.model,
                'system_prompt_sha256':hashlib.sha256(options.system_prompt.encode()).hexdigest(),
                'max_turns':options.max_turns,'allowed_tools':options.allowed_tools,
                'disallowed_tools':options.disallowed_tools,'setting_sources':options.setting_sources,
                'tools':options.tools,'strict_mcp_config':options.strict_mcp_config,
                'hook_on_failure':'block','scientific_fields_preserved':True},indent=2)+'\n')
            super().__init__(*a,**kwargs)
        async def receive_messages(self):
            async for message in super().receive_messages():
                data=asdict(message) if is_dataclass(message) else vars(message)
                with (folder/'sdk-messages.jsonl').open('a') as stream:stream.write(json.dumps(data,default=str)+'\n')
                if data.get('subtype')=='init':
                    advertised=set((data.get('data') or {}).get('tools',[]))
                    extra=advertised-set(hardening.NATIVE_TOOLS)-{hardening.SUBMIT}
                    if extra: raise RuntimeError('Unexpected tool advertisement under explicit tools scope')
                yield message
    claude_agent_sdk.ClaudeSDKClient=HardenedClient
    from harness.evaluators.llm_repro_evaluator import LLMReproEvaluator
    claim=work/'claim';submission=work/'submissions'/args.case
    provenance=json.loads((claim/'meta/provenance.json').read_text())
    with old.official_evaluator_env():
        result=asyncio.run(LLMReproEvaluator().evaluate(claim_id=provenance['claim_id'],
            claim_text=(claim/'agent_view/claim.txt').read_text(),trace_log_path=submission/'trace.log',
            artifact_dir=submission,analysis_result=None,claim_dir=claim))
    (folder/'original-result.json').write_text(json.dumps(result,indent=2,default=str)+'\n')


def cleanup_containers(contract,work,case):
    _,hardening=modules(work);policy=policy_for(work,case,contract,hardening)
    prefix=['docker','--host',contract['docker_host']]
    ids=subprocess.run(prefix+['ps','-aq','--filter','label=automat.judge.scope='+policy.container_label],capture_output=True,text=True,check=True).stdout.split()
    if ids:subprocess.run(prefix+['rm','-f',*ids],check=True,capture_output=True)
    return len(ids)


def run(args):
    work=args.work_dir.resolve();contract=json.loads((work/'contract.json').read_text())
    verify_environment(work,contract)
    if not (work/'preflight.json').exists():raise ValueError('Successful no-inference preflight required')
    if (work/'run-manifest.json').exists():raise ValueError('No attempt replacement')
    (work/'run-manifest.json').write_text(json.dumps({'status':'running','started_at':datetime.now(timezone.utc).isoformat()})+'\n')
    old,_=modules(work)
    for row in contract['cases']:
        verify_environment(work,contract)
        folder=work/'runs'/row['id'];folder.mkdir(parents=True)
        start=time.monotonic();timeout=False
        argv=[sys.executable,str(work/'provenance/hardened-wrapper.py'),'worker','--work-dir',str(work),'--case',row['id']]
        process=subprocess.Popen(argv,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,start_new_session=True)
        try:output,_=process.communicate(timeout=contract['timeout_seconds'])
        except subprocess.TimeoutExpired:
            timeout=True;os.killpg(process.pid,signal.SIGTERM)
            try:output,_=process.communicate(timeout=10)
            except subprocess.TimeoutExpired:os.killpg(process.pid,signal.SIGKILL);output,_=process.communicate()
        (folder/'console.log').write_text(output)
        cleaned=cleanup_containers(contract,work,row['id'])
        result=json.loads((folder/'original-result.json').read_text()) if (folder/'original-result.json').exists() else {}
        events=[json.loads(s) for s in (folder/'sdk-messages.jsonl').read_text().splitlines()] if (folder/'sdk-messages.jsonl').exists() else []
        usage=[{k:e.get(k) for k in ['subtype','duration_ms','num_turns','total_cost_usd','usage','model_usage','is_error']} for e in events if 'num_turns' in e]
        receipt={'id':row['id'],'role':row['role'],'status':'timeout' if timeout else ('completed' if result.get('success') else 'evaluation_error'),
                 'elapsed_seconds':time.monotonic()-start,'process_exit':process.returncode,
                 'numerical_reward':row['numerical_reward'],'interpretation':old.interpretation(result),
                 'input_unchanged':tree(work/'submissions'/row['id'])==row['input_hashes'],
                 'claim_unchanged':tree(work/'claim')==contract['claim_hashes'],
                 'terminal_usage':usage,'timeout_containers_cleaned':cleaned,'raw_hashes':tree(folder)}
        (folder/'receipt.json').write_text(json.dumps(receipt,indent=2,sort_keys=True)+'\n')
        print(json.dumps({'case':row['id'],'status':receipt['status'],'score':result.get('overall_score'),'seconds':round(receipt['elapsed_seconds'],2)}),flush=True)
    (work/'run-manifest.json').write_text(json.dumps({'status':'terminal','finished_at':datetime.now(timezone.utc).isoformat()})+'\n')


def summarize(args):
    work=args.work_dir.resolve();contract=json.loads((work/'contract.json').read_text())
    rows=[json.loads((work/'runs'/r['id']/'receipt.json').read_text()) for r in contract['cases']]
    result={'schema_version':1,'variant':'execution_hardened_exploratory','scientific_evaluator_original':True,
            'original_runtime_parity':False,'contract_sha256':sha(work/'contract.json'),
            'policy_sha256':contract['policy_sha256'],'wrapper_sha256':contract['wrapper_sha256'],
            'model':contract['scientific_model'],'python':contract['python'],'packages':contract['packages'],
            'preflight':json.loads((work/'preflight.json').read_text()),'cases':rows,
            'private_work_root':str(work),'curation_eligible':False,'limitations':contract['limitations']}
    args.output.parent.mkdir(parents=True,exist_ok=True);args.output.write_text(json.dumps(result,indent=2,sort_keys=True)+'\n')
    print(json.dumps({'cases':len(rows),'output':str(args.output)}))


def main():
    p=argparse.ArgumentParser(description=__doc__);sub=p.add_subparsers(dest='command',required=True)
    prep=sub.add_parser('prepare');prep.add_argument('--original-work',type=Path,required=True);prep.add_argument('--work-dir',type=Path,required=True);prep.add_argument('--policy',type=Path,required=True);prep.add_argument('--contract',type=Path,required=True);prep.add_argument('--image',required=True);prep.add_argument('--docker-host',required=True)
    for name in ['preflight','worker','run','summarize']:
        q=sub.add_parser(name);q.add_argument('--work-dir',type=Path,required=True)
        if name=='worker':q.add_argument('--case',choices=['s01','s02','s03','s04'],required=True)
        if name=='summarize':q.add_argument('--output',type=Path,required=True)
    args=p.parse_args();globals()[args.command](args)


if __name__=='__main__':main()
