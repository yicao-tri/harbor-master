"""Fresh full-schedule AutoMat code-MSE run and bounded terminal collection.

Training, author-code numerical parity and original RMSE scientific acceptance
are separate states. This controller never resumes the censored pilot or retries
training. A Slurm afterany finalizer remains durable if the Mac collector stops.
"""
from __future__ import annotations
import argparse
import ast
from contextlib import redirect_stderr, redirect_stdout
from datetime import datetime, timezone
import fcntl
import hashlib
import importlib.metadata
import importlib.util
import json
import math
import os
from pathlib import Path
import re
import resource
import shlex
import signal
import subprocess
import sys
import time

SCOPE='explicit_code_reported_mse_variant'
PREFIX='/home/jhu/ycao73/scratch_pclancy3/yi/automat-harbor/'


def now():return datetime.now(timezone.utc).isoformat()


def sha(path):
    h=hashlib.sha256()
    with path.open('rb') as stream:
        for block in iter(lambda:stream.read(1024*1024),b''):h.update(block)
    return h.hexdigest()


def atomic(path,value):
    path.parent.mkdir(parents=True,exist_ok=True)
    temporary=path.with_name(path.name+f'.tmp.{os.getpid()}')
    with temporary.open('x') as stream:
        json.dump(value,stream,indent=2,sort_keys=True);stream.write('\n');stream.flush();os.fsync(stream.fileno())
    os.replace(temporary,path)


def require(value,message):
    if not value:raise ValueError(message)


def load_module(path,name):
    spec=importlib.util.spec_from_file_location(name,path);module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module);return module


def scientific_scope(contract,launch=False):
    require(contract.get('scope')==SCOPE and contract.get('original_rmse_claim_status')=='HOLD','Explicit MSE scope and original RMSE HOLD required')
    require(contract.get('formal_curation_eligible') is False,'This run cannot imply formal curation acceptance')
    if launch:
        require(contract.get('launch_authorization')=='authorized_by_parent','Full source training has not been authorized for this frozen contract')
        require(re.fullmatch(r'[a-f0-9]{40}',str(contract.get('source_commit',''))) is not None,'A committed producer snapshot is required')


def contract_for(run):
    contract=json.loads((run/'contract.json').read_text());scientific_scope(contract);return contract


def invocation_counts(notebook,reference):
    code='\n\n'.join(''.join(c['source']) for c in json.loads(notebook.read_text())['cells'] if c['cell_type']=='code')
    def count(text):
        return sum(isinstance(node,ast.Expr) and isinstance(node.value,ast.Call) and isinstance(node.value.func,ast.Name) and node.value.func.id=='nn_cl_bo2' for node in ast.parse(text).body)
    return count(code),count(reference.read_text())


def verify(run,contract,inputs=True):
    scientific_scope(contract)
    for name,key in [('automat_phase3_longrun.py','driver_sha256'),('automat_longrun.py','execution_wrapper_sha256'),
                     ('automat_phase3_metrics.py','metric_producer_sha256'),('automat_longrun_full.py','metric_loader_sha256'),
                     ('Eval.ipynb','author_eval_sha256'),('METRIC_DECISION.md','decision_record_sha256'),('metric-audit.json','scientific_audit_sha256')]:
        require(sha(run/'code'/name)==contract[key],'Frozen code/decision changed: '+name)
    for name,key in [('science.slurm','slurm_script_sha256'),('finalize.slurm','terminal_script_sha256')]:
        require(sha(run/name)==contract[key],'Frozen Slurm script changed: '+name)
    if inputs:
        for name,digest in contract['input_sha256'].items():require(sha(run/'source'/name)==digest,'Scientific input changed: '+name)
    require(invocation_counts(run/'source/agent_view/assets/custom_code/MLP.ipynb',run/'source/reference/impl/src/ref.py')==(0,1),'Avoid author-notebook plus reference double training')


