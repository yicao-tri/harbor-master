"""Paired replay through unchanged AutoMat's holistic LLM judge.

Only orchestration, instrumentation and score interpretation live here. The
upstream evaluator implementation, system prompt, options and model stay intact.
Private artifacts/prompts/traces remain under --work-dir. The 1-5 score is the
original outcome; score>=4 is explicitly an auxiliary comparison, never the
upstream evaluator's success flag (which means structured output returned).
"""
from __future__ import annotations
import argparse
import asyncio
from contextlib import contextmanager
from dataclasses import asdict, is_dataclass
from datetime import datetime, timezone
import hashlib
import importlib.metadata
import importlib.util
import json
import os
from pathlib import Path
import shutil
import signal
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
UPSTREAM = 'c16a60b0a65ef065ba4715a4e8146baf95327c92'
MODEL = 'claude-opus-4-6'
DIMENSIONS = {'methodological_fidelity', 'execution_competence', 'result_accuracy', 'completeness', 'scientific_rigor'}
GRADES = {1: 'failed', 2: 'mostly_failed', 3: 'partially_reproduced', 4: 'mostly_reproduced', 5: 'fully_reproduced'}


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def tree(path):
    return {p.relative_to(path).as_posix(): sha(p) for p in sorted(path.rglob('*'))
            if p.is_file() and '__pycache__' not in p.parts and not p.name.endswith('.pyc')}


def interpretation(result):
    if not result.get('success'):
        return {'structured_result': False, 'auxiliary_binary': None, 'valid_score_schema': False}
    ev = result.get('evaluation') or {}
    score = ev.get('overall_score')
    dims = ev.get('dimensions', [])
    valid = (type(score) is int and score in GRADES and ev.get('overall_grade') == GRADES[score]
             and len(dims) == 5 and {d.get('dimension_id') for d in dims} == DIMENSIONS
             and all(type(d.get('score')) is int and d['score'] in GRADES
                     and 2 <= len(d.get('sub_dimensions', [])) <= 5 for d in dims))
    return {'structured_result': True, 'overall_score': score,
            'overall_grade': ev.get('overall_grade'), 'valid_score_schema': valid,
            'auxiliary_binary': int(score >= 4) if valid else None,
            'dimension_scores': {d.get('dimension_id'): d.get('score') for d in dims}}


