"""Small fail-closed tests; no remote I/O, scientific compute or source mutation."""
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

spec = importlib.util.spec_from_file_location('independent_audit', Path(__file__).with_name('checkpoint-report-audit.py'))
audit = importlib.util.module_from_spec(spec)
spec.loader.exec_module(audit)


class AuditTests(unittest.TestCase):
    def test_unsafe_manifest_path(self):
        for name in ('../escape', '/absolute'):
            with self.assertRaisesRegex(ValueError, 'Unsafe'):
                audit.safe_path(Path('/source'), name)

    def test_requires_slurm_before_io(self):
        with patch.dict(os.environ, {}, clear=True), self.assertRaisesRegex(ValueError, 'Slurm'):
            audit.audit({})

    def fixture(self, root, failure=False):
        driver = root / 'code/automat_phase3_longrun.py'
        driver.parent.mkdir()
        driver.write_text('frozen-driver')
        source = {'driver_sha256': audit.digest(driver)}
        (root / 'contract.json').write_text(json.dumps(source))
        sha = audit.digest(root / 'contract.json')
        launch = {'contract_sha256': sha, 'source_job_id': '1', 'terminal_job_id': '2', 'remote_root': str(root)}
        state = {'contract_sha256': sha, 'driver_sha256': source['driver_sha256'], 'slurm_job_id': '1', 'state': 'source_execution_error'}
        if failure:
            state['contract_sha256'] = 'old-contract'
        final = {'contract_sha256': sha, 'driver_sha256': source['driver_sha256'], 'training_state': state, 'state': 'source_execution_error'}
        for name, value in [('source-submission.json', launch), ('training-state.json', state), ('final-receipt.json', final)]:
            (root / name).write_text(json.dumps(value))
        (root / 'terminal-accounting.txt').write_text('retained accounting')
        followup = {'source_job_id': '1', 'followup_job_id': '2', 'final_receipt_sha256': audit.digest(root / 'final-receipt.json'), 'accounting_sha256': audit.digest(root / 'terminal-accounting.txt')}
        (root / 'terminal-followup-receipt.json').write_text(json.dumps(followup))
        return {'source_root': str(root), 'source_job_id': '1', 'terminal_job_id': '2', 'source_contract_sha256': sha,
                'submission_record_path': str(root / 'source-submission.json'), 'submission_record_sha256': audit.digest(root / 'source-submission.json')}

    @patch.dict(os.environ, {'SLURM_JOB_ID': '3'})
    def test_live_scheduler_rejected_before_bulk(self):
        with patch.object(audit.subprocess, 'run', return_value=subprocess.CompletedProcess([], 0, '1|RUNNING|\n2|PENDING|\n', '')):
            with self.assertRaisesRegex(ValueError, 'not terminal'):
                audit.audit({'source_root': '/not/read', 'source_job_id': '1', 'terminal_job_id': '2'})

    @patch.dict(os.environ, {'SLURM_JOB_ID': '3'})
    def test_negative_terminal_not_promoted(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            contract = self.fixture(root)
            before = {p: p.read_bytes() for p in root.rglob('*') if p.is_file()}
            with patch.object(audit.subprocess, 'run', return_value=subprocess.CompletedProcess([], 0, '1|OUT_OF_MEMORY|\n2|COMPLETED|\n', '')):
                result = audit.audit(contract)
            self.assertEqual(result['state'], 'unavailable')
            self.assertFalse(result['checkpoint_recovery_verified'])
            self.assertEqual(before, {p: p.read_bytes() for p in root.rglob('*') if p.is_file()})

    @patch.dict(os.environ, {'SLURM_JOB_ID': '3'})
    def test_stale_training_contract_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            contract = self.fixture(Path(directory), failure=True)
            with patch.object(audit.subprocess, 'run', return_value=subprocess.CompletedProcess([], 0, '1|FAILED|\n2|COMPLETED|\n', '')):
                with self.assertRaisesRegex(ValueError, 'training contract'):
                    audit.audit(contract)

    @patch.dict(os.environ, {'SLURM_JOB_ID': '3'})
    def test_actual_submission_copy_bound_without_source_launch_receipt(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            contract = self.fixture(root)
            self.assertFalse((root / 'launch-receipt.json').exists())
            with patch.object(audit.subprocess, 'run', return_value=subprocess.CompletedProcess([], 0, '1|FAILED|\n2|COMPLETED|\n', '')):
                result = audit.audit(contract)
                self.assertEqual(result['state'], 'unavailable')
                (root / 'source-submission.json').write_text('{}')
                with self.assertRaisesRegex(ValueError, 'submission record changed'):
                    audit.audit(contract)


if __name__ == '__main__':
    unittest.main()
