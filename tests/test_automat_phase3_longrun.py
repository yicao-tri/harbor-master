"""Phase3 source, state-binding and immutable-metric regression controls."""
import importlib.util
import json
from pathlib import Path
import subprocess

import pytest

ROOT=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location('phase3_longrun_test',ROOT/'tools/automat_phase3_longrun.py')
runner=importlib.util.module_from_spec(spec);spec.loader.exec_module(runner)


def write(path,value):
    path.parent.mkdir(parents=True,exist_ok=True);path.write_text(json.dumps(value));return path


def test_scope_and_launch_admission_do_not_clear_original_hold():
    with pytest.raises(ValueError):runner.scientific_scope({'scope':runner.SCOPE,'original_rmse_claim_status':'PASS'})
    c={'scope':runner.SCOPE,'original_rmse_claim_status':'HOLD','formal_curation_eligible':False}
    with pytest.raises(ValueError,match='authorized'):runner.scientific_scope(c,launch=True)
    c['launch_authorization']='authorized_by_parent';c['source_commit']='a'*40;runner.scientific_scope(c,launch=True)


def test_exact_hf_function_plus_reference_avoids_double_training(tmp_path):
    notebook=write(tmp_path/'n.ipynb',{'cells':[{'cell_type':'code','source':['def nn_cl_bo2(): pass\n']} ]})
    reference=tmp_path/'ref.py';reference.write_text('nn_cl_bo2()\n')
    assert runner.invocation_counts(notebook,reference)==(0,1)
    notebook.write_text(json.dumps({'cells':[{'cell_type':'code','source':['nn_cl_bo2()\n']}]}))
    assert runner.invocation_counts(notebook,reference)==(1,1)


def pair():
    native={'best_epoch_zero_based':3,'Avg':[.1,.2,.3],'SD':[.01,.02,.03]}
    labels=['training_last_minibatch','validation_full_fold','test_full_fixed_set']
    other={'best_epoch_zero_based':3,'metrics':{label:{'mse_mean':native['Avg'][i],'mse_population_sd':native['SD'][i]} for i,label in enumerate(labels)}}
    return native,other


def test_author_numpy_primary_requires_same_epoch_and_all_six_scalars():
    native,other=pair();assert len(runner.compare_author(native,other))==6
    other['best_epoch_zero_based']=4
    with pytest.raises(ValueError,match='epoch'):runner.compare_author(native,other)
    other['best_epoch_zero_based']=3;other['metrics']['test_full_fixed_set']['mse_population_sd']=.99
    with pytest.raises(ValueError,match='discrepancy'):runner.compare_author(native,other)


@pytest.fixture
def source_state(tmp_path,monkeypatch):
    c={'scope':runner.SCOPE,'original_rmse_claim_status':'HOLD','formal_curation_eligible':False,'driver_sha256':'newdriver'}
    write(tmp_path/'contract.json',c)
    state={'state':'source_completed','source_exit_code':0,'contract_sha256':runner.sha(tmp_path/'contract.json'),'driver_sha256':'newdriver','slurm_job_id':'123'}
    monkeypatch.setattr(runner,'verify',lambda *a,**k:None)
    monkeypatch.setattr(runner,'metrics',lambda *a,**k:pytest.fail('Foreign state must not reach metric success'))
    return tmp_path,c,state


@pytest.mark.parametrize('field,value',[('contract_sha256','oldcontract'),('driver_sha256','olddriver'),('slurm_job_id','456')])
def test_foreign_success_state_cannot_be_promoted(source_state,field,value):
    run,c,state=source_state;state[field]=value;write(run/'training-state.json',state)
    result=runner.finalize(run,expected_job_id='123')
    assert result['state']=='finalization_or_parity_error'
    assert result['author_numpy_parity_verified'] is False
    assert result['finalization_failure']['type']=='ValueError'
    assert result['original_rmse_claim_status']=='HOLD'


def test_cached_final_success_rechecks_training_state_provenance(source_state):
    run,c,state=source_state;state['contract_sha256']='oldcontract';write(run/'training-state.json',state)
    write(run/'final-receipt.json',{'state':'source_complete_author_parity_verified','contract_sha256':runner.sha(run/'contract.json'),'driver_sha256':'newdriver','training_state':state})
    with pytest.raises(ValueError,match='another contract'):runner.finalize(run)


def test_fresh_producer_ignores_tampered_cached_sqrt_and_display(tmp_path,monkeypatch):
    write(tmp_path/'contract.json',{'scope':runner.SCOPE});accuracy=tmp_path/'accuracy.npy';accuracy.write_bytes(b'fixture')
    cached=write(tmp_path/'analysis/independent-metrics.json',{'claimed_provenance':'matching','sqrt':999,'display':'forged'})
    attempt=tmp_path/'analysis/new-immutable-attempt';attempt.mkdir()
    def fake(command,**kwargs):
        output=Path(command[command.index('--output')+1]);assert output.parent==attempt
        write(output,{'contract_sha256':runner.sha(tmp_path/'contract.json'),'accuracy_sha256':runner.sha(accuracy),'sqrt':'fresh-producer-value','display':'fresh'})
        return subprocess.CompletedProcess(command,0)
    monkeypatch.setattr(runner.subprocess,'run',fake)
    result,path=runner.fresh_independent(tmp_path,accuracy,attempt)
    assert result['sqrt']=='fresh-producer-value' and path!=cached
    assert json.loads(cached.read_text())['sqrt']==999