def stop_group(process):
    if process is None or process.poll() is not None:return
    os.killpg(process.pid,signal.SIGTERM)
    try:process.wait(timeout=10)
    except subprocess.TimeoutExpired:os.killpg(process.pid,signal.SIGKILL);process.wait()


def train(run):
    c=contract_for(run);scientific_scope(c,launch=True)
    (run/'attempt.lock').mkdir(exist_ok=False)
    started=now();begin=time.monotonic();process=None;reason=None;failure=None
    previous={}
    def interrupted(number,frame):
        nonlocal reason
        reason='externally_interrupted';stop_group(process)
    for number in (signal.SIGTERM,signal.SIGINT):previous[number]=signal.signal(number,interrupted)
    try:
        verify(run,c)
        versions={name:importlib.metadata.version(name) for name in c['runtime_environment_versions']}
        require(versions==c['runtime_environment_versions'],'Qualified runtime versions changed')
        require(not (run/'outputs').exists(),'Training output root must be fresh')
        with (run/'science.stdout').open('x') as stdout,(run/'science.stderr').open('x') as stderr:
            command=[sys.executable,str(run/'code/automat_longrun.py'),'execute','--run-root',str(run)]
            process=subprocess.Popen(command,stdout=stdout,stderr=stderr,stdin=subprocess.DEVNULL,start_new_session=True)
            next_observation=0.0
            while process.poll() is None:
                elapsed=time.monotonic()-begin
                if reason or elapsed>=c['resource_budget']['science_watchdog_seconds']:
                    reason=reason or 'budget_censored';stop_group(process);break
                if elapsed>=next_observation:
                    paths=[p for p in (run/'outputs').rglob('*') if p.is_file() and not p.is_symlink()]
                    size=sum(p.stat().st_size for p in paths)
                    observation={'at':now(),'elapsed_seconds':elapsed,'logical_output_bytes':size,'output_files':len(paths)}
                    with (run/'progress.jsonl').open('a') as stream:stream.write(json.dumps(observation)+'\n')
                    if size>c['resource_budget']['output_bytes_max']:
                        reason='storage_budget_censored';stop_group(process);break
                    next_observation=elapsed+c['resource_budget']['filesystem_observation_seconds']
                time.sleep(min(2.0,max(.05,c['resource_budget']['science_watchdog_seconds']-elapsed)))
            code=process.wait()
    except BaseException as exc:
        failure={'type':type(exc).__name__,'message':str(exc)};reason=reason or 'execution_or_preflight_error';stop_group(process)
        code=process.returncode if process else None
    finally:
        for number,handler in previous.items():signal.signal(number,handler)
        usage=resource.getrusage(resource.RUSAGE_CHILDREN)
        state=reason or ('source_completed' if code==0 else 'source_execution_error')
        result={'schema_version':1,'state':state,'source_exit_code':code,'failure':failure,'started_at':started,'finished_at':now(),
                'elapsed_seconds':time.monotonic()-begin,'cpu_user_seconds':usage.ru_utime,'cpu_system_seconds':usage.ru_stime,
                'child_max_rss_kib':usage.ru_maxrss,'slurm_job_id':os.environ.get('SLURM_JOB_ID'),'hostname':os.uname().nodename,
                'contract_sha256':sha(run/'contract.json'),'driver_sha256':sha(Path(__file__)),'scope':SCOPE,
                'original_rmse_claim_status':'HOLD','formal_curation_eligible':False}
        atomic(run/'training-state.json',result)
    print(json.dumps({'state':state,'source_exit_code':code}));return 0 if state in ('source_completed','budget_censored','storage_budget_censored') else 1


def compare_author(native,independent,rtol=1e-12,atol=1e-15):
    require(native['best_epoch_zero_based']==independent['best_epoch_zero_based'],'Author NumPy and independent epoch selections disagree')
    labels=('training_last_minibatch','validation_full_fold','test_full_fixed_set')
    comparisons=[]
    for index,label in enumerate(labels):
        for native_key,other_key in [('Avg','mse_mean'),('SD','mse_population_sd')]:
            left=native[native_key][index];right=independent['metrics'][label][other_key]
            require(math.isfinite(left) and math.isfinite(right) and math.isclose(left,right,rel_tol=rtol,abs_tol=atol),'Author/independent numerical discrepancy: '+native_key+'/'+label)
            comparisons.append({'quantity':native_key+'/'+label,'author':left,'independent':right,'absolute_difference':abs(left-right)})
    return comparisons