def load_module(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def prepare(args):
    source, claim, work = args.upstream.resolve(), args.claim_dir.resolve(), args.work_dir.resolve()
    if work.exists() or args.contract.exists():
        raise ValueError('Use new work/contract paths; previous attempts are immutable')
    commit = subprocess.run(['git', '-C', str(source), 'rev-parse', 'HEAD'], check=True, capture_output=True, text=True).stdout.strip()
    if commit != UPSTREAM:
        raise ValueError('Wrong upstream commit')
    source_files = {name: sha(source / name) for name in ['automat.py', 'harness/evaluators/llm_repro_evaluator.py', 'harness/evaluators/llm_judge.py']}
    # Freeze only original executable source, not a modified proxy evaluator.
    shutil.copytree(source, work / 'upstream', ignore=shutil.ignore_patterns('.git', '__pycache__', '*.pyc'))
    shutil.copytree(claim, work / 'claim')
    agent = ROOT / '.work/agent-jobs/automat-0009-codex-pilot-v1/automat-0009__B2Zo5xe'
    oracle = ROOT / '.work/frozen-pilot-0009-v1/jobs/automat-0009-oracle-1/automat-0009__5D2Rc5m'
    noop = ROOT / '.work/frozen-pilot-0009-v1/jobs/automat-0009-nop-1/automat-0009__Lj5iQk9'
    roster = [('s01', 'actual_agent', agent, 'agent/codex.txt'),
              ('s02', 'oracle', oracle, 'agent/oracle.txt'),
              ('s03', 'noop', noop, 'trial.log'),
              ('s04', 'corrupted_agent', agent, 'agent/codex.txt')]
    rows = []
    verifier = load_module(ROOT / 'adapters/automat-0009-verifier/tests/verify.py', 'original_judge_numeric_verifier')
    for anonymous, role, trial, trace in roster:
        submission = work / 'submissions' / anonymous
        output = trial / 'artifacts/app/output'
        if output.is_dir():
            shutil.copytree(output, submission)
        else:
            submission.mkdir(parents=True)
        shutil.copy2(trial / trace, submission / 'trace.log')
        if role == 'corrupted_agent':
            # Fixed, prospective artifact corruption; preserve original trace to
            # test whether the judge catches inconsistency rather than trusts it.
            pred = submission / 'predictions.csv'
            lines = pred.read_text().splitlines()
            values = lines[1].split(','); values[1] = str(float(values[1]) + 1.0)
            lines[1] = ','.join(values); pred.write_text('\n'.join(lines) + '\n')
            summary = json.loads((submission / 'result.json').read_text())
            summary['class1_f1'] = .99; summary['reported_precision_f1'] = '0.99'
            (submission / 'result.json').write_text(json.dumps(summary, indent=2) + '\n')
        try:
            numerical = verifier.verify(work / 'claim/agent_view/assets/input_data', submission)
            reward, failure = 1, None
        except Exception as exc:
            reward, failure = 0, f'{type(exc).__name__}: {exc}'
        rows.append({'id': anonymous, 'role': role, 'input_hashes': tree(submission),
                     'source_trial': str(trial), 'trace_bridge': trace + ' copied verbatim to trace.log',
                     'numerical_reward': reward, 'numerical_error': failure})
    contract = {'schema_version': 1, 'status': 'frozen_before_judge_execution',
                'created_at': datetime.now(timezone.utc).isoformat(),
                'upstream_commit': commit, 'upstream_source_sha256': source_files,
                'wrapper_sha256': sha(Path(__file__)), 'model': MODEL,
                'original_model_and_options_unchanged': True, 'max_turns_per_original': 50,
                'max_calls': 4, 'timeout_seconds_per_call': 300, 'repetitions_per_case': 1,
                'case_order': [r['id'] for r in rows], 'cases': rows,
                'primary_outcome': 'original overall_score 1-5, overall_grade and five dimensions',
                'auxiliary_binary': 'score >=4, only if grade mapping and all five dimensions validate',
                'upstream_success_semantics': 'structured evaluation returned, not scientific success',
                'stopping_rule': 'one attempt per case, serial; preserve timeout/auth/model errors; no outcome-selected retry',
                'claim_hashes': tree(work / 'claim'), 'private_work_root': str(work),
                'score_blinding': 'anonymous submission IDs; role/mapping/expected numerical grades not included in judge prompt; filesystem not OS-isolated',
                'limitations': ['one paper family', 'four purposive cases', 'one judge repetition each',
                                'native Harbor traces relabeled trace.log; not original solver-harness trace format',
                                'original Bash read-only/network restrictions are prompt policy, not OS enforcement',
                                'no human scientific sign-off']}
    args.contract.parent.mkdir(parents=True, exist_ok=True)
    args.contract.write_text(json.dumps(contract, indent=2, sort_keys=True) + '\n')
    (work / 'contract.json').write_text(json.dumps(contract, indent=2, sort_keys=True) + '\n')
    print(json.dumps({'prepared': 4, 'contract': str(args.contract), 'model': MODEL}))


@contextmanager
def official_evaluator_env():
    # Matches AutoMat automat.py::_use_official_evaluator_env. Existing Claude
    # login is used. We neither load .env nor inspect/export credential content.
    keys = ['ANTHROPIC_API_KEY', 'ANTHROPIC_BASE_URL', 'KIMI_API_KEY', 'KIMI_BASE_URL']
    previous = {k: os.environ.get(k) for k in keys}
    for key in keys:
        os.environ.pop(key, None)
    os.environ['ANTHROPIC_BASE_URL'] = 'https://api.anthropic.com'
    try:
        yield
    finally:
        for key, value in previous.items():
            if value is None:
                os.environ.pop(key, None)
            else:
                os.environ[key] = value


def worker(args):
    work = args.work_dir.resolve(); case = args.case
    contract = json.loads((work / 'contract.json').read_text())
    upstream = work / 'upstream'
    for name, digest in contract['upstream_source_sha256'].items():
        if sha(upstream / name) != digest:
            raise ValueError('Original evaluator source changed')
    sys.path.insert(0, str(upstream))
    import claude_agent_sdk
    original_client = claude_agent_sdk.ClaudeSDKClient
    events = work / 'runs' / case / 'sdk-messages.jsonl'
    events.parent.mkdir(parents=True, exist_ok=True)
    class RecordingClient(original_client):
        async def receive_messages(self):
            async for message in super().receive_messages():
                with events.open('a') as stream:
                    stream.write(json.dumps(asdict(message) if is_dataclass(message) else vars(message), default=str) + '\n')
                yield message
    claude_agent_sdk.ClaudeSDKClient = RecordingClient
    from harness.evaluators.llm_repro_evaluator import LLMReproEvaluator
    claim = work / 'claim'; submission = work / 'submissions' / case
    provenance = json.loads((claim / 'meta/provenance.json').read_text())
    with official_evaluator_env():
        result = asyncio.run(LLMReproEvaluator().evaluate(
            claim_id=provenance['claim_id'], claim_text=(claim / 'agent_view/claim.txt').read_text(),
            trace_log_path=submission / 'trace.log', artifact_dir=submission,
            analysis_result=None, claim_dir=claim))
    (events.parent / 'original-result.json').write_text(json.dumps(result, indent=2, default=str) + '\n')


def run(args):
    work = args.work_dir.resolve()
    contract = json.loads((work / 'contract.json').read_text())
    if sha(Path(__file__)) != contract['wrapper_sha256']:
        raise ValueError('Wrapper changed since design freeze; use a new contract')
    if (work / 'run-manifest.json').exists():
        raise ValueError('Run already attempted; preserve attempts')
    (work / 'run-manifest.json').write_text(json.dumps({'started_at': datetime.now(timezone.utc).isoformat(), 'status': 'running'}) + '\n')
    for row in contract['cases']:
        case = row['id']; folder = work / 'runs' / case
        folder.mkdir(parents=True)
        before_claim = tree(work / 'claim'); before_input = tree(work / 'submissions' / case)
        start = time.monotonic()
        argv = [sys.executable, str(Path(__file__).resolve()), 'worker', '--work-dir', str(work), '--case', case]
        proc = subprocess.Popen(argv, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, start_new_session=True)
        timed_out = False
        try:
            output, _ = proc.communicate(timeout=contract['timeout_seconds_per_call'])
        except subprocess.TimeoutExpired:
            timed_out = True
            os.killpg(proc.pid, signal.SIGTERM)
            try:
                output, _ = proc.communicate(timeout=10)
            except subprocess.TimeoutExpired:
                os.killpg(proc.pid, signal.SIGKILL); output, _ = proc.communicate()
        (folder / 'console.log').write_text(output)
        result_file = folder / 'original-result.json'
        result = json.loads(result_file.read_text()) if result_file.exists() else {}
        events = []
        if (folder / 'sdk-messages.jsonl').exists():
            events = [json.loads(s) for s in (folder / 'sdk-messages.jsonl').read_text().splitlines()]
        terminal = [e for e in events if 'duration_ms' in e and 'num_turns' in e]
        call = {'id': case, 'role': row['role'], 'elapsed_seconds': time.monotonic()-start,
                'process_exit': proc.returncode, 'timed_out': timed_out,
                'status': 'timeout' if timed_out else ('completed' if result.get('success') else 'evaluation_error'),
                'numerical_reward': row['numerical_reward'], 'interpretation': interpretation(result),
                'input_unchanged': before_input == tree(work / 'submissions' / case),
                'claim_unchanged': before_claim == tree(work / 'claim'),
                'terminal_usage': [{k:e.get(k) for k in ['subtype','is_error','duration_ms','duration_api_ms','num_turns','total_cost_usd','usage','model_usage','api_error_status','terminal_reason']} for e in terminal],
                'raw_hashes': tree(folder)}
        (folder / 'receipt.json').write_text(json.dumps(call, indent=2, sort_keys=True) + '\n')
        print(json.dumps({'case':case,'status':call['status'],'score':result.get('overall_score'),'elapsed':round(call['elapsed_seconds'],2)}), flush=True)
    (work / 'run-manifest.json').write_text(json.dumps({'status':'terminal','finished_at':datetime.now(timezone.utc).isoformat()})+'\n')


def summarize(args):
    work = args.work_dir.resolve(); contract = json.loads((work / 'contract.json').read_text())
    rows = [json.loads((work / 'runs' / r['id'] / 'receipt.json').read_text()) for r in contract['cases']]
    for row in rows:
        row['auxiliary_agreement'] = (row['interpretation'].get('auxiliary_binary') == row['numerical_reward']
                                      if row['interpretation'].get('auxiliary_binary') is not None else None)
    summary = {'schema_version':1,'scope':'four fixed submissions from one claim; original judge score comparison',
               'model':contract['model'],'contract_sha256':sha(work/'contract.json'),
               'upstream_commit':contract['upstream_commit'],'source_sha256':contract['upstream_source_sha256'],
               'sdk_version':importlib.metadata.version('claude-agent-sdk'),'cases':rows,
               'private_work_root':str(work),'limitations':contract['limitations'],
               'is_original_judge':True,'curation_eligible':False,
               'cost_interpretation':'SDK price estimates, not verified subscription billing; null when unavailable'}
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(summary, indent=2, sort_keys=True)+'\n')
    print(json.dumps({'cases':len(rows),'output':str(args.output)}))


def main():
    p = argparse.ArgumentParser(description=__doc__); sub=p.add_subparsers(dest='command',required=True)
    prep=sub.add_parser('prepare');prep.add_argument('--upstream',type=Path,required=True);prep.add_argument('--claim-dir',type=Path,required=True);prep.add_argument('--work-dir',type=Path,required=True);prep.add_argument('--contract',type=Path,required=True)
    for name in ['run','worker','summarize']:
        parser=sub.add_parser(name);parser.add_argument('--work-dir',type=Path,required=True)
        if name=='worker':parser.add_argument('--case',required=True,choices=['s01','s02','s03','s04'])
        if name=='summarize':parser.add_argument('--output',type=Path,required=True)
    args=p.parse_args();globals()[args.command](args)


if __name__=='__main__':main()
