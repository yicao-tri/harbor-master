"""Provisioning failures must remain distinct from scientific outcomes."""
import importlib.util
from pathlib import Path

spec = importlib.util.spec_from_file_location('automat_audit', Path(__file__).parents[1] / 'tools/automat_audit.py')
audit = importlib.util.module_from_spec(spec)
spec.loader.exec_module(audit)


def test_inventory_is_deterministic_and_does_not_expose_content(tmp_path):
    claim = tmp_path / 'claims/AUTOMAT-0067'
    (claim / 'agent_view').mkdir(parents=True)
    (claim / 'agent_view/claim.txt').write_text('private scientific statement')
    report = audit.inventory(tmp_path)
    assert report == audit.inventory(tmp_path)
    row = report['claims'][0]
    assert row['scientific_acceptance'] == 'not_evaluated'
    assert row['pdf_identity'] == 'absent'
    assert 'paper_not_provisioned' in row['provisioning_issues']
    assert 'private scientific statement' not in str(report)
    assert row['files'][0]['sha256'] == audit.file_hash(claim / 'agent_view/claim.txt')


def test_symlinks_are_not_hashed_or_followed(tmp_path):
    claim = tmp_path / 'claims/AUTOMAT-0067'
    claim.mkdir(parents=True)
    (claim / 'external').symlink_to('/etc/hosts')
    report = audit.inventory(tmp_path)
    assert report['claims'][0]['files'] == []
    assert 'symlink_requires_review:external' in report['claims'][0]['provisioning_issues']