def primary_displays(native):
    values={'canonical_mean':('0.00044',format(native['Avg'][0],'.5f')),
            'canonical_sd':('0.000054',format(native['SD'][0],'.6f')),
            'paper_sd':('0.0000536',format(native['SD'][0],'.7f'))}
    return {key:{'target':target,'observed':actual,'display_matches':target==actual} for key,(target,actual) in values.items()}


def metrics(run,c):
    verify(run,c)
    output=run/'outputs';analysis=run/'analysis';analysis.mkdir(exist_ok=True)
    historical=load_module(run/'code/automat_longrun_full.py','frozen_completion_loader')
    completion=historical.completion_gate(run)
    indices=sorted(int(p.stem.split('-')[-1]) for p in (output/'checkpoint').glob('model-*.pt'))
    require(indices==list(range(1500)),'Expected all first-fold checkpoints 0..1499')
    epochs=[int(x) for x in re.findall(r'^EPOCH=\s*(\d+)\s*$',(run/'science.stdout').read_text(),flags=re.M)]
    require(epochs==list(range(1500))*10,'Source did not log exactly one 1500x10 schedule')
    attempt=analysis/f'attempt-{time.time_ns()}';attempt.mkdir()
    independent,independent_path=fresh_independent(run,output/'CNN_Accuracy.npy',attempt)
    native_dir=attempt/'author-eval';native_dir.mkdir()
    (native_dir/'CNN_Accuracy.npy').symlink_to(output/'CNN_Accuracy.npy')
    previous=Path.cwd();namespace={'__name__':'__main__'}
    try:
        os.chdir(native_dir)
        with (native_dir/'stdout.txt').open('x') as stdout,(native_dir/'stderr.txt').open('x') as stderr,redirect_stdout(stdout),redirect_stderr(stderr):
            for number,cell in enumerate(json.loads((run/'code/Eval.ipynb').read_text())['cells']):
                if cell['cell_type']=='code':exec(compile(''.join(cell['source']),f'author-Eval.ipynb:cell{number}','exec'),namespace)
        import numpy as np
        index=int(np.argmin(namespace['A'][:,2]))
        native={'best_epoch_zero_based':index,'Avg':[float(v) for v in namespace['A'][index,1:4]],'SD':[float(v) for v in namespace['C'][index,1:4]],
                'definition':'Actual unchanged author NumPy mean/std/argmin; quantities are MSE, not original claimed RMSE',
                'author_eval_sha256':sha(run/'code/Eval.ipynb'),'numpy_version':np.__version__,
                'stdout_sha256':sha(native_dir/'stdout.txt'),'stderr_sha256':sha(native_dir/'stderr.txt')}
    finally:os.chdir(previous)
    require(sha(output/'CNN_Accuracy.npy')==independent['accuracy_sha256'],'Author evaluator modified accuracy input')
    comparisons=compare_author(native,independent,**c['author_parity_numerical_tolerance'])
    checkpoint_recovery=recover_checkpoints(output,index)
    primary={'schema_version':1,'scope':SCOPE,'primary_author_numpy':native,'author_parity':{'passed':True,'six_scalar_comparisons':comparisons},
             'primary_display_diagnostics':primary_displays(native),'independent_display_diagnostics':independent['new_display_precision_diagnostics'],
             'display_boundary_difference':primary_displays(native)!=independent['new_display_precision_diagnostics'],
             'paired_same_epoch_sqrt_diagnostics':independent['metrics'],
             'sqrt_boundary':'Neither aggregation is pooled validation RMSE; training values are only last training-mode minibatch diagnostics',
             'completion':completion,'checkpoint_recovery':checkpoint_recovery,'original_rmse_claim_status':'HOLD','formal_curation_eligible':False,
             'author_artifact_directory':str(native_dir),'independent_metrics_path':independent_path.relative_to(run).as_posix(),'independent_metrics_sha256':sha(independent_path),'contract_sha256':sha(run/'contract.json')}
    primary_path=attempt/'primary-author-metrics.json';atomic(primary_path,primary)
    return primary,primary_path,independent_path


