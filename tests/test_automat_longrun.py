"""Lifecycle tests use synthetic source code, never reported as benchmark science."""
import hashlib
import importlib.util
import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('automat_longrun', ROOT/'tools/automat_longrun.py')
longrun = importlib.util.module_from_spec(spec)
spec.loader.exec_module(longrun)


@pytest.fixture
def run(tmp_path):
    source = tmp_path/'source'
    notebook = source/'agent_view/assets/custom_code/MLP.ipynb'
    notebook.parent.mkdir(parents=True)
    notebook.write_text(json.dumps({'cells':[{'cell_type':'code','source':['print("synthetic test")\n']}]}))
    reference = source/'reference/impl/src/ref.py'
    reference.parent.mkdir(parents=True)
    reference.write_text('print("finished fixture")\n')
    for name in ['xlo','ylo','xlo_test','ylo_test']:
        path=source/f'agent_view/assets/input_data/{name}.npy'
        path.parent.mkdir(parents=True,exist_ok=True)
        path.write_bytes(b'synthetic lifecycle fixture, not loaded as numerical data')
    files=[p for p in source.rglob('*') if p.is_file()]
    (tmp_path/'contract.json').write_text(json.dumps({'input_sha256':{p.relative_to(source).as_posix():longrun.sha(p) for p in files}}))
    return tmp_path


def test_input_mutation_stops_before_execution(run):
    (run/'source/reference/impl/src/ref.py').write_text('altered')
    with pytest.raises(ValueError,match='Input changed'):
        longrun.worker(run,seconds=.1)
    assert not (run/'science.stdout').exists()


def test_real_process_completion_is_not_scientific_claim_acceptance(run):
    receipt=longrun.worker(run,seconds=5)
    assert receipt['state']=='source_compute_completed'
    assert receipt['scientific_claim_verdict']=='not_evaluated'
    assert receipt['harbor_execution'] is False
    assert receipt['source_exit_code']==0
    assert receipt['input_integrity_after'] is True
    with pytest.raises(ValueError,match='duplicate'):
        longrun.worker(run,seconds=5)


def test_watchdog_recovers_terminal_receipt_without_counting_science_failure(run):
    path=run/'source/agent_view/assets/custom_code/MLP.ipynb'
    path.write_text(json.dumps({'cells':[{'cell_type':'code','source':['import time\ntime.sleep(10)\n']}]}))
    contract=json.loads((run/'contract.json').read_text())
    contract['input_sha256'][path.relative_to(run/'source').as_posix()]=longrun.sha(path)
    (run/'contract.json').write_text(json.dumps(contract))
    receipt=longrun.worker(run,seconds=.15)
    assert receipt['state']=='budget_censored'
    assert receipt['source_exit_code']!=0
    assert receipt['scientific_claim_verdict']=='not_evaluated'
    assert receipt['wall_seconds']<5


def test_scheduler_ids_are_not_shell_commands():
    with pytest.raises(ValueError,match='numeric'):
        longrun.status('skipjack','123;scancel 1')


FULLSPEC=importlib.util.spec_from_file_location('automat_longrun_full',ROOT/'tools/automat_longrun_full.py')
full=importlib.util.module_from_spec(FULLSPEC)
FULLSPEC.loader.exec_module(full)


def test_full_run_scientific_hold_is_not_a_permission_or_scheduler_success():
    with pytest.raises(ValueError,match='metric_definition_conflict'):
        full.require_admission({'admission_state':'HOLD','hold_reason':'metric_definition_conflict'})
    with pytest.raises(ValueError,match='traceable'):
        full.require_admission({'admission_state':'admitted'})


def test_recovered_author_formula_is_mse_not_silently_square_rooted_rmse():
    # Explicit synthetic control: it tests arithmetic, not the real training claim.
    rows=[]
    for validation in [.002,.001]:
        row=[]
        for i in range(10):row.extend([.00044+(.000054 if i<5 else -.000054),validation,.003])
        rows.append(row)
    metrics=full.author_eval_metrics(rows)
    assert metrics['best_epoch_zero_based']==1
    assert metrics['author_Avg'][0]==pytest.approx(.00044)
    assert metrics['author_SD'][0]==pytest.approx(.000054)
    assert metrics['square_root_of_author_training_mean_mse']==pytest.approx(.0209761769634)
    assert metrics['metric_definition_conflict'] is True
    assert metrics['scientific_claim_verdict']=='unresolved_metric_definition'


def test_partial_training_matrix_cannot_pass_as_complete(tmp_path):
    import struct
    header=repr({'descr':'<f8','fortran_order':False,'shape':(2,6)}).encode()
    data=[.1]*12;data[7]=float('nan')
    path=tmp_path/'partial.npy'
    path.write_bytes(b'\x93NUMPY\x01\x00'+len(header).to_bytes(2,'little')+header+struct.pack('<12d',*data))
    with pytest.raises(ValueError,match='invalid'):
        full.load_accuracy(path,epochs=2,folds=2)


def test_original_full_compute_outputs_required_before_metric_extraction(tmp_path):
    with pytest.raises(ValueError,match='Incomplete'):
        full.completion_gate(tmp_path)
