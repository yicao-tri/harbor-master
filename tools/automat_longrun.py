"""Bounded AutoMat Slurm lifecycle and unchanged 0005 training execution.

The full 1500-epoch, ten-fold source schedule is never shortened. A watchdog
can censor it; a recovered checkpoint is not scientific claim reproduction.
"""
from __future__ import annotations
import argparse
import hashlib
import json
import os
from pathlib import Path
import resource
import signal
import subprocess
import sys
import time

SOURCE_FILES = ('agent_view/assets/custom_code/MLP.ipynb', 'reference/impl/src/ref.py',
                'agent_view/assets/input_data/xlo.npy', 'agent_view/assets/input_data/ylo.npy',
                'agent_view/assets/input_data/xlo_test.npy', 'agent_view/assets/input_data/ylo_test.npy',
                'meta/provenance.json')


def sha(path):
    h = hashlib.sha256()
    with path.open('rb') as f:
        for block in iter(lambda: f.read(1024*1024), b''):
            h.update(block)
    return h.hexdigest()


def verify_inputs(run):
    contract = json.loads((run / 'contract.json').read_text())
    if contract.get('execution_wrapper_sha256') and sha(Path(__file__)) != contract['execution_wrapper_sha256']:
        raise ValueError('Execution wrapper changed after design freeze')
    if contract.get('slurm_script_sha256') and sha(run/'science.slurm') != contract['slurm_script_sha256']:
        raise ValueError('Allocation script changed after design freeze')
    for name, expected in contract['input_sha256'].items():
        if sha(run / 'source' / name) != expected:
            raise ValueError(f'Input changed: {name}')
    return contract


def execute(run):
    """Only called in the bounded allocation; exact source bytes are executed."""
    verify_inputs(run)
    output = run / 'outputs'
    output.mkdir(exist_ok=True)
    (output / 'checkpoint').mkdir(exist_ok=True)
    for name in ('xlo.npy', 'ylo.npy', 'xlo_test.npy', 'ylo_test.npy'):
        (output / name).symlink_to(run / 'source/agent_view/assets/input_data' / name)
    os.chdir(output)
    notebook = run / 'source/agent_view/assets/custom_code/MLP.ipynb'
    namespace = {'__name__': '__main__'}
    for index, cell in enumerate(json.loads(notebook.read_text())['cells']):
        if cell['cell_type'] == 'code':
            exec(compile(''.join(cell['source']), f'{notebook}:cell{index}', 'exec'), namespace)
    reference = run / 'source/reference/impl/src/ref.py'
    exec(compile(reference.read_text(), str(reference), 'exec'), namespace)


def worker(run, seconds=600, byte_limit=4*1024**3):
    contract = verify_inputs(run)
    if (run / 'worker_receipt.json').exists():
        raise ValueError('Refusing duplicate scientific execution in an existing run')
    import importlib.metadata as metadata
    versions = {}
    for name in ('torch', 'numpy', 'scikit-learn', 'scipy', 'matplotlib', 'bayesian-optimization'):
        try:
            versions[name] = metadata.version(name)
        except metadata.PackageNotFoundError:
            versions[name] = None
    start = time.time()
    reason = None
    with (run / 'science.stdout').open('w') as stdout, (run / 'science.stderr').open('w') as stderr:
        proc = subprocess.Popen([sys.executable, '-u', str(Path(__file__).resolve()), 'execute', '--run-root', str(run)],
                                stdout=stdout, stderr=stderr, start_new_session=True)
        while proc.poll() is None:
            elapsed = time.time()-start
            files = [p for p in (run / 'outputs').rglob('*') if p.is_file() and not p.is_symlink()]
            size = sum(p.stat().st_size for p in files)
            if elapsed >= seconds or size > byte_limit:
                reason = 'budget_censored' if elapsed >= seconds else 'storage_budget_censored'
                os.killpg(proc.pid, signal.SIGTERM)
                try:
                    proc.wait(timeout=10)
                except subprocess.TimeoutExpired:
                    os.killpg(proc.pid, signal.SIGKILL)
                    proc.wait()
                break
            time.sleep(min(2.0, max(.05, seconds-elapsed)))
        code = proc.wait()
    usage = resource.getrusage(resource.RUSAGE_CHILDREN)
    files = [p for p in sorted((run / 'outputs').rglob('*')) if p.is_file() and not p.is_symlink()]
    outputs = {p.relative_to(run).as_posix(): {'bytes': p.stat().st_size, 'sha256': sha(p)} for p in files}
    recovery = []
    checkpoint_paths = [p for p in files if p.parent.name == 'checkpoint']
    if checkpoint_paths:
        import torch
        for checkpoint in dict.fromkeys([checkpoint_paths[0], checkpoint_paths[-1]]):
            try:
                value = torch.load(checkpoint, map_location='cpu', weights_only=True)
                recovery.append({'path': checkpoint.relative_to(run).as_posix(), 'readable': True, 'keys': sorted(value)})
            except Exception as exc:
                recovery.append({'path': checkpoint.relative_to(run).as_posix(), 'readable': False, 'error_type': type(exc).__name__})
    receipt = {'schema_version': 1, 'worker_sha256': sha(Path(__file__)), 'checkpoint_recovery': recovery, 'task_id': 'AUTOMAT-0005', 'contract_sha256': sha(run/'contract.json'),
               'state': reason or ('source_compute_completed' if code == 0 else 'execution_error'),
               'source_exit_code': code, 'wall_seconds': time.time()-start, 'watchdog_seconds': seconds,
               'slurm_job_id': os.environ.get('SLURM_JOB_ID'), 'hostname': os.uname().nodename,
               'environment_versions': versions, 'python': sys.version, 'cpu_user_seconds': usage.ru_utime,
               'cpu_system_seconds': usage.ru_stime, 'child_max_rss_kib': usage.ru_maxrss,
               'outputs': outputs, 'checkpoint_count': sum('/checkpoint/' in name for name in outputs),
               'input_integrity_after': all(sha(run/'source'/name) == value for name,value in contract['input_sha256'].items()),
               'scientific_claim_verdict': 'not_evaluated', 'harbor_execution': False,
               'interpretation': 'Actual unchanged source-training lifecycle qualification, not complete claim reproduction or Harbor parity.'}
    (run/'worker_receipt.json').write_text(json.dumps(receipt, indent=2, sort_keys=True)+'\n')
    return receipt


