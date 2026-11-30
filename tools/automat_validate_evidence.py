"""Validate compact pilot receipts and, optionally, their private raw evidence."""
import argparse
import csv
import hashlib
import json
from pathlib import Path


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def require(condition, message):
    if not condition:
        raise ValueError(message)


def validate(evidence, raw=False):
    from harbor_master.tasks.model import digest_dir
    checks = []
    for number in ('0009', '0067'):
        report = json.loads((evidence / f'pilot-{number}-receipt.json').read_text())
        require(report['curation_eligible'] is False, 'Evidence integrity check failed (check 22)')
        require(all(report[k] is True for k in ('adapter_sandbox', 'deterministic_generation', 'schema_valid')), 'Evidence integrity check failed (check 23)')
        trials = report['trials']
        require([t['agent'] for t in trials] == ['oracle', 'oracle', 'oracle', 'nop'], 'Evidence integrity check failed (check 25)')
        require([t['reward'] for t in trials] == [1.0, 1.0, 1.0, 0.0], 'Evidence integrity check failed (check 26)')
        require(all(t['exception'] is None for t in trials), 'Evidence integrity check failed (check 27)')
        if raw:
            root = Path(report['private_raw_root'])
            require(sha(root / 'provenance/automat_pilot.py') == report['pilot_script_sha256'], 'Evidence integrity check failed (check 30)')
            require(digest_dir(root / 'provenance/adapter') == report['adapter_digest'], 'Evidence integrity check failed (check 31)')
            require(digest_dir(root / 'provenance/overlay') == report['overlay_digest'], 'Evidence integrity check failed (check 32)')
            for name, expected in report['generated_task_digests'].items():
                require(digest_dir(root / 'adapter-check/tasks' / name) == expected, 'Evidence integrity check failed (check 34)')
            for trial in trials:
                job = root / 'jobs' / trial['name']
                require(sha(job / 'result.json') == trial['job_result_sha256'], 'Evidence integrity check failed (check 37)')
                results = list(job.glob('*/result.json'))
                require(len(results) == 1, 'Evidence integrity check failed (check 39)')
                require(sha(results[0]) == trial['trial_result_sha256'], 'Evidence integrity check failed (check 40)')
                require(sha(results[0].parent / 'verifier/verification.json') == trial['verification_sha256'], 'Evidence integrity check failed (check 41)')
                require(digest_dir(results[0].parent / 'artifacts') == trial['artifacts_digest'], 'Evidence integrity check failed (check 42)')
        checks.append({'check': f'{number}_pilot_receipt' + ('_and_raw_hashes' if raw else ''), 'passed': True})
    original = json.loads((evidence / 'original-reference-parity.json').read_text())
    require(len(original['trials']) == 3, 'Evidence integrity check failed (check 45)')
    require(all(t['all_predictions_equal'] and t['prediction_count'] == 34458 for t in original['trials']), 'Evidence integrity check failed (check 46)')
    require(all(abs(t['class1_f1'] - 0.7167854828256643) < 1e-15 for t in original['trials']), 'Evidence integrity check failed (check 47)')
    require(original['original_judge_parity'] == 'unmeasured', 'Evidence integrity check failed (check 48)')
    checks.append({'check': 'original_numerical_reference_parity_only', 'passed': True})
    roster = json.loads((evidence / 'source-roster.json').read_text())
    require(roster['with_provenance'] == 74 and roster['claim_folders'] == 82, 'Evidence integrity check failed (check 51)')
    checks.append({'check': 'source_denominator_74_complete_not_82_folders', 'passed': True})
    agent_path = evidence / 'agent-result-receipt.json'
    if agent_path.exists():
        agent = json.loads(agent_path.read_text())
        require(agent['reward'] == 1.0 and agent['exception'] is None, 'Agent trial must pass without exception')
        require(agent['curation_eligible'] is False, 'One agent pass cannot establish curation eligibility')
        require(sha(evidence / 'agent-pilot-contract.json') == agent['contract_sha256'], 'Agent contract changed')
        require(sha(evidence / 'agent-launch-receipt.json') == agent['launch_receipt_sha256'], 'Launch receipt changed')
        for name, digest in agent['artifact_sha256'].items():
            public_copy = evidence / 'agent-0009' / Path(name).name
            if public_copy.is_file():
                require(sha(public_copy) == digest, 'Published agent artifact changed')
        replay = json.loads((evidence / 'agent-code-replay-receipt.json').read_text())
        require(all(replay['byte_identical_outputs'].values()), 'Submitted executable replay differs')
        if raw:
            root = Path(agent['private_raw_root'])
            require(sha(root / 'result.json') == agent['job_result_sha256'], 'Agent job changed')
            results = list(root.glob('*/result.json'))
            require(len(results) == 1 and sha(results[0]) == agent['trial_result_sha256'], 'Agent trial changed')
            trial = results[0].parent
            for name, digest in agent['artifact_sha256'].items():
                require(sha(trial / 'artifacts' / name) == digest, 'Agent artifact changed')
            for name, digest in agent['trace_sha256'].items():
                require(sha(trial / name) == digest, 'Agent trace changed')
            require(sha(Path(replay['private_raw_root']) / 'analysis.py') == replay['analysis_sha256'], 'Replay source changed')
        checks.append({'check': 'single_agent_trial_and_submitted_executable_replay', 'passed': True})
    return checks


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--evidence-dir', type=Path, default=Path('docs/automat/evidence'))
    p.add_argument('--require-private-raw', action='store_true')
    p.add_argument('--output', type=Path)
    p.add_argument('--summary-csv', type=Path)
    a = p.parse_args()
    result = {'schema_version': 1, 'checks': validate(a.evidence_dir, a.require_private_raw),
              'scope': 'receipt and artifact integrity; not scientific acceptance or human sign-off'}
    if a.output:
        a.output.parent.mkdir(parents=True, exist_ok=True)
        a.output.write_text(json.dumps(result, sort_keys=True, indent=2)+'\n')
    if a.summary_csv:
        rows = []
        for number in ('0009', '0067'):
            report = json.loads((a.evidence_dir / f'pilot-{number}-receipt.json').read_text())
            for trial in report['trials']:
                rows.append({'claim_id': f'AUTOMAT-{number}', 'agent': trial['agent'],
                             'run': trial['name'], 'reward': trial['reward'], 'exception': trial['exception'],
                             'wall_seconds': trial['wall_seconds'],
                             'scientific_verdict': trial['verification'].get('scientific_claim_verdict', 'no_submission'),
                             'curation_eligible': False})
        a.summary_csv.parent.mkdir(parents=True, exist_ok=True)
        with a.summary_csv.open('w', newline='') as stream:
            writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator="\n")
            writer.writeheader()
            writer.writerows(rows)
    print(json.dumps(result))


if __name__ == '__main__':
    main()
