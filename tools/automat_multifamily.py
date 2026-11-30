"""Stage two full checkpoint-inference tasks or replay their unchanged references.

Gated arrays/checkpoints and paper PDFs remain under ignored .work/. Selection
and criteria were frozen in docs/automat/multifamily/selection-contract.json.
"""
import argparse
import hashlib
import importlib.util
import io
import json
import os
from pathlib import Path
import shutil
from contextlib import redirect_stdout

ROOT=Path(__file__).resolve().parents[1]
REV='58d2fe48b90bde4ba05678881e68681302af959f'


def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()


def module(name,path):
    spec=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m


def stage(source,output,ids):
    if output.exists():raise ValueError('Use a fresh output directory')
    output.mkdir(parents=True)
    overrides=output/'overrides'
    for number in ids:
        name='AUTOMAT-'+number;original=ROOT/'adapters/automat-phase2'/name
        contract=json.loads((original/'pilot.json').read_text())
        assets=source/'claims'/name/'agent_view/assets'
        for rel,digest in contract['assets_sha256'].items():
            if sha(assets/rel)!=digest:raise ValueError('Source hash mismatch: '+name+'/'+rel)
        overlay=overrides/name;overlay.mkdir(parents=True)
        for rel in ['task.toml','instruction.md','environment','tests','solution']:
            src=original/rel
            if src.is_dir():shutil.copytree(src,overlay/rel,ignore=shutil.ignore_patterns('__pycache__','*.pyc'))
            else:shutil.copy2(src,overlay/rel)
        # Trusted evaluator inputs never enter environment/ or solver-visible agent_view.
        for rel in contract['assets_sha256']:
            if Path(rel).suffix in ['.npy','.pt']:
                dst=overlay/'tests/reference/assets'/rel;dst.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(assets/rel,dst)
    adapter=module('automat_phase2_adapter',ROOT/'adapters/automat/src/automat/adapter.py')
    adapter.Adapter(output/'tasks',source,task_ids=['AUTOMAT-'+n for n in ids],overrides_dir=overrides).run()
    result={'schema_version':1,'dataset_revision':REV,'task_ids':['AUTOMAT-'+n for n in ids],'task_root':str((output/'tasks').resolve()),'curation_eligible':False}
    (output/'stage-receipt.json').write_text(json.dumps(result,indent=2)+'\n')
    return result


def original_reference(source,output,number):
    import numpy as np
    import torch
    import sklearn.metrics
    torch.set_num_threads(1)
    if output.exists():raise ValueError('Use a fresh output directory')
    claim=source/'claims'/('AUTOMAT-'+number)
    notebook=next((claim/'reference/impl/src').glob('*.ipynb'))
    output.mkdir(parents=True)
    assets=claim/'agent_view/assets'
    shutil.copytree(assets/'checkpoint',output/'checkpoint')
    for p in (assets/'input_data').glob('*.npy'):shutil.copy2(p,output/p.name)
    code='\n\n'.join(''.join(c['source']) for c in json.loads(notebook.read_text())['cells'] if c['cell_type']=='code')
    (output/'unchanged_reference.py').write_text(code)
    captured=[]
    original_r2=sklearn.metrics.r2_score;original_load=torch.load
    def record_r2(y,pred,*args,**kwargs):
        captured.append(np.asarray(pred).copy());return original_r2(y,pred,*args,**kwargs)
    def cpu_load(*args,**kwargs):
        kwargs.setdefault('map_location','cpu');kwargs.setdefault('weights_only',True);return original_load(*args,**kwargs)
    cwd=Path.cwd();stdout=io.StringIO();ns={'__name__':'__main__'}
    try:
        sklearn.metrics.r2_score=record_r2;torch.load=cpu_load
        os.chdir(output)
        with redirect_stdout(stdout):exec(compile(code,str(notebook.resolve()),'exec'),ns)
    finally:
        os.chdir(cwd);torch.load=original_load;sklearn.metrics.r2_score=original_r2
    runtime=module('automat_phase2_runtime',ROOT/'adapters/automat-phase2/runtime.py')
    adapted=runtime.torch_forward(number,assets)
    if number=='0069':
        values={'probabilities':ns['pred_2h_star_test'].detach().numpy(),'predictions':ns['acc_hi_0_test'].numpy()}
    else:
        if len(captured)!=2:raise ValueError('Expected exactly two original R2 calls')
        values=dict(zip(['gaussian','wercs'],[p.reshape(-1) for p in captured]))
    np.savez(output/'original_predictions.npz',**values)
    comparisons={key:{'max_abs_error':float(np.max(np.abs(values[key]-adapted[key]))),'allclose':bool(np.allclose(values[key],adapted[key],rtol=1e-5,atol=1e-5))} for key in values}
    if not all(v['allclose'] for v in comparisons.values()):raise ValueError('Original/adapted numerical mismatch')
    result={'schema_version':1,'claim_id':'AUTOMAT-'+number,'scope':'unchanged original notebook numerical replay, not holistic judge parity','notebook_sha256':sha(notebook),'extracted_code_sha256':sha(output/'unchanged_reference.py'),'original_stdout':stdout.getvalue(),'environment_glue':['map torch.load to CPU; weights_only=True','torch CPU threads=1'],'metrics':runtime.metrics(number,values,assets),'prediction_comparisons':comparisons,'curation_eligible':False,'input_sha256':runtime.inputs(assets),'package_versions':{'torch':torch.__version__,'numpy':np.__version__}}
    (output/'original-reference-receipt.json').write_text(json.dumps(result,indent=2)+'\n')
    return result


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('action',choices=['stage','original-reference']);p.add_argument('--source-dir',type=Path,required=True);p.add_argument('--output-dir',type=Path,required=True);p.add_argument('--task-ids',nargs='+',choices=['0069','0053'],default=['0069','0053'])
    a=p.parse_args();source=a.source_dir.resolve();output=a.output_dir.resolve()
    if a.action=='stage':result=stage(source,output,a.task_ids)
    else:
        if len(a.task_ids)!=1:p.error('original-reference requires one task ID')
        result=original_reference(source,output,a.task_ids[0])
    print(json.dumps(result,sort_keys=True))


if __name__=='__main__':main()
