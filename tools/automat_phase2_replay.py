"""Post-hoc isolated execution of actual phase2 agent submissions, not new attempts."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess


def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()


def replay(receipt,work,output):
    if work.exists() or output.exists():raise ValueError('Use fresh replay paths')
    campaign=json.loads(receipt.read_text());work.mkdir(parents=True)
    dockerfile='FROM python:3.12-slim@sha256:5b5fe805d367f8f5a359ded6ab2652b7f9a206453ee6ee789c0045ba6ec15016\nRUN python -m pip install --no-cache-dir numpy==2.2.6 && python -m pip install --no-cache-dir --index-url https://download.pytorch.org/whl/cpu torch==2.6.0\nWORKDIR /app\n'
    (work/'Dockerfile').write_text(dockerfile)
    tag='automat-phase2-agent-replay:torch-2.6.0'
    with (work/'build.log').open('w') as log:
        subprocess.run(['docker','build','-t',tag,str(work)],check=True,stdout=log,stderr=subprocess.STDOUT)
    image=subprocess.run(['docker','image','inspect',tag,'--format','{{.Id}}'],check=True,text=True,capture_output=True).stdout.strip()
    rows=[]
    for trial in campaign['trials']:
        if trial['agent']!='codex':continue
        task=trial['task'];snapshot=Path(campaign['private_raw_root'])/'tasks'/task
        results=list(Path(trial['job']).glob('*/result.json'))
        if len(results)!=1:raise ValueError('Expected one terminal model attempt')
        original=results[0].parent/'artifacts/app/output'
        dst=work/task;dst.mkdir();shutil.copy2(original/'analysis.py',dst/'analysis.py')
        command=['docker','run','--rm','--network','none','--read-only','--cap-drop','ALL','--security-opt','no-new-privileges',
                 '--pids-limit','64','--memory','1536m','--cpus','1','--tmpfs','/tmp',
                 '-v',str((snapshot/'environment/agent_view').resolve())+':/app/agent_view:ro',
                 '-v',str(dst.resolve())+':/app/output',image,'python','-B','/app/output/analysis.py']
        with (work/(task+'.log')).open('w') as log:
            subprocess.run(command,check=True,stdout=log,stderr=subprocess.STDOUT,timeout=120)
        number=task.rsplit('-',1)[1]
        verify=command[:command.index(image)]+['-v',str((snapshot/'tests').resolve())+':/tests:ro',image,'python','-B','/tests/runtime.py',
               'verify','--claim-id',number,'--assets','/app/agent_view/assets','--output','/app/output','--report','/app/output/replay-verification.json']
        subprocess.run(verify,check=True,capture_output=True,text=True,timeout=120)
        checks={name:sha(original/name)==sha(dst/name) for name in ('analysis.py','predictions.npz','result.json','report.md')}
        report=json.loads((dst/'replay-verification.json').read_text())
        rows.append({'task':task,'input_analysis_reused':True,'regenerated_files':['predictions.npz','result.json','report.md'],
                     'byte_identity':checks,'verification':report,'command':command,'verification_command':verify,
                     'output_sha256':{name:sha(dst/name) for name in checks},'source_analysis_sha256':sha(original/'analysis.py')})
    result={'schema_version':1,'scope':'post-hoc source-code replay of two actual submissions; not additional agent attempts',
            'source_receipt_sha256':sha(receipt),'docker_image':image,'dockerfile':dockerfile,'network':'none',
            'credentials_mounted':False,'private_raw_root':str(work.resolve()),'replays':rows,'curation_eligible':False}
    output.parent.mkdir(parents=True,exist_ok=True);output.write_text(json.dumps(result,indent=2)+'\n')
    return result


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--receipt',type=Path,required=True);p.add_argument('--work-dir',type=Path,required=True);p.add_argument('--output',type=Path,required=True)
    a=p.parse_args();r=replay(a.receipt,a.work_dir,a.output);print(json.dumps({'replays':len(r['replays']),'all_byte_identical':all(all(t['byte_identity'].values()) for t in r['replays'])}))
if __name__=='__main__':main()