def fresh_independent(run,accuracy,attempt):
    path=attempt/'independent-metrics.json'
    require(not path.exists(),'New independent metric output required')
    subprocess.run([sys.executable,str(run/'code/automat_phase3_metrics.py'),'--accuracy',str(accuracy),
                    '--contract',str(run/'contract.json'),'--output',str(path)],check=True,capture_output=True,text=True)
    result=json.loads(path.read_text())
    require(result['contract_sha256']==sha(run/'contract.json') and result['accuracy_sha256']==sha(accuracy),'Fresh independent metrics have incorrect provenance')
    return result,path


def state_provenance(run,state,c,expected_job_id=None):
    require(state.get('contract_sha256')==sha(run/'contract.json'),'Training state belongs to another contract')
    require(state.get('driver_sha256')==c['driver_sha256'],'Training state belongs to another driver')
    launch=run/'launch-receipt.json'
    if launch.exists():
        receipt=json.loads(launch.read_text())
        require(receipt.get('contract_sha256')==sha(run/'contract.json'),'Frozen launch receipt contract mismatch')
        recorded=receipt.get('source_job_id')
        if expected_job_id is not None:require(str(recorded)==str(expected_job_id),'Frozen launch job mismatch')
        expected_job_id=recorded
    if expected_job_id is not None:require(str(state.get('slurm_job_id'))==str(expected_job_id),'Training state scheduler job mismatch')


def cached_final_provenance(run,result,c,expected_job_id=None):
    require(result.get('contract_sha256')==sha(run/'contract.json') and result.get('driver_sha256')==c['driver_sha256'],'Cached final provenance changed')
    if result.get('state')=='source_complete_author_parity_verified':
        state_provenance(run,result['training_state'],c,expected_job_id)
        require((run/'training-state.json').exists() and json.loads((run/'training-state.json').read_text())==result['training_state'],'Cached successful training state changed')
        for key in ['primary_metrics_path','independent_metrics_path']:
            name=result.get(key);require(isinstance(name,str) and name.startswith('analysis/') and '..' not in Path(name).parts,'Missing selected immutable metrics')
            require(sha(run/name)==result['analysis'][name.removeprefix('analysis/')]['sha256'],'Cached selected metric artifact changed')


def recover_checkpoints(output,selected_epoch):
    import torch
    paths=list(dict.fromkeys([output/'checkpoint/model-0.pt',output/'checkpoint/model-1499.pt',output/f'checkpoint/model-{selected_epoch}.pt']))
    values=[];records=[]
    for path in paths:
        checkpoint=torch.load(path,map_location='cpu',weights_only=True)
        require(isinstance(checkpoint,dict) and {'model_h_state_dict','optimizer2_state_dict'}<=checkpoint.keys(),'Incomplete source checkpoint')
        values.append(checkpoint['model_h_state_dict'])
        records.append({'epoch':int(path.stem.split('-')[-1]),'sha256':sha(path),'readable':True,'keys':sorted(checkpoint)})
    require(values[0].keys()==values[1].keys(),'First/final checkpoint state keys differ')
    deltas={key:float((values[1][key].double()-values[0][key].double()).abs().max()) for key in values[0] if key.endswith(('.weight','.bias'))}
    require(deltas and any(value>0 for value in deltas.values()),'No learned parameter changed between epoch0 and1499')
    return {'checkpoints':records,'changed_parameter_tensors':sum(value>0 for value in deltas.values()),
            'maximum_absolute_parameter_change':max(deltas.values()),'torch_version':torch.__version__,
            'interpretation':'First-fold post-update snapshots only; cannot reconstruct all-fold pre-update dropout minibatch losses'}