def test_watch_retains_network_partials_and_atomically_publishes_verified_collection(tmp_path,monkeypatch):
    class Clock:
        value=0
        def time(self):return self.value
        def sleep(self,seconds):self.value+=seconds
    clock=Clock();monkeypatch.setattr(runner.time,'time',clock.time);monkeypatch.setattr(runner.time,'sleep',clock.sleep)
    calls=[0];collects=[0]
    def remote(*a,**k):
        calls[0]+=1
        if calls[0]==1:raise subprocess.TimeoutExpired('ssh',1)
        if calls[0]==2:return subprocess.CompletedProcess('ssh',255,'','')
        return subprocess.CompletedProcess('ssh',0,'','')
    def collect(host,root,destination):
        destination.mkdir();collects[0]+=1
        if collects[0]==1:
            (destination/'partial').write_text('retained')
            raise subprocess.CalledProcessError(255,'scp')
        write(destination/'collect-receipt.json',{'verified':True});return {'verified':True}
    monkeypatch.setattr(runner,'remote',remote);monkeypatch.setattr(runner,'collect',collect)
    result=runner.watch('skipjack',runner.PREFIX+'test',tmp_path/'watch',seconds=10,interval=1)
    terminal=json.loads((tmp_path/'watch/watch-terminal.json').read_text())
    assert result['verified'] and terminal['network_error_count']==3
    assert (tmp_path/'watch/collect-attempt-001/partial').exists()
    assert (tmp_path/'watch/collected/collect-receipt.json').exists()


def test_watch_integrity_mismatch_is_fatal_not_network_retry(tmp_path,monkeypatch):
    monkeypatch.setattr(runner,'remote',lambda *a,**k:subprocess.CompletedProcess('ssh',0,'',''))
    monkeypatch.setattr(runner,'collect',lambda *a,**k:(_ for _ in ()).throw(ValueError('hash mismatch')))
    result=runner.watch('skipjack',runner.PREFIX+'test',tmp_path/'watch',seconds=10,interval=1)
    assert result['state']=='watch_fatal_error'
    assert result['scientific_pass_imputed'] is False


@pytest.fixture
def collection_source(monkeypatch):
    root=runner.PREFIX+'test';content={}
    enc=lambda value:json.dumps(value).encode()
    content['contract.json']=enc({'driver_sha256':'driver'})
    import hashlib
    digest=lambda value:hashlib.sha256(value).hexdigest()
    state={'contract_sha256':digest(content['contract.json']),'driver_sha256':'driver','slurm_job_id':'123'}
    content['training-state.json']=enc(state)
    content['analysis/attempt/primary-author-metrics.json']=enc({'native':'primary'})
    content['analysis/attempt/independent-metrics.json']=enc({'crosscheck':'independent'})
    content['outputs/CNN_Accuracy.npy']=b'explicit synthetic collector fixture'
    content['terminal-accounting.txt']=b'123|COMPLETED'
    final={'state':'source_complete_author_parity_verified','contract_sha256':digest(content['contract.json']),'driver_sha256':'driver','training_state':state,'primary_metrics_path':'analysis/attempt/primary-author-metrics.json','independent_metrics_path':'analysis/attempt/independent-metrics.json','analysis':{name.removeprefix('analysis/'):{'sha256':digest(data)} for name,data in content.items() if name.startswith('analysis/')},'outputs':{'CNN_Accuracy.npy':{'sha256':digest(content['outputs/CNN_Accuracy.npy'])}}}
    content['final-receipt.json']=enc(final)
    content['terminal-followup-receipt.json']=enc({'source_job_id':'123','final_receipt_sha256':digest(content['final-receipt.json']),'artifact_rehash_passed':True,'accounting_sha256':digest(content['terminal-accounting.txt'])})
    def remote(host,command,**kwargs):
        import shlex
        parts=shlex.split(command);name=parts[-1].removeprefix(root+'/')
        return subprocess.CompletedProcess(command,0 if name in content else 1,content[name].decode() if parts[0]=='cat' and name in content else '','')
    def scp(command,**kwargs):
        name=command[-2].split(':',1)[1].removeprefix(root+'/');Path(command[-1]).write_bytes(content[name]);return subprocess.CompletedProcess(command,0)
    monkeypatch.setattr(runner,'remote',remote);monkeypatch.setattr(runner.subprocess,'run',scp)
    return root,content


def test_successful_collection_binds_required_artifacts_and_selected_immutable_paths(tmp_path,collection_source):
    root,content=collection_source;result=runner.collect('skipjack',root,tmp_path/'collected')
    assert result['scientific_pass_imputed'] is False
    assert (tmp_path/'collected/analysis/primary-author-metrics.json').exists()


@pytest.mark.parametrize('defect',['missing_accuracy','bad_followup_hash','missing_accounting'])
def test_incomplete_or_unbound_successful_collection_is_rejected(tmp_path,collection_source,defect):
    root,content=collection_source
    if defect=='missing_accuracy':del content['outputs/CNN_Accuracy.npy']
    elif defect=='missing_accounting':del content['terminal-accounting.txt']
    else:
        value=json.loads(content['terminal-followup-receipt.json']);value['final_receipt_sha256']='forged';content['terminal-followup-receipt.json']=json.dumps(value).encode()
    with pytest.raises(ValueError):runner.collect('skipjack',root,tmp_path/'collected')


def test_initial_terminal_receipt_ssh255_is_transport_retry_not_integrity_fatal(tmp_path,monkeypatch):
    monkeypatch.setattr(runner,'remote',lambda *a,**k:subprocess.CompletedProcess('ssh',255,'',''))
    with pytest.raises(OSError,match='transport'):
        runner.collect('skipjack',runner.PREFIX+'test',tmp_path/'partial-transport-attempt')
