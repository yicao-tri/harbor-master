"""Targeted admission/integrity tests, with no checkpoint deserialization."""
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import Mock, patch

spec = importlib.util.spec_from_file_location('partial_audit', Path(__file__).with_name('checkpoint-partial-audit.py'))
audit = importlib.util.module_from_spec(spec)
spec.loader.exec_module(audit)


class PartialTests(unittest.TestCase):
    def fixture(self, root):
        (root / 'outputs/checkpoint').mkdir(parents=True)
        (root / 'contract.json').write_text('{}')
        manifest = {}
        for epoch in (0, 1499):
            name = 'checkpoint/model-' + str(epoch) + '.pt'
            p = root / 'outputs' / name
            p.write_bytes(b'not deserialized in tests')
            manifest[name] = {'bytes': p.stat().st_size, 'sha256': audit.sha(p)}
        final = {'contract_sha256': audit.sha(root / 'contract.json'), 'state': 'scheduler_terminal_without_source_state',
                 'author_numpy_parity_verified': False, 'original_rmse_claim_status': 'HOLD', 'formal_curation_eligible': False, 'outputs': manifest}
        (root / 'final-receipt.json').write_text(json.dumps(final))
        return {'source_root': str(root), 'source_job_id': '1', 'source_contract_sha256': audit.sha(root / 'contract.json'),
                'source_final_receipt_sha256': audit.sha(root / 'final-receipt.json'), 'checkpoint_manifest': manifest}

    def test_no_slurm_no_io(self):
        with patch.dict(os.environ, {}, clear=True), self.assertRaisesRegex(ValueError, 'Slurm'):
            audit.run({})

    @patch.dict(os.environ, {'SLURM_JOB_ID': '3'})
    def test_second_checkpoint_tamper_prevents_all_torch_loads(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            c = self.fixture(root)
            (root / 'outputs/checkpoint/model-1499.pt').write_bytes(b'x' * len(b'not deserialized in tests'))
            torch = Mock()
            with patch.object(audit.subprocess, 'run', return_value=subprocess.CompletedProcess([], 0, '1|TIMEOUT|\n', '')), patch.dict('sys.modules', {'torch': torch}):
                with self.assertRaisesRegex(ValueError, 'digest differs'):
                    audit.run(c)
            torch.load.assert_not_called()

    @patch.dict(os.environ, {'SLURM_JOB_ID': '3'})
    def test_running_source_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            c = self.fixture(Path(directory))
            with patch.object(audit.subprocess, 'run', return_value=subprocess.CompletedProcess([], 0, '1|RUNNING|\n', '')):
                with self.assertRaisesRegex(ValueError, 'TIMEOUT'):
                    audit.run(c)

    def test_symlink_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / 'data').write_bytes(b'a')
            (root / 'link').symlink_to('data')
            with self.assertRaisesRegex(ValueError, 'regular'):
                audit.verify_file(root / 'link', {'bytes': 1, 'sha256': audit.sha(root / 'data')})


if __name__ == '__main__':
    unittest.main()
