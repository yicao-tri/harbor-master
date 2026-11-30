"""Receipt-integrity tests use synthetic fixtures, never additional science runs."""
import importlib.util
import json
from pathlib import Path
import shutil

import pytest

ROOT=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location('phase2_validate',ROOT/'tools/automat_phase2_validate.py')
validator=importlib.util.module_from_spec(spec);spec.loader.exec_module(validator)


def write(path,value):
    path.parent.mkdir(parents=True,exist_ok=True);path.write_text(json.dumps(value,sort_keys=True)+'\n')


def read(path):return json.loads(path.read_text())


@pytest.fixture
def project(tmp_path):
    """Small internally coherent offline archive of the prespecified16 slots."""
    paths={key:tmp_path/rel for key,rel in validator.INPUTS.items()}
    groups={}
    for key,tasks,repetitions,models in [('canonical',validator.CANONICAL,3,1),('public',validator.PUBLIC,1,0)]:
        root=tmp_path/'raw'/key;digests={};trials=[]
        for task in sorted(tasks):
            snapshot=root/'tasks'/task;snapshot.mkdir(parents=True)
            (snapshot/'instruction.md').write_text('Synthetic integrity fixture, not a scientific task')
            digests[task]=validator.digest_dir(snapshot)
            for agent,count in [('oracle',repetitions),('nop',1),('codex',models)]:
                for attempt in range(1,count+1):
                    name=f'{task}-{agent}-{attempt}';job=root/'jobs'/name;trial=job/'fixture-trial'
                    artifact=trial/'artifacts';artifact.mkdir(parents=True)
                    (artifact/'manifest.json').write_text('synthetic fixture manifest')
                    if agent!='nop':
                        output=artifact/'app/output';output.mkdir(parents=True)
                        for filename in ['analysis.py','predictions.npz','result.json','report.md']:
                            (output/filename).write_text('Synthetic '+task+' '+agent+' '+filename)
                    reward=0 if agent=='nop' else 1
                    verification={'status':'fail' if agent=='nop' else 'pass','curation_eligible':False}
                    write(trial/'verifier/verification.json',verification)
                    write(trial/'result.json',{'exception_info':None,'verifier_result':{'rewards':{'reward':reward}}})
                    write(job/'result.json',{'finished_at':'synthetic terminal fixture'})
                    write(trial/'agent/trajectory.json',{'synthetic_fixture':True})
                    hashes={p.relative_to(artifact).as_posix():validator.sha(p) for p in artifact.rglob('*') if p.is_file()}
                    trials.append({'task':task,'agent':agent,'attempt':attempt,'status':'terminal','job':str(job),
                                   'reward':reward,'error':None,'verification':verification,
                                   'job_sha256':validator.sha(job/'result.json'),'trial_sha256':validator.sha(trial/'result.json'),
                                   'artifacts':hashes,'usage':{'cost_usd':None}})
        contract={'task_digests':digests,'synthetic_fixture':True};write(paths[key+'_contract'],contract)
        groups[key]={'contract_sha256':validator.sha(paths[key+'_contract']),'task_digests':digests,'private_raw_root':str(root),'trials':trials,'curation_eligible':False}
        write(paths[key],groups[key])
    replay_root=tmp_path/'raw/replay';replays=[]
    for trial in groups['canonical']['trials']:
        if trial['agent']!='codex':continue
        out=replay_root/trial['task'];out.mkdir(parents=True)
        original=Path(trial['job'])/'fixture-trial/artifacts/app/output'
        hashes={}
        for p in original.iterdir():shutil.copy2(p,out/p.name);hashes[p.name]=validator.sha(p)
        write(out/'replay-verification.json',trial['verification'])
        replays.append({'task':trial['task'],'input_analysis_reused':True,'regenerated_files':['predictions.npz','result.json','report.md'],
                        'output_sha256':hashes,'byte_identity':{name:True for name in hashes},'source_analysis_sha256':hashes['analysis.py'],'verification':trial['verification']})
    write(paths['replay'],{'source_receipt_sha256':validator.sha(paths['canonical']),'network':'none','credentials_mounted':False,'private_raw_root':str(replay_root),'replays':replays,'curation_eligible':False})
    source_root=tmp_path/'raw/source';tasks=[];commit='a'*40
    for suffix,files in validator.SOURCE_FILES.items():
        rows=[]
        for name in sorted(files):
            rel=Path(*Path(name).parts[1:]);file=source_root/'downloads'/suffix/rel;file.parent.mkdir(parents=True,exist_ok=True);file.write_text('Synthetic public-source bytes '+name)
            role='public_author_notebook' if name.endswith('.ipynb') else 'input_array'
            rows.append({'path':name,'role':role,'url':f'https://raw.githubusercontent.com/ashargh1/LLM/{commit}/{name}',
                         'commit':commit,'anonymous_http_200':True,'canonical_byte_equal':True,'sha256':validator.sha(file),'bytes':file.stat().st_size})
        version={'0009':'2410.14614v2','0069':'2408.06237v1','0053':'2604.18322v1'}[suffix]
        paper=source_root/'downloads'/suffix/(version+'.pdf');paper.write_text('Synthetic paper fixture, not an actual PDF')
        tasks.append({'task_name':'automat-public-source-'+suffix,'task_suffix':suffix,'all_required_source_artifacts_anonymously_downloaded':True,'files':rows,
                      'paper':{'arxiv':version,'url':'https://arxiv.org/pdf/'+version,'anonymous_http_200':True,'sha256':validator.sha(paper),'bytes':paper.stat().st_size}})
    write(paths['source'],{'variant_id':'automat-public-source-preview','source_commit':commit,'all_required_artifacts_public':True,'contains_gated_downloads':False,
                           'rights_cleared_for_redistribution':False,'curation_eligible':False,'canonical_comparison_requested':True,'raw_cache':str(source_root),'tasks':tasks,
                           'anonymous_requests':[{'status':200,'authorization_header_sent':False,'cookies_sent':False}]})
    write(paths['variant'],{'id':'automat-public-source-preview','access':'public','curation_eligible':False,'asset_redistribution_rights':'not_established'})
    write(paths['original_access'],{'benchmark_entry':{'id':'automat','access':'gated'}})
    return tmp_path


