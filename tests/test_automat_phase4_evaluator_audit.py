"""Synthetic arithmetic fixtures only; these are not original scientific results."""
import hashlib
import importlib.util
import json
from pathlib import Path
import pytest

spec=importlib.util.spec_from_file_location('phase4_audit',Path(__file__).resolve().parents[1]/'tools/automat_phase4_evaluator_audit.py')
m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)

@pytest.fixture
def source(tmp_path, monkeypatch):
    # A synthetic evaluator with the same scientific operations, not claimed author evidence.
    p=tmp_path/'synthetic.ipynb'
    code='''import numpy as np
B=np.load("CNN_Accuracy.npy")
A=np.zeros([np.shape(B)[0],4])
C=np.zeros([np.shape(B)[0],4])
kfold=10
for i in range(np.shape(B)[0]):
    A[i][0]=i
    C[i][0]=i
    for s in range(3):
        A[i][s+1]=np.mean(B[i,s:3*kfold:3])
        C[i][s+1]=np.std(B[i,s:3*kfold:3])
print("excluded output")
raise RuntimeError("plot-like tail must not execute")
'''
    p.write_text(json.dumps({'cells':[{'cell_type':'code','source':code}]}))
    monkeypatch.setattr(m,'AUTHOR_SHA',hashlib.sha256(p.read_bytes()).hexdigest())
    return p

@pytest.fixture
def matrix(tmp_path):
    import numpy as np
    p=tmp_path/'fixture.npy'
    b=np.ones((1500,30),dtype=np.float64)
    b[:,1::3]=10
    b[4,1::3]=1;b[5,1::3]=1
    b[4,0::3]=[1,9]*5
    np.save(p,b)
    return p


def test_synthetic_epoch_tie_population_sd_nonlinear_order(source,matrix):
    r=m.audit(matrix,source)
    assert r['primary_author_numpy']['best_epoch_zero_based']==4
    s=r['independent_statistics']['training_last_minibatch']
    assert s['mse_mean']==5 and s['mse_population_sd']==4
    assert s['mean_fold_sqrt_mse']==2 and s['population_sd_fold_sqrt_mse']==1
    assert s['sqrt_mean_mse']!=2
    assert len(r['six_scalar_parity'])==6
    assert r['original_rmse_claim_status']=='HOLD' and r['formal_curation_eligible'] is False


def test_frozen_author_hash_required(source,matrix,monkeypatch):
    monkeypatch.setattr(m,'AUTHOR_SHA','not-source')
    with pytest.raises(ValueError,match='hash differs'): m.audit(matrix,source)

@pytest.mark.parametrize('kind',['shape','negative','nonfinite'])
def test_invalid_matrix_rejected(source,matrix,kind):
    import numpy as np
    b=np.load(matrix)
    if kind=='shape': b=b[:1499]
    elif kind=='negative': b[0,0]=-1
    else: b[0,0]=np.nan
    np.save(matrix,b)
    with pytest.raises(ValueError): m.audit(matrix,source)


def test_receipt_mismatch_rejected(source,matrix):
    r=m.audit(matrix,source)
    primary={'original_rmse_claim_status':'HOLD','formal_curation_eligible':False,
        'primary_author_numpy':dict(r['primary_author_numpy']),
        'primary_display_diagnostics':r['new_secondary_display_diagnostics']}
    primary['primary_author_numpy']['best_epoch_zero_based']=3
    with pytest.raises(ValueError,match='epoch mismatch'):m.audit(matrix,source,primary)