def remote_command(host, argv):
    import shlex
    return subprocess.run(['ssh', '-o', 'BatchMode=yes', host, shlex.join(argv)], capture_output=True, text=True, check=True)


def status(host, job):
    if not job.isdigit():
        raise ValueError('Expected numeric Slurm job id')
    return remote_command(host, ['sacct', '-j', job, '--parsable2', '--noheader', '--format',
                                 'JobID,State,ExitCode,Elapsed,AllocCPUS,ReqMem,MaxRSS,TotalCPU,NodeList']).stdout


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('action', choices=['execute','worker','status','cancel','submit','retrieve'])
    p.add_argument('--run-root', type=Path)
    p.add_argument('--seconds', type=float, default=600)
    p.add_argument('--host', default='skipjack')
    p.add_argument('--job-id')
    p.add_argument('--receipt', type=Path)
    p.add_argument('--remote-root')
    p.add_argument('--output-dir', type=Path)
    a = p.parse_args()
    if a.action in ('execute','worker'):
        if a.run_root is None: p.error('--run-root required')
        run = a.run_root.resolve()
        if a.action == 'execute': execute(run)
        else: print(json.dumps(worker(run,a.seconds)))
    elif a.action == 'status':
        print(status(a.host,a.job_id))
    elif a.action == 'submit':
        if not a.remote_root or not a.remote_root.startswith('/home/jhu/ycao73/scratch_pclancy3/yi/automat-harbor/'):
            p.error('Submission must use the isolated Yi AutoMat scratch prefix')
        if '..' in Path(a.remote_root).parts or any(c not in 'abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789/._-' for c in a.remote_root):
            p.error('Remote run root must be a literal safe path without traversal')
        if a.receipt is None or a.receipt.exists(): p.error('A new --receipt is required')
        a.receipt.parent.mkdir(parents=True,exist_ok=True)
        Path(str(a.receipt)+'.submission-lock').mkdir(exist_ok=False)
        result = remote_command(a.host, ['sbatch', '--parsable', a.remote_root.rstrip('/')+'/science.slurm'])
        import re
        candidates = [s.split(';')[0] for s in result.stdout.splitlines() if re.fullmatch(r'\d+(;[^ ]+)?',s)]
        if len(candidates) != 1: raise ValueError('Ambiguous submission result: inspect scheduler before any retry')
        a.receipt.parent.mkdir(parents=True,exist_ok=True)
        receipt = {'job_id': candidates[0], 'host': a.host, 'remote_root': a.remote_root,
                   'submission_stdout': result.stdout, 'scope': 'one original-schedule bounded training attempt'}
        a.receipt.write_text(json.dumps(receipt,indent=2)+'\n')
        print(json.dumps(receipt))
    elif a.action == 'retrieve':
        if a.receipt is None or a.output_dir is None: p.error('--receipt and --output-dir required')
        record = json.loads(a.receipt.read_text())
        a.output_dir.mkdir(parents=True,exist_ok=False)
        for name in ('worker_receipt.json','setup_receipt.json','contract.json','science.stdout','science.stderr'):
            subprocess.run(['scp',record['host']+':'+record['remote_root'].rstrip('/')+'/'+name,str(a.output_dir/name)],check=True)
        (a.output_dir/'sacct.txt').write_text(status(record['host'],record['job_id']))
        print(json.dumps({'retrieved':str(a.output_dir),'job_id':record['job_id']}))
    else:
        if not a.job_id or not a.job_id.isdigit(): p.error('numeric --job-id required')
        if a.receipt is None: p.error('Cancellation requires its recorded --receipt')
        record = json.loads(a.receipt.read_text())
        if record.get('job_id') != a.job_id or record.get('host') != a.host:
            p.error('Refusing to cancel a job not matching its submission receipt')
        print(remote_command(a.host,['scancel',a.job_id]).stdout)


if __name__ == '__main__':
    main()
