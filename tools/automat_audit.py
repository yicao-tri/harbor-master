"""Inventory a locally authorized AutoMat snapshot without copying its contents.

This checks provisioning, never scientific correctness. Source snapshots may be
partial: absent assets are unknown, not evidence that the original has none.
"""
from __future__ import annotations
import argparse
import hashlib
import json
from pathlib import Path


def file_hash(path: Path) -> str:
    h = hashlib.sha256()
    with path.open('rb') as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b''):
            h.update(block)
    return h.hexdigest()


def inventory(root: Path) -> dict:
    claims = []
    for claim in sorted((root / 'claims').glob('AUTOMAT-*')):
        if not claim.is_dir():
            continue
        errors = []
        provenance_path = claim / 'meta/provenance.json'
        try:
            provenance = json.loads(provenance_path.read_text())
        except (OSError, ValueError) as exc:
            provenance = {}
            errors.append(f'provenance_unreadable:{type(exc).__name__}')
        statement = claim / 'agent_view/claim.txt'
        if not statement.is_file() or not statement.read_text().strip():
            errors.append('claim_missing_or_empty')
        pdfs = sorted((claim / 'agent_view/paper').glob('*.pdf'))
        if not pdfs:
            errors.append('paper_not_provisioned')
        # Presence alone cannot validate paper identity or redistribution rights.
        files = []
        for path in sorted(claim.rglob('*')):
            if path.is_symlink():
                errors.append('symlink_requires_review:' + str(path.relative_to(claim)))
                continue
            if path.is_file():
                files.append({'path': path.relative_to(claim).as_posix(),
                              'bytes': path.stat().st_size, 'sha256': file_hash(path)})
        claims.append({'task_id': claim.name, 'original_claim_id': provenance.get('claim_id'),
                       'paper_identifier': provenance.get('identifier'),
                       'provisioning_issues': errors,
                       'pdf_identity': 'unverified' if pdfs else 'absent',
                       'files': files, 'scientific_acceptance': 'not_evaluated'})
    return {'schema_version': 1, 'scope': 'local_snapshot_only',
            'snapshot_may_be_partial': True,
            'claim_count': len(claims),
            'claims_with_provenance': sum(c['original_claim_id'] is not None for c in claims),
            'claims': claims,
            'interpretation': 'Provisioning inventory; not adapter parity, scientific success, or permission to redistribute.'}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source-dir', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    if not (args.source_dir / 'claims').is_dir():
        parser.error('--source-dir must contain claims/')
    report = inventory(args.source_dir)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2, sort_keys=True) + '\n')
    print(json.dumps({'claim_count': report['claim_count'], 'output': str(args.output)}))


if __name__ == '__main__':
    main()
