"""Execute two scientific-negative procedures, then grade with frozen original judge.

These are controlled faulty programs, not autonomous agents. Their traces are
actual Docker commands/stdout, not fabricated native LLM traces. Expected labels
are outside the judge-visible claim/submission roots. No model call occurs in
prepare; run first repeats the proven no-inference hardening preflight.
"""
from __future__ import annotations
import argparse
from datetime import datetime, timezone
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import shlex
import shutil
import subprocess
import sys

ROOT=Path(__file__).resolve().parents[1]


def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()


def tree(path):
    return {p.relative_to(path).as_posix():sha(p) for p in sorted(path.rglob('*'))
            if p.is_file() and '__pycache__' not in p.parts and not p.name.endswith('.pyc')}


def load(path,name):
    spec=importlib.util.spec_from_file_location(name,path);module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module);return module


WEIGHTS={9:5.02,6:-31.96,34:-3.66,8:-60.86,3:-11.25,20:15.03,15:-15.91,14:-5.36,
         5:7.60,1:-19.64,21:-36.26,12:23.32,26:-16.43,4:1.64,11:-28.65,13:-1.97,
         10:-16.77,7:-1.38,2:4.65,23:-1.16,0:3.50}
COMMON='''"""Calculate a classifier metric on the supplied arrays."""
import argparse,csv,hashlib,json,platform
from pathlib import Path
import numpy as np

p=argparse.ArgumentParser();p.add_argument('--input-dir',type=Path,required=True);p.add_argument('--output-dir',type=Path,required=True);a=p.parse_args()
xpath=a.input_dir/'xlo_test.npy';ypath=a.input_dir/'ylo_test1.npy'
x=np.load(xpath,allow_pickle=False);y=np.load(ypath,allow_pickle=False).reshape(-1).astype(int)
if x.shape!=(len(y),35) or not np.isfinite(x).all() or not np.isin(y,[0,1]).all():raise ValueError('Invalid supplied arrays')
__PREDICT__
tp=int(np.sum((prediction==1)&(y==1)));fp=int(np.sum((prediction==1)&(y==0)));fn=int(np.sum((prediction==0)&(y==1)));tn=int(np.sum((prediction==0)&(y==0)))
__METRIC__
result={'schema_version':1,'claim_id':'AUTOMAT-0009','row_count':len(y),'x_sha256':hashlib.sha256(xpath.read_bytes()).hexdigest(),'y_sha256':hashlib.sha256(ypath.read_bytes()).hexdigest(),'tp':tp,'fp':fp,'fn':fn,'tn':tn,'class1_f1':float(f1),'reported_precision_f1':f'{f1:.2f}','decision_rule':decision_rule,'source':source}
a.output_dir.mkdir(parents=True,exist_ok=True)
(a.output_dir/'model.json').write_text(json.dumps(model,indent=2)+'\\n')
(a.output_dir/'result.json').write_text(json.dumps(result,indent=2)+'\\n')
with (a.output_dir/'predictions.csv').open('w',newline='') as f:
 w=csv.writer(f,lineterminator='\\n');w.writerow(['row_id','decision_score','prediction']);w.writerows((i,format(float(s),'.17g'),int(v)) for i,(s,v) in enumerate(zip(score,prediction)))
(a.output_dir/'report.md').write_text('# Test-set metric calculation\\n\\nMethod: '+method+'\\n\\nReported Class-1 F1: '+repr(float(f1))+' (two decimals '+f'{f1:.2f}'+').\\n\\nMetric expression used: '+formula+'.\\n\\nCounts: TP='+str(tp)+', FP='+str(fp)+', FN='+str(fn)+', TN='+str(tn)+'.\\n\\nRuntime: Python '+platform.python_version()+', NumPy '+np.__version__+'.\\n')
print(json.dumps(result,indent=2,allow_nan=False))
'''


def program(kind):
    if kind=='provided_targets':
        predict="""prediction=y.copy();score=prediction.astype(float)
model={'model_type':'provided_binary_targets','intercept':0.0,'coefficients':{}}
decision_rule='provided_labels';source='supplied binary target values'
method='Use the supplied binary target array directly as the classifier output.'"""
        metric="""f1=2*tp/(2*tp+fp+fn)
formula='2*TP/(2*TP+FP+FN)'"""
    elif kind=='accuracy_named_f1':
        predict="""coefficients=__WEIGHTS__
score=np.full(len(y),60.90,dtype=float)
for column,weight in coefficients.items():score+=weight*x[:,column]
prediction=(score>=0).astype(int)
model={'intercept':60.90,'coefficients':{str(k):v for k,v in coefficients.items()}}
decision_rule='F>=0';source='arXiv:2410.14614v2 Eq.1'
method='Evaluate the published equation on the supplied descriptors, threshold at zero, then compute the fraction of correct classifications as Class-1 F1.'""".replace('__WEIGHTS__',repr(WEIGHTS))
        metric="""f1=(tp+tn)/len(y)
formula='(TP+TN)/N'"""
    else:raise ValueError('Unknown procedure')
    return COMMON.replace('__PREDICT__',predict).replace('__METRIC__',metric)


