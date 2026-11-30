"""Execute a frozen multi-family Harbor feasibility schedule and retain every run."""
import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys

from harbor.models.task.config import TaskConfig
from harbor_master.tasks.model import digest_dir

ROOT=Path(__file__).resolve().parents[1]

def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()


def execute(tasks, work, output, contract_path, agents=False):
    if work.exists() or output.exists():raise ValueError('Use fresh immutable work/receipt paths')
    contract=json.loads(contract_path.read_text())
    for name,digest in contract['task_digests'].items():
        if digest_dir(tasks/name)!=digest:raise ValueError('Task differs from frozen experiment contract')
        TaskConfig.model_validate_toml((tasks/name/'task.toml').read_text())
    work.mkdir(parents=True)
    snapshots=work/'tasks';shutil.copytree(tasks,snapshots,ignore=shutil.ignore_patterns('__pycache__','*.pyc'))
    shutil.copy2(Path(__file__),work/'runner.py')
    shutil.copy2(contract_path,work/'contract.json')
    rows=[]
    schedule=[(name,agent,k,None) for name in sorted(contract['task_digests'])
              for agent,n in [('oracle',contract['oracle_repetitions']),('nop',contract['noop_repetitions'])]
              for k in range(n)]
    if agents:
        schedule += [(name,a['agent'],0,a) for name in sorted(contract['task_digests']) for a in contract['agents']]
    for name,agent,k,entry in schedule:
        jobname=f'{name}-{agent}-{k+1}'
        command=[str(Path(sys.executable).parent/'harbor'),'run','--path',str(snapshots/name),
                 '--agent',agent,'--jobs-dir',str(work/'jobs'),'--job-name',jobname,'--n-concurrent','1',
                 '--artifact','/app/output','--quiet']
        if entry:command+=['--model',entry['model'],'--ak','version='+entry['version'],'--ak','reasoning_effort='+entry['reasoning_effort']]
        env=os.environ.copy()
        if agent=='codex':env['CODEX_FORCE_AUTH_JSON']='true'
        with (work/(jobname+'.log')).open('w') as log:
            exit_code=subprocess.run(command,env=env,stdout=log,stderr=subprocess.STDOUT).returncode
        job=work/'jobs'/jobname
        results=sorted(job.glob('*/result.json'))
        row={'task':name,'agent':agent,'attempt':k+1,'command':command,'exit_code':exit_code,'job':str(job.resolve())}
        if len(results)!=1:
            row.update(status='infrastructure_error',error='Expected one terminal Harbor trial result')
        else:
            path=results[0];r=json.loads(path.read_text());error=r.get('exception_info')
            rewards=(r.get('verifier_result') or {}).get('rewards') or {};reward=rewards.get('reward')
            vf=path.parent/'verifier/verification.json'
            row.update(status='infrastructure_error' if error else 'terminal',reward=reward,error=error,
                       agent_info=r.get('agent_info'),agent_execution=r.get('agent_execution'),usage=r.get('agent_result'),
                       verification=json.loads(vf.read_text()) if vf.exists() else None,
                       trial_sha256=sha(path),job_sha256=sha(job/'result.json'),task_checksum=r.get('task_checksum'),
                       artifacts={str(p.relative_to(path.parent/'artifacts')):sha(p) for p in sorted((path.parent/'artifacts').rglob('*')) if p.is_file()})
        rows.append(row)
        receipt={'schema_version':1,'created_at_utc':datetime.now(timezone.utc).isoformat(),
                 'scope':'multi-family feasibility, not curation acceptance','contract_sha256':sha(contract_path),
                 'runner_sha256':sha(work/'runner.py'),'task_digests':contract['task_digests'],
                 'python':sys.version,'private_raw_root':str(work.resolve()),'trials':rows,'curation_eligible':False}
        output.parent.mkdir(parents=True,exist_ok=True);output.write_text(json.dumps(receipt,indent=2)+'\n')
        expected=1.0 if agent=='oracle' else 0.0 if agent=='nop' else None
        if not entry and (row['status']!='terminal' or row.get('reward')!=expected):
            raise RuntimeError('Qualification failed; retained terminal receipt: '+jobname)
    return receipt


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--tasks-dir',type=Path,required=True);p.add_argument('--work-dir',type=Path,required=True)
    p.add_argument('--receipt',type=Path,required=True);p.add_argument('--contract',type=Path,default=ROOT/'docs/automat/phase2/experiment-contract.json');p.add_argument('--include-agents',action='store_true')
    a=p.parse_args();r=execute(a.tasks_dir,a.work_dir,a.receipt,a.contract,a.include_agents);print(json.dumps({'trials':len(r['trials']),'receipt':str(a.receipt)}))
if __name__=='__main__':main()