def test_stored_receipts_all_statistics_and_display_checked(source,matrix):
    r=m.audit(matrix,source)
    primary={'original_rmse_claim_status':'HOLD','formal_curation_eligible':False,
        'primary_author_numpy':r['primary_author_numpy'],
        'primary_display_diagnostics':r['new_secondary_display_diagnostics']}
    stored={'accuracy_sha256':r['accuracy_sha256'],
        'best_epoch_zero_based':r['primary_author_numpy']['best_epoch_zero_based'],
        'metrics':r['independent_statistics']}
    out=m.audit(matrix,source,primary,stored)
    assert out['stored_primary_receipt']=='all_six_scalars_and_epoch_verified'
    assert out['stored_independent_receipt']=='mse_and_all_sqrt_statistics_verified'
    stored['metrics']['training_last_minibatch']['mean_fold_sqrt_mse']=3
    with pytest.raises(ValueError,match='Numerical parity'):m.audit(matrix,source,primary,stored)


def test_missing_atomic_collection_pending(tmp_path):
    out=m.audit_collection(tmp_path/'not-collected','not-used','not-used')
    assert out['status']=='PENDING' and out['original_rmse_claim_status']=='HOLD'
    assert 'primary_author_numpy' not in out


def test_complete_collection_bindings_and_terminal_job_identity(tmp_path,source,matrix):
    import shutil
    c=tmp_path/'collected';(c/'analysis').mkdir(parents=True);(c/'outputs').mkdir()
    shutil.copy(matrix,c/'outputs/CNN_Accuracy.npy')
    def put(name,value):
        p=c/name;p.write_text(json.dumps(value));return m.sha(p)
    r=m.audit(matrix,source)
    primary={'original_rmse_claim_status':'HOLD','formal_curation_eligible':False,
        'primary_author_numpy':r['primary_author_numpy'],'primary_display_diagnostics':r['new_secondary_display_diagnostics']}
    stored={'accuracy_sha256':r['accuracy_sha256'],'best_epoch_zero_based':4,'metrics':r['independent_statistics']}
    ph=put('analysis/primary-author-metrics.json',primary);ih=put('analysis/independent-metrics.json',stored)
    ch=put('contract.json',{'remote_run_root':'synthetic','driver_sha256':'driver','author_eval_sha256':m.AUTHOR_SHA})
    primary['contract_sha256']=ch;stored['contract_sha256']=ch
    ph=put('analysis/primary-author-metrics.json',primary);ih=put('analysis/independent-metrics.json',stored)
    state={'slurm_job_id':'11','contract_sha256':ch,'driver_sha256':'driver'}
    put('training-state.json',state)
    (c/'terminal-accounting.txt').write_text('synthetic fixture only')
    terminal={'state':'source_complete_author_parity_verified','contract_sha256':ch,'training_state':state,
        'original_rmse_claim_status':'HOLD','formal_curation_eligible':False,
        'primary_metrics_path':'analysis/attempt/primary.json','independent_metrics_path':'analysis/attempt/independent.json',
        'outputs':{'CNN_Accuracy.npy':{'sha256':m.sha(c/'outputs/CNN_Accuracy.npy')}},
        'analysis':{'attempt/primary.json':{'sha256':ph},'attempt/independent.json':{'sha256':ih}}}
    th=put('final-receipt.json',terminal)
    follow={'final_receipt_sha256':th,'artifact_rehash_passed':True,'source_job_id':'11','followup_job_id':'12',
        'accounting_sha256':m.sha(c/'terminal-accounting.txt')}
    put('terminal-followup-receipt.json',follow)
    submit=tmp_path/'submission.json';submit.write_text(json.dumps({'contract_sha256':ch,'remote_root':'synthetic','source_job_id':'11','terminal_job_id':'12'}))
    def manifest(): put('collect-receipt.json',{'remote_root':'synthetic','files':{p.relative_to(c).as_posix():m.sha(p) for p in c.rglob('*') if p.is_file() and p.name!='collect-receipt.json'}})
    manifest()
    assert m.audit_collection(c,source,submit)['status']=='evaluated_frozen_complete_matrix'
    follow['followup_job_id']='wrong';put('terminal-followup-receipt.json',follow);manifest()
    with pytest.raises(ValueError,match='followup job'):m.audit_collection(c,source,submit)