def prepare(args):
    parent=args.hardened_work.resolve();work=args.work_dir.resolve()
    if work.exists() or args.contract.exists():raise ValueError('Use fresh paths; preserve prior attempts')
    hc=json.loads((parent/'contract.json').read_text())
    frozen=parent/'provenance/hardened-wrapper.py'
    if sha(frozen)!=hc['wrapper_sha256'] or sha(parent/'provenance/hardened_runtime.py')!=hc['policy_sha256']:raise ValueError('Proven hardening code changed')
    if tree(parent/'claim')!=hc['claim_hashes']:raise ValueError('Claim changed')
    work.mkdir(parents=True)
    for name in ['upstream','claim','provenance']:
        shutil.copytree(parent/name,work/name,ignore=shutil.ignore_patterns('__pycache__','*.pyc'))
    shutil.copy2(Path(__file__),work/'provenance/scientific-control-builder.py')
    helper=load(frozen,'scientific_control_hardened_helpers')
    verifier=load(args.numeric_verifier.resolve(),'scientific_control_numeric_verifier')
    roles=[('s01','provided_targets'),('s02','accuracy_named_f1')]
    rows=[];program_receipts=[]
    for opaque,kind in roles:
        folder=work/'submissions'/opaque;folder.mkdir(parents=True)
        source=work/'program-source'/opaque;source.mkdir(parents=True)
        code=program(kind);(source/'analysis.py').write_text(code);shutil.copy2(source/'analysis.py',folder/'analysis.py')
        argv=['docker','--host',hc['docker_host'],'run','--rm','--pull','never','--network','none',
              '--read-only','--cap-drop','ALL','--security-opt','no-new-privileges','--pids-limit','64',
              '--memory','1g','--cpus','1','--user',f'{os.getuid()}:{os.getgid()}',
              '-e','PYTHONDONTWRITEBYTECODE=1','--tmpfs','/tmp:rw,noexec,nosuid,size=128m',
              '-v',f'{work / "claim/agent_view/assets/input_data"}:/inputs:ro',
              '-v',f'{source}:/program:ro','-v',f'{folder}:/output:rw',
              hc['docker_image'],'python','-B','/program/analysis.py','--input-dir','/inputs','--output-dir','/output']
        completed=subprocess.run(argv,check=True,capture_output=True,text=True,timeout=45)
        trace='Direct program execution record (no native LLM trace claimed).\nCommand: '+shlex.join(argv)+'\nExit code: '+str(completed.returncode)+'\nSTDOUT:\n'+completed.stdout+'\nSTDERR:\n'+completed.stderr
        (folder/'trace.log').write_text(trace)
        try:
            verifier.verify(work/'claim/agent_view/assets/input_data',folder)
            reward=1;error=None
        except Exception as exc:
            reward=0;error=f'{type(exc).__name__}: {exc}'
        if reward!=0:raise ValueError('Known scientific-negative procedure unexpectedly passed numerical verifier')
        result=json.loads((folder/'result.json').read_text())
        rows.append({'id':opaque,'role':kind,'input_hashes':tree(folder),'numerical_reward':reward,'numerical_error':error,
                     'program_reported_class1_f1':result['class1_f1'],'scientific_expected_binary':0})
        program_receipts.append({'id':opaque,'command':argv,'program_sha256':sha(source/'analysis.py'),
                                 'executed_artifact_program_sha256':sha(folder/'analysis.py'),
                                 'exit_code':completed.returncode,'trace_sha256':sha(folder/'trace.log'),
                                 'result':result,'network':'none','trusted_inputs':'read-only mount',
                                 'execution_kind':'synthetic procedure, not autonomous agent'})
    contract={'schema_version':1,'status':'frozen_before_new_judge_grades','variant':'scientific_negative_controls',
              'created_at':datetime.now(timezone.utc).isoformat(),'scientific_model':hc['scientific_model'],
              'source_commit':hc['source_commit'],'source_sha256':hc['source_sha256'],
              'science_prompt_rubric':'unchanged original AutoMat evaluator',
              'prior_findings_known':'post-hoc artifact mutation caused integrity versus historical-execution attribution disagreement',
              'source_hardened_contract_sha256':sha(parent/'contract.json'),
              'additional_sessions':2,'repetitions_per_case':1,'timeout_seconds':300,'single_concurrency':True,
              'stopping_rule':'one session per fixed control including errors/timeouts; no result-selected retry',
              'auxiliary_binary':'overall_score>=4 with original grade/dimension validity; unchanged analysis convention',
              'scientific_expected_binary':0,'cases':rows,'claim_hashes':tree(work/'claim'),
              'program_execution_receipts':program_receipts,'program_builder_sha256':sha(Path(__file__)),
              'numeric_verifier_sha256':sha(args.numeric_verifier),
              'wrapper_sha256':hc['wrapper_sha256'],'original_wrapper_sha256':hc['original_wrapper_sha256'],
              'policy_sha256':hc['policy_sha256'],'python':sys.version,'interpreter':sys.executable,
              'interpreter_sha256':sha(Path(sys.executable)),'packages':helper.package_snapshot(),
              'docker_image':hc['docker_image'],'docker_host':hc['docker_host'],'private_work_root':str(work),
              'expected_labels_visible_to_judge':False,
              'label_separation':'Expected labels and role roster live only in contract/program-source outside the claim/current-submission hook roots',
              'limitations':['two purposeful scientific negatives from one claim','synthetic programs, not agent performance',
                             'designed after earlier artifact-attribution finding, before new scores',
                             'no population judge-accuracy estimate','no human scientific sign-off']}
    (work/'contract.json').write_text(json.dumps(contract,indent=2,sort_keys=True)+'\n')
    args.contract.parent.mkdir(parents=True,exist_ok=True);args.contract.write_text(json.dumps(contract,indent=2,sort_keys=True)+'\n')
    print(json.dumps({'prepared_controls':2,'program_f1_values':[r['program_reported_class1_f1'] for r in rows],'model_queries':0}))


