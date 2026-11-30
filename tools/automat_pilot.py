"""Run no-key Harbor oracle/no-op checks on a real AutoMat task overlay.

Generated private assets and raw logs stay in --work-dir. The compact receipt
contains only hashes, commands and diagnostic outcomes. Separates numerical criterion evidence from original-judge parity and
curation eligibility. Requires an existing Docker daemon.
"""
from __future__ import annotations
import argparse
import hashlib
import importlib.metadata
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
PILOTS = {
    '0067': {'W-32.dat': '6280681657b00ec06f6273b795702e41521df6a61cb11cfabd137a0961c61fa4'},
    '0009': {'xlo_test.npy': '20976f49a033f39601aadc382bee81c262bbb9843f81491ab19189a126b06f88',
             'ylo_test1.npy': 'ac0ff06053773fadcd087b6bd3d176ff31ced41f3bcadf5a0552207a5c06105f'},
}
DATASET_REVISION = '58d2fe48b90bde4ba05678881e68681302af959f'


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def run_pilot(source, work, receipt_path, repetitions=3, claim_id="0067"):
    from harbor.models.task.config import TaskConfig
    from harbor_master.tasks.adapter import check, digests
    from harbor_master.tasks.model import digest_dir
    if repetitions < 1:
        raise ValueError('repetitions must be positive')
    if receipt_path.exists():
        raise ValueError('receipt must be new: preserve historical receipts')
    if work.exists():
        raise ValueError('work directory must be new: preserve historical receipts')
    source = source.resolve()
    claim_name = f'AUTOMAT-{claim_id}'
    task_name = claim_name.lower()
    inputs = source / 'claims' / claim_name / 'agent_view/assets/input_data'
    for name, expected in PILOTS[claim_id].items():
        if sha(inputs / name) != expected:
            raise ValueError(f'Input {name} does not match the pinned source hash')
    paper_info = None
    if claim_id == '0009':
        paper = source / 'claims' / claim_name / 'agent_view/paper/2410.14614v2.pdf'
        expected_pdf = '324a7d835f78ebb066ae5a8fad55966e8769797d9a8f147651d9a02432c2a4b7'
        if sha(paper) != expected_pdf:
            raise ValueError('Source paper does not match the verified arXiv v2 PDF')
        paper_info = {'arxiv': '2410.14614v2', 'sha256': expected_pdf}
    # Run checks on an isolated source view containing only this authorized claim.
    work.mkdir(parents=True)
    provenance = work / 'provenance'
    provenance.mkdir()
    shutil.copy2(Path(__file__), provenance / 'automat_pilot.py')
    adapter_snapshot = provenance / 'adapter'
    shutil.copytree(ROOT / 'adapters/automat', adapter_snapshot, ignore=shutil.ignore_patterns('__pycache__', '*.pyc'))
    commands = []
    def command(argv):
        commands.append([str(v) for v in argv])
        return subprocess.run(argv, check=True, capture_output=True, text=True)
    command(['docker', 'info', '--format', '{{.ServerVersion}}'])
    isolated = work / 'source'
    claim = isolated / 'claims' / claim_name
    shutil.copytree(source / 'claims' / claim_name, claim)
    overlay = isolated / 'harbor-overrides' / claim_name
    original = provenance / 'overlay'
    shutil.copytree(ROOT / f'adapters/automat-{claim_id}-verifier', original, ignore=shutil.ignore_patterns('__pycache__', '*.pyc'))
    overlay.mkdir(parents=True)
    for name in ('task.toml', 'instruction.md', 'environment', 'solution', 'tests'):
        src = original / name
        if src.is_dir():
            shutil.copytree(src, overlay / name, ignore=shutil.ignore_patterns('__pycache__', '*.pyc'))
        else:
            shutil.copy2(src, overlay / name)
    (overlay / 'tests/reference').mkdir(parents=True)
    for name in PILOTS[claim_id]:
        shutil.copy2(inputs / name, overlay / 'tests/reference' / name)
    problems, notes, tasks = check(adapter_snapshot, isolated, work / 'adapter-check', expected=1, sandbox=True)
    if problems:
        raise RuntimeError(f'Adapter sandbox check failed: {problems}')
    task = tasks / task_name
    TaskConfig.model_validate_toml((task / 'task.toml').read_text())
    rows = []
    for agent, number in [('oracle', i+1) for i in range(repetitions)] + [('nop', 1)]:
        name = f'{task_name}-{agent}-{number}'
        argv = [sys.executable, '-m', 'harbor.cli.main', 'run', '--path', str(task), '--agent', agent,
                '--jobs-dir', str(work / 'jobs'), '--job-name', name, '--n-concurrent', '1', '--quiet',
                '--artifact', '/app/output']
        # Use the installed console script: module entrypoints vary across Harbor versions.
        argv[:3] = [str(Path(sys.executable).parent / 'harbor')]
        start = time.monotonic()
        try:
            output = command(argv)
        except subprocess.CalledProcessError as exc:
            (work / f'{name}.log').write_text((exc.stdout or '') + (exc.stderr or ''))
            raise
        (work / f'{name}.log').write_text(output.stdout + output.stderr)
        job = work / 'jobs' / name
        result = json.loads((job / 'result.json').read_text())
        trials = sorted(p for p in job.iterdir() if p.is_dir() and (p / 'result.json').is_file())
        if len(trials) != 1:
            raise RuntimeError('Expected exactly one trial result')
        trial = json.loads((trials[0] / 'result.json').read_text())
        rewards = trial.get('verifier_result', {}).get('rewards', {})
        reward = rewards.get('reward')
        expected = 1.0 if agent == 'oracle' else 0.0
        if result['stats']['n_errored_trials'] != 0 or trial.get('exception_info') or reward != expected:
            raise RuntimeError(f'{name}: unexpected reward/error: {reward}, {trial.get("exception_info")}')
        verify_file = trials[0] / 'verifier/verification.json'
        diagnostic = json.loads(verify_file.read_text())
        if diagnostic.get('curation_eligible') is not False:
            raise RuntimeError('Diagnostic must never be marked curation eligible')
        if agent == 'oracle' and diagnostic.get('scientific_claim_verdict') != ('uncalibrated' if claim_id == '0067' else 'numerical_criterion_met'):
            raise RuntimeError('Diagnostic must not assert scientific reproduction')
        rows.append({'name': name, 'agent': agent, 'reward': reward, 'exception': None,
                     'wall_seconds': round(time.monotonic()-start, 3), 'verification': diagnostic,
                     'job_result_sha256': sha(job / 'result.json'),
                     'trial_result_sha256': sha(trials[0] / 'result.json'),
                     'artifacts_digest': digest_dir(trials[0] / 'artifacts'),
                     'verification_sha256': sha(verify_file)})
    receipt = {'schema_version': 1, 'scope': f'{claim_id}_' + ('evidence_consistency_diagnostic' if claim_id == '0067' else 'released_equation_numerical_reproduction'),
               'curation_eligible': False, 'scientific_claim_verdict': 'uncalibrated' if claim_id == '0067' else 'numerical_criterion_met',
               'dataset_revision': DATASET_REVISION, 'input_sha256': PILOTS[claim_id],
               'revision_scope': 'declared upstream revision; pinned per-file bytes checked, not a full snapshot attestation',
               'source_commit': command(['git', '-C', str(ROOT), 'rev-parse', 'HEAD']).stdout.strip(),
               'git_status_at_receipt': command(['git', '-C', str(ROOT), 'status', '--porcelain']).stdout.splitlines(),
               'pilot_script_sha256': sha(provenance / 'automat_pilot.py'),
               'adapter_digest': digest_dir(adapter_snapshot),
               'overlay_digest': digest_dir(original), 'generated_task_digests': digests(tasks),
               'harbor_version': importlib.metadata.version('harbor'),
               'python_version': sys.version, 'docker_host': os.environ.get('DOCKER_HOST'),
               'adapter_sandbox': True, 'deterministic_generation': True, 'schema_valid': True,
               'paper': paper_info, 'adapter_notes': notes, 'trials': rows, 'commands': commands,
               'private_raw_root': str(work.resolve()),
               'limitations': (['No scientific tolerance calibrated'] if claim_id == '0067' else ['Reported-precision criterion added; no full methodological judgement']) + ['No LLM judge parity',
                               'No autonomous model trial', 'No fresh MD simulation',
                               'Diagnostic does not prove submitted code produced the evidence']}
    receipt_path.parent.mkdir(parents=True, exist_ok=True)
    receipt_path.write_text(json.dumps(receipt, indent=2, sort_keys=True) + '\n')
    return receipt


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source-dir', type=Path, required=True)
    parser.add_argument('--work-dir', type=Path, required=True)
    parser.add_argument('--receipt', type=Path, required=True)
    parser.add_argument('--oracle-repetitions', type=int, default=3)
    parser.add_argument('--claim-id', choices=sorted(PILOTS), default='0067')
    args = parser.parse_args()
    result = run_pilot(args.source_dir, args.work_dir, args.receipt, args.oracle_repetitions, args.claim_id)
    print(json.dumps({'trials': len(result['trials']), 'receipt': str(args.receipt), 'curation_eligible': False}))


if __name__ == '__main__':
    main()