def inventory(root):
    return {p.relative_to(root).as_posix():{'bytes':p.stat().st_size,'sha256':sha(p)} for p in sorted(root.rglob('*')) if p.is_file() and not p.is_symlink()}


def finalize(run,expected_job_id=None):
    run.mkdir(parents=True,exist_ok=True)
    with (run/'.finalize.lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX)
        c=contract_for(run)
        if (run/'final-receipt.json').exists():
            existing=json.loads((run/'final-receipt.json').read_text());cached_final_provenance(run,existing,c,expected_job_id);return existing
        started=now();failure=None;parity=None;integrity=False;primary_path=None;independent_path=None
        state=json.loads((run/'training-state.json').read_text()) if (run/'training-state.json').exists() else {'state':'missing_training_state','source_exit_code':None}
        try:
            verify(run,c);integrity=True
            state_provenance(run,state,c,expected_job_id)
            if state['state']=='source_completed' and state['source_exit_code']==0:parity,primary_path,independent_path=metrics(run,c)
        except BaseException as exc:failure={'type':type(exc).__name__,'message':str(exc)}
        successful=state['state']=='source_completed' and state['source_exit_code']==0 and integrity and failure is None and parity is not None
        result={'schema_version':1,'scope':SCOPE,'state':'source_complete_author_parity_verified' if successful else ('scheduler_terminal_without_source_state' if state['state']=='missing_training_state' else ('finalization_or_parity_error' if failure else state['state'])),
                'started_at':started,'finished_at':now(),'contract_sha256':sha(run/'contract.json'),'driver_sha256':c['driver_sha256'],'training_state':state,'input_integrity_after':integrity,
                'finalization_failure':failure,'author_numpy_parity_verified':successful,'primary_metrics_path':primary_path.relative_to(run).as_posix() if primary_path else None,'independent_metrics_path':independent_path.relative_to(run).as_posix() if independent_path else None,'outputs':inventory(run/'outputs') if (run/'outputs').exists() else {},
                'analysis':inventory(run/'analysis') if (run/'analysis').exists() else {},'original_rmse_claim_status':'HOLD','formal_curation_eligible':False,
                'scientific_acceptance':'No binary scientific reward; original RMSE claim remains unresolved','harbor_execution':False}
        atomic(run/'final-receipt.json',result);return result


def followup(run,job_id):
    errors=[];failure=None
    try:
        result=finalize(run,job_id)
        for base,manifest in [('outputs',result['outputs']),('analysis',result['analysis'])]:
            for name,value in manifest.items():
                if sha(run/base/name)!=value['sha256']:errors.append(base+'/'+name)
    except BaseException as exc:failure={'type':type(exc).__name__,'message':str(exc)}
    command=['sacct','-j',job_id,'-nP','--format=JobID,State,ExitCode,Submit,Start,End,Elapsed,AllocCPUS,ReqMem,MaxRSS,TotalCPU,MaxDiskRead,MaxDiskWrite,NodeList']
    try:
        accounting=subprocess.run(command,capture_output=True,text=True,timeout=30)
        text=accounting.stdout+accounting.stderr;accounting_code=accounting.returncode
    except BaseException as exc:text=type(exc).__name__+': '+str(exc);accounting_code=None
    (run/'terminal-accounting.txt').write_text(text)
    receipt={'schema_version':1,'at':now(),'source_job_id':job_id,'followup_job_id':os.environ.get('SLURM_JOB_ID'),
             'final_receipt_sha256':sha(run/'final-receipt.json') if (run/'final-receipt.json').exists() else None,
             'artifact_rehash_passed':not errors and failure is None,'artifact_mismatches':errors,'finalization_failure':failure,
             'accounting_returncode':accounting_code,'accounting_sha256':sha(run/'terminal-accounting.txt'),
             'original_rmse_claim_status':'HOLD','formal_curation_eligible':False}
    require(not (run/'terminal-followup-receipt.json').exists(),'Terminal followup already recorded')
    atomic(run/'terminal-followup-receipt.json',receipt);return receipt


def safe_remote(root):
    require(root.startswith(PREFIX) and '..' not in Path(root).parts and re.fullmatch(r'[A-Za-z0-9/_.-]+',root),'Unsafe or non-isolated remote root')


def remote(host,command,timeout=30):
    return subprocess.run(['ssh','-o','BatchMode=yes','-o','ConnectTimeout=15',host,command],capture_output=True,text=True,timeout=timeout)


def collect(host,root,destination):
    safe_remote(root);destination.mkdir(parents=True,exist_ok=False)
    final=remote(host,'cat '+shlex.quote(root+'/final-receipt.json'))
    if final.returncode==255:raise OSError('Transient SSH transport failure reading terminal receipt')
    require(final.returncode==0,'Remote terminal receipt unavailable')
    result=json.loads(final.stdout);(destination/'final-receipt.json').write_text(final.stdout)
    files=['contract.json','training-state.json','terminal-followup-receipt.json','terminal-accounting.txt']
    aliases={}
    for field,name in [('primary_metrics_path','analysis/primary-author-metrics.json'),('independent_metrics_path','analysis/independent-metrics.json')]:
        selected=result.get(field)
        if selected:
            require(selected.startswith('analysis/') and '..' not in Path(selected).parts,'Unsafe selected metric path')
            aliases[name]=selected;files.append(name)
    if 'CNN_Accuracy.npy' in result.get('outputs',{}):files.append('outputs/CNN_Accuracy.npy')
    receipt={'schema_version':1,'at':now(),'host':host,'remote_root':root,'files':{},'missing_optional':[],'original_rmse_claim_status':'HOLD','formal_curation_eligible':False}
    for name in files:
        remote_name=aliases.get(name,name)
        present=remote(host,'test -f '+shlex.quote(root+'/'+remote_name))
        if present.returncode==255:raise OSError('Transient SSH transport failure during collection')
        if present.returncode:receipt['missing_optional'].append(name);continue
        path=destination/name;path.parent.mkdir(parents=True,exist_ok=True)
        subprocess.run(['scp','-o','BatchMode=yes',host+':'+root+'/'+remote_name,str(path)],check=True,timeout=90)
        receipt['files'][name]=sha(path)
    require('contract.json' in receipt['files'] and sha(destination/'contract.json')==result['contract_sha256'],'Collected contract mismatch')
    if 'training-state.json' in receipt['files']:
        require(json.loads((destination/'training-state.json').read_text())==result['training_state'],'Collected training-state mismatch')
    for name,digest in receipt['files'].items():
        if name.startswith('outputs/'):require(digest==result['outputs'][name.removeprefix('outputs/')]['sha256'],'Collected output mismatch')
        if name.startswith('analysis/'):require(digest==result['analysis'][aliases[name].removeprefix('analysis/')]['sha256'],'Collected analysis mismatch')
    if 'terminal-followup-receipt.json' in receipt['files']:
        follow=json.loads((destination/'terminal-followup-receipt.json').read_text())
        require(follow['final_receipt_sha256']==sha(destination/'final-receipt.json'),'Followup terminal receipt hash mismatch')
        require(follow['artifact_rehash_passed'] is True,'Remote terminal rehash did not pass')
        require('terminal-accounting.txt' in receipt['files'] and follow['accounting_sha256']==receipt['files']['terminal-accounting.txt'],'Terminal accounting binding mismatch')
    if result['state']=='source_complete_author_parity_verified':
        required=set(['contract.json','training-state.json','terminal-followup-receipt.json','terminal-accounting.txt','analysis/primary-author-metrics.json','analysis/independent-metrics.json','outputs/CNN_Accuracy.npy'])
        require(required<=receipt['files'].keys(),'Successful run is missing promised collection artifacts')
    receipt['selected_remote_metric_paths']=aliases
    if result['state']=='source_complete_author_parity_verified':
        state=json.loads((destination/'training-state.json').read_text());contract=json.loads((destination/'contract.json').read_text())
        require(state['contract_sha256']==result['contract_sha256'] and state['driver_sha256']==contract['driver_sha256']==result['driver_sha256'],'Collected successful state provenance mismatch')
        require(str(state['slurm_job_id'])==str(follow['source_job_id']),'Collected training/followup job identity mismatch')
    receipt['source_terminal_state']=result['state'];receipt['scientific_pass_imputed']=False
    atomic(destination/'collect-receipt.json',receipt);return receipt


def watch(host,root,destination,seconds=90000,interval=60):
    safe_remote(root);require(seconds>0 and 1<=interval<=3600,'Invalid bounded watch timing')
    destination.mkdir(parents=True,exist_ok=False)
    start=time.time();network_errors=0;attempt=0
    atomic(destination/'watch-started.json',{'pid':os.getpid(),'started_at':now(),'deadline_unix':start+seconds,'poll_interval_seconds':interval,'resubmit':False})
    while time.time()-start<seconds:
        try:
            status=remote(host,'test -f '+shlex.quote(root+'/terminal-followup-receipt.json'))
            if status.returncode==255:raise OSError('SSH transport return255')
            if status.returncode==0:
                attempt+=1;folder=destination/f'collect-attempt-{attempt:03d}'
                receipt=collect(host,root,folder)
                completed=destination/'collected';os.replace(folder,completed)
                atomic(destination/'watch-terminal.json',{'state':'collected','at':now(),'network_error_count':network_errors,'collection_root':str(completed),'collection_receipt_sha256':sha(completed/'collect-receipt.json')});return receipt
        except (subprocess.TimeoutExpired,OSError,subprocess.CalledProcessError) as exc:
            network_errors+=1
            with (destination/'watch-network-errors.jsonl').open('a') as stream:stream.write(json.dumps({'at':now(),'error_type':type(exc).__name__,'network_error_count':network_errors})+'\n')
        except BaseException as exc:
            terminal={'state':'watch_fatal_error','at':now(),'error_type':type(exc).__name__,'message':str(exc),'network_error_count':network_errors,'scientific_pass_imputed':False}
            atomic(destination/'watch-terminal.json',terminal);return terminal
        time.sleep(min(interval,max(0,start+seconds-time.time())))
    atomic(destination/'watch-terminal.json',{'state':'watch_timeout','at':now(),'network_error_count':network_errors,'note':'Remote Slurm afterany receipts remain durable; no training retry or scientific failure imputation'})
    return {'state':'watch_timeout'}


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('action',choices=['preflight','train','finalize','followup','collect','watch']);p.add_argument('--run-root',type=Path);p.add_argument('--job-id');p.add_argument('--host',default='skipjack');p.add_argument('--remote-root');p.add_argument('--output-dir',type=Path);p.add_argument('--seconds',type=float,default=90000);p.add_argument('--poll-seconds',type=float,default=60)
    a=p.parse_args()
    if a.action in ('collect','watch'):
        require(a.remote_root is not None and a.output_dir is not None,'--remote-root and --output-dir required')
        result=collect(a.host,a.remote_root,a.output_dir) if a.action=='collect' else watch(a.host,a.remote_root,a.output_dir,a.seconds,a.poll_seconds)
    else:
        require(a.run_root is not None,'--run-root required');run=a.run_root.resolve()
        if a.action=='preflight':c=contract_for(run);scientific_scope(c,launch=True);verify(run,c);result={'preflight':'passed'}
        elif a.action=='train':raise SystemExit(train(run))
        elif a.action=='finalize':result=finalize(run,a.job_id)
        else:require(a.job_id is not None and a.job_id.isdigit(),'Numeric source --job-id required');result=followup(run,a.job_id)
    print(json.dumps(result if a.action not in ('finalize',) else {'state':result['state'],'original_rmse_claim_status':'HOLD'}))


if __name__=='__main__':main()