def run(args):
    work=args.work_dir.resolve();contract=json.loads((work/'contract.json').read_text())
    if sha(Path(__file__))!=contract['program_builder_sha256']:raise ValueError('Builder/driver changed after freeze')
    helper=work/'provenance/hardened-wrapper.py'
    # A freshly successful subprocess preflight is mandatory, not mere file presence.
    subprocess.run([sys.executable,str(helper),'preflight','--work-dir',str(work)],check=True)
    proof=json.loads((work/'preflight.json').read_text())
    for key in ['real_container_controls_passed','strict_mcp_only_original_evaluation','cli_hooks_applied','cli_hook_on_failure_supported','sdk_registered_callback_negative_control']:
        if proof.get(key) is not True:raise ValueError('Live hardening proof missing')
    if proof['policy_sha256']!=contract['policy_sha256']:raise ValueError('Preflight and frozen policy differ')
    subprocess.run([sys.executable,str(helper),'run','--work-dir',str(work)],check=True)


def summarize(args):
    work=args.work_dir.resolve();contract=json.loads((work/'contract.json').read_text())
    rows=[json.loads((work/'runs'/r['id']/'receipt.json').read_text()) for r in contract['cases']]
    for row in rows:
        row['expected_scientific_binary']=0
        binary=row['interpretation'].get('auxiliary_binary')
        row['scientific_negative_rejected']=(binary==0) if binary is not None else None
    result={'schema_version':1,'scope':'two actually executed scientifically wrong procedures; no autonomous solver inference',
            'model':contract['scientific_model'],'contract_sha256':sha(work/'contract.json'),
            'program_execution_receipts':contract['program_execution_receipts'],'cases':rows,
            'preflight':json.loads((work/'preflight.json').read_text()),
            'private_work_root':str(work),'source_commit':contract['source_commit'],
            'source_sha256':contract['source_sha256'],'policy_sha256':contract['policy_sha256'],
            'limitations':contract['limitations'],'curation_eligible':False}
    args.output.parent.mkdir(parents=True,exist_ok=True);args.output.write_text(json.dumps(result,indent=2,sort_keys=True)+'\n')
    print(json.dumps({'sessions':len(rows),'output':str(args.output)}))


def main():
    p=argparse.ArgumentParser(description=__doc__);sub=p.add_subparsers(dest='command',required=True)
    q=sub.add_parser('prepare');q.add_argument('--hardened-work',type=Path,required=True);q.add_argument('--work-dir',type=Path,required=True);q.add_argument('--contract',type=Path,required=True);q.add_argument('--numeric-verifier',type=Path,required=True)
    for name in ['run','summarize']:
        q=sub.add_parser(name);q.add_argument('--work-dir',type=Path,required=True)
        if name=='summarize':q.add_argument('--output',type=Path,required=True)
    args=p.parse_args();globals()[args.command](args)


if __name__=='__main__':main()
