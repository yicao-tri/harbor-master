"""Post-run readback of actual retained checkpoints; not another training run."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import tarfile


def sha(path):
    h=hashlib.sha256()
    with path.open('rb') as stream:
        for block in iter(lambda:stream.read(1024*1024),b''):h.update(block)
    return h.hexdigest()


def main():
    import torch
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--run-root',type=Path,required=True)
    a=p.parse_args();root=a.run_root.resolve()
    destination=root/'recovery_artifacts'
    destination.mkdir(exist_ok=False)
    source_receipt=json.loads((root/'worker_receipt.json').read_text())
    paths=sorted((root/'outputs/checkpoint').glob('model-*.pt'),key=lambda f:int(f.stem.split('-')[-1]))
    checked=[];valid=[]
    for path in list(dict.fromkeys(paths[:1]+list(reversed(paths[-3:])))):
        try:
            value=torch.load(path,map_location='cpu',weights_only=True)
            expected=source_receipt['outputs'][path.relative_to(root).as_posix()]['sha256']
            if sha(path)!=expected:raise ValueError('Checkpoint differs from terminal manifest')
            checked.append({'path':path.relative_to(root).as_posix(),'readable':True,'sha256':expected})
            valid.append((path,value))
        except Exception as exc:checked.append({'path':path.relative_to(root).as_posix(),'readable':False,'error_type':type(exc).__name__})
    if len(valid)<2:raise ValueError('Need at least two readable checkpoints for update/recovery check')
    first_path,first=valid[0];latest_path,latest=max(valid,key=lambda item:int(item[0].stem.split('-')[-1]))
    first_state=first['model_h_state_dict'];last_state=latest['model_h_state_dict']
    if first_state.keys()!=last_state.keys():raise ValueError('Incompatible model state keys')
    deltas={k:float((last_state[k].double()-first_state[k].double()).abs().max()) for k in first_state}
    parameters={k:v for k,v in deltas.items() if k.endswith(('.weight','.bias'))}
    if not parameters or not any(v>0 for v in parameters.values()):raise ValueError('No learned parameter changed')
    selected=list(dict.fromkeys([first_path,latest_path]))
    for path in selected:shutil.copy2(path,destination/path.name)
    receipt={'schema_version':1,'scope':'posthoc checkpoint readback and actual parameter evolution, not claim accuracy',
             'source_worker_receipt_sha256':sha(root/'worker_receipt.json'),'checked_checkpoints':checked,
             'checkpoint_write_observations':[{'epoch':int(path.stem.split('-')[-1]),'mtime_ns':path.stat().st_mtime_ns,'bytes':path.stat().st_size} for path in paths],
             'timestamp_interpretation':'Filesystem checkpoint write timestamps for first fold; not per-epoch CPU instrumentation',
             'first_epoch':int(first_path.stem.split('-')[-1]),'latest_readable_epoch':int(latest_path.stem.split('-')[-1]),
             'changed_state_tensors':sum(v>0 for v in deltas.values()),'state_tensor_count':len(deltas),
             'maximum_absolute_state_change':max(deltas.values()),'changed_parameter_tensors':sum(v>0 for v in parameters.values()),
             'maximum_absolute_parameter_change':max(parameters.values()),'output_sha256':{p.name:sha(p) for p in destination.glob('*.pt')},
             'torch_version':torch.__version__,'script_sha256':sha(Path(__file__)),'scientific_claim_verdict':'not_evaluated'}
    (destination/'recovery_receipt.json').write_text(json.dumps(receipt,indent=2,sort_keys=True)+'\n')
    with tarfile.open(root/'recovery-example.tar','w') as archive:
        for path in sorted(destination.iterdir()):archive.add(path,arcname=path.name,recursive=False)
    (root/'recovery-example.sha256').write_text(sha(root/'recovery-example.tar')+'\n')
    print(json.dumps(receipt))


if __name__=='__main__':main()