def test_prespecified_archive_validates_with_and_without_raw(project):
    compact=validator.validate(project)
    raw=validator.validate(project,True)
    assert compact['counts']['canonical_trials']==10 and raw['counts']['public_build_trials']==6
    assert raw['counts']['public_binary_assets']==9
    assert raw['access_scope']['same_benchmark_setting'] is False
    assert 'post-hoc' in raw['inventory_timing']
    assert len(raw['derived_raw_hash_inventory']['canonical'])==10


def update_model(project,error=None,reward=0):
    path=project/validator.INPUTS['canonical'];receipt=read(path)
    trial=next(t for t in receipt['trials'] if t['agent']=='codex')
    trial['reward']=reward;trial['error']=error
    trial['verification']=None if error else {'status':'fail','curation_eligible':False}
    actual_path=Path(trial['job'])/'fixture-trial/result.json';actual=read(actual_path)
    actual['exception_info']=error;actual['verifier_result']=None if error else {'rewards':{'reward':reward}}
    write(actual_path,actual);trial['trial_sha256']=validator.sha(actual_path)
    if not error:write(actual_path.parent/'verifier/verification.json',trial['verification'])
    write(path,receipt)
    replay_path=project/validator.INPUTS['replay'];replay=read(replay_path);replay['source_receipt_sha256']=validator.sha(path);write(replay_path,replay)


def test_scientific_model_failure_is_preserved_not_rejected(project):
    update_model(project)
    result=validator.validate(project,True)
    models=[row for row in result['summary_rows'] if row['agent']=='codex']
    assert models[0]['reward']==0 and models[0]['scientific_outcome']=='fail' and models[0]['valid_opportunity']


def test_infrastructure_model_attempt_remains_data_not_science(project):
    update_model(project,error={'exception_type':'SyntheticProviderUnavailable'},reward=None)
    result=validator.validate(project,True)
    model=next(row for row in result['summary_rows'] if row['agent']=='codex')
    assert model['scientific_outcome']=='not_assessed' and not model['valid_opportunity']


@pytest.mark.parametrize('attack',['missing_slot','duplicate_slot','failed_oracle','passing_noop','changed_contract','gated_url','relabel_original'])
def test_invalid_controls_or_scope_cannot_validate(project,attack):
    key='canonical';path=project/validator.INPUTS[key];data=read(path)
    if attack=='missing_slot':data['trials'].pop()
    elif attack=='duplicate_slot':data['trials'].append(data['trials'][0])
    elif attack=='failed_oracle':data['trials'][0]['reward']=0
    elif attack=='passing_noop':next(t for t in data['trials'] if t['agent']=='nop')['reward']=1
    elif attack=='changed_contract':
        path=project/validator.INPUTS['canonical_contract'];data=read(path);data['changed']=True
    elif attack=='gated_url':
        path=project/validator.INPUTS['source'];data=read(path);data['tasks'][0]['files'][0]['url']='https://huggingface.co/gated/data'
    else:
        path=project/validator.INPUTS['original_access'];data=read(path);data['benchmark_entry']['access']='public'
    write(path,data)
    with pytest.raises(ValueError):validator.validate(project)


@pytest.mark.parametrize('attack',['task','artifact','trial','public_binary','replay'])
def test_raw_hash_tampering_is_detected(project,attack):
    canonical=read(project/validator.INPUTS['canonical']);first=canonical['trials'][0]
    if attack=='task':p=Path(canonical['private_raw_root'])/'tasks'/first['task']/'instruction.md'
    elif attack=='artifact':p=Path(first['job'])/'fixture-trial/artifacts/app/output/analysis.py'
    elif attack=='trial':p=Path(first['job'])/'fixture-trial/result.json'
    elif attack=='public_binary':
        source=read(project/validator.INPUTS['source']);task=source['tasks'][0];file=next(f for f in task['files'] if f['role']!='public_author_notebook');p=Path(source['raw_cache'])/'downloads'/task['task_suffix']/Path(*Path(file['path']).parts[1:])
    else:
        replay=read(project/validator.INPUTS['replay']);p=Path(replay['private_raw_root'])/replay['replays'][0]['task']/'analysis.py'
    p.write_text('Tampered synthetic fixture')
    with pytest.raises(ValueError):validator.validate(project,True)


def test_additional_trace_hashes_are_explicit_posthoc_observations(project):
    before=validator.validate(project,True)
    receipt=read(project/validator.INPUTS['canonical']);first=receipt['trials'][0]
    trace=Path(first['job'])/'fixture-trial/agent/trajectory.json';trace.write_text('new posthoc synthetic trace observation')
    after=validator.validate(project,True)
    key='fixture-trial/agent/trajectory.json'
    assert before['derived_raw_hash_inventory']['canonical'][0]['files'][key]['sha256']!=after['derived_raw_hash_inventory']['canonical'][0]['files'][key]['sha256']
    assert 'not launch attestations' in after['inventory_timing']
