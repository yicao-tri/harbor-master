"""CPU checkpoint inference and independent NumPy grading for two AutoMat claims.

Original checkpoint files are trusted, hash-pinned task inputs. Submitted code or
checkpoints are never loaded by the verifier. Uses weights_only=True for the
source checkpoints. Torch and NumPy implementations share only IO/metric helpers.
"""
import argparse
import hashlib
import json
from pathlib import Path
import numpy as np


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def weights(path):
    import torch
    state = torch.load(path, map_location='cpu', weights_only=True)
    return state.get('model_state_dict', state.get('model_h_state_dict'))


def torch_forward(claim, assets):
    import torch
    import torch.nn.functional as F
    torch.set_num_threads(1)
    x = torch.as_tensor(np.load(assets/'input_data/xlo_test.npy', allow_pickle=False), dtype=torch.float32)
    def linear(z, state, prefix):
        return F.linear(z, state[prefix+'.weight'], state[prefix+'.bias'])
    with torch.no_grad():
        if claim == '0069':
            state=weights(assets/'checkpoint/model-211.pt');z=x
            keys=sorted((k[:-7] for k in state if k.endswith('.weight')), key=lambda k:int(k.split('.')[1]))
            for i,key in enumerate(keys):
                z=linear(z,state,key)
                z=torch.sigmoid(z) if i==len(keys)-1 else torch.tanh(z)
            return {'probabilities':z.numpy(), 'predictions':torch.round(z).to(torch.int8).numpy()}
        output={}
        for label,filename in [('gaussian','model-87.pt'),('wercs','model-298.pt')]:
            state=weights(assets/'checkpoint'/filename);z=x
            keys=sorted((k[:-7] for k in state if k.startswith('z_h.') and k.endswith('.weight')),key=lambda k:int(k.split('.')[1]))
            for key in keys:z=torch.tanh(linear(z,state,key))
            pi=torch.softmax(linear(z,state,'z_pi'),dim=-1)
            mu=(torch.tanh(linear(z,state,'z_mu'))+1)/2
            output[label]=torch.sum(pi*mu,dim=-1).numpy()
        return output


def numpy_forward(claim, assets):
    x=np.load(assets/'input_data/xlo_test.npy',allow_pickle=False).astype(np.float32)
    def linear(z,state,prefix):
        return z@state[prefix+'.weight'].numpy().T+state[prefix+'.bias'].numpy()
    if claim == '0069':
        state=weights(assets/'checkpoint/model-211.pt');z=x
        keys=sorted((k[:-7] for k in state if k.endswith('.weight')),key=lambda k:int(k.split('.')[1]))
        for i,key in enumerate(keys):
            z=linear(z,state,key)
            z=1/(1+np.exp(-z)) if i==len(keys)-1 else np.tanh(z)
        return {'probabilities':z,'predictions':np.rint(z).astype(np.int8)}
    output={}
    for label,filename in [('gaussian','model-87.pt'),('wercs','model-298.pt')]:
        state=weights(assets/'checkpoint'/filename);z=x
        keys=sorted((k[:-7] for k in state if k.startswith('z_h.') and k.endswith('.weight')),key=lambda k:int(k.split('.')[1]))
        for key in keys:z=np.tanh(linear(z,state,key))
        raw=linear(z,state,'z_pi');raw=raw-np.max(raw,axis=1,keepdims=True)
        pi=np.exp(raw);pi=pi/np.sum(pi,axis=1,keepdims=True)
        mu=(np.tanh(linear(z,state,'z_mu'))+1)/2
        output[label]=np.sum(pi*mu,axis=-1)
    return output


def metrics(claim, arrays, assets):
    labels=np.load(assets/'input_data/ylo_test.npy',allow_pickle=False)
    if claim=='0069':
        prediction=arrays['predictions']
        if prediction.shape!=labels.shape or not np.isin(labels,[0,1]).all():raise ValueError('Invalid binary labels/predictions')
        correct=int(np.all(prediction==labels,axis=1).sum())
        return {'row_count':len(labels),'correct_complete_phase_sets':correct,'exact_match_accuracy':correct/len(labels)}
    truth=labels[:,0].astype(np.float64)
    denominator=np.sum((truth-truth.mean())**2)
    if not denominator>0:raise ValueError('Undefined R2: constant target')
    result={'row_count':len(labels)}
    for key in ('gaussian','wercs'):
        pred=arrays[key]
        if pred.shape!=truth.shape:raise ValueError('Wrong prediction shape')
        result[key+'_r2']=float(1-np.sum((truth-pred.astype(np.float64))**2)/denominator)
    return result


def inputs(assets):
    return {str(p.relative_to(assets)):sha(p) for p in sorted(assets.rglob('*')) if p.is_file() and p.suffix in ('.pt','.npy')}


def solve(claim,assets,output):
    values=torch_forward(claim,assets);result=metrics(claim,values,assets)
    result.update(schema_version=1,claim_id='AUTOMAT-PUBLIC-SOURCE-'+claim,input_sha256=inputs(assets))
    output.mkdir(parents=True,exist_ok=True)
    np.savez(output/'predictions.npz',**values)
    (output/'result.json').write_text(json.dumps(result,indent=2,allow_nan=False)+'\n')
    (output/'report.md').write_text('# AutoMat checkpoint inference\n\nCPU float32 evaluation of supplied pretrained checkpoints, no training or replacement labels. '
        '0069 uses exact eight-phase-set match after torch.round; 0053 compares FCC mixture-mean R2 on identical source test rows. '
        'Original holistic LLM judgement and independent physical-label validation remain separate.\n')
    return result


def verify(claim,assets,submission):
    with np.load(submission/'predictions.npz',allow_pickle=False) as z:
        actual={k:z[k] for k in z.files}
    expected=numpy_forward(claim,assets)
    if set(actual)!=set(expected):raise ValueError('Wrong prediction array keys')
    max_error=0.0
    for key,value in expected.items():
        candidate=actual[key]
        if candidate.shape!=value.shape or not np.isfinite(candidate).all():raise ValueError('Invalid prediction shape/nonfinite values')
        if key=='predictions':
            if not np.array_equal(candidate,value):raise ValueError('Wrong per-row phase set')
        elif not np.allclose(candidate,value,rtol=1e-5,atol=1e-5):raise ValueError('Predictions do not match trusted checkpoint inference')
        max_error=max(max_error,float(np.max(np.abs(candidate.astype(float)-value.astype(float)))))
    result=json.loads((submission/'result.json').read_text())
    if result.get('schema_version')!=1 or result.get('claim_id')!='AUTOMAT-PUBLIC-SOURCE-'+claim or result.get('input_sha256')!=inputs(assets):raise ValueError('Wrong input provenance/schema')
    observed=metrics(claim,actual,assets)
    for key,value in observed.items():
        candidate=result.get(key)
        if isinstance(candidate,bool) or not isinstance(candidate,(int,float)) or not np.isfinite(candidate) or not np.isclose(candidate,value,rtol=1e-6,atol=1e-7):raise ValueError('Incorrect metric '+key)
    if claim=='0069':
        criterion='0.85 <= exact_match_accuracy <= 0.95 (original reference ±0.05)'
        scientific=.85<=observed['exact_match_accuracy']<=.95
    else:
        criterion='wercs_r2 < gaussian_r2 on identical FCC test rows'
        scientific=observed['wercs_r2']<observed['gaussian_r2']
    if not scientific:raise ValueError('Original scientific criterion not met')
    for name in ['analysis.py','report.md']:
        if not (submission/name).is_file() or not (submission/name).read_text().strip():raise ValueError('Missing method artifact '+name)
    return {'status':'pass','claim_id':'AUTOMAT-PUBLIC-SOURCE-'+claim,'scientific_criterion':criterion,'metrics':observed,
            'max_torch_numpy_difference':max_error,'scientific_claim_verdict':'numerical_criterion_met',
            'original_llm_judge_parity':'unmeasured','curation_eligible':False}


def main():
    p=argparse.ArgumentParser();p.add_argument('action',choices=['solve','verify']);p.add_argument('--claim-id',choices=['0069','0053'],required=True)
    p.add_argument('--assets',type=Path,required=True);p.add_argument('--output',type=Path,required=True);p.add_argument('--report',type=Path)
    a=p.parse_args()
    if a.action=='solve':result=solve(a.claim_id,a.assets,a.output)
    else:
        try:result=verify(a.claim_id,a.assets,a.output)
        except Exception as exc:
            if a.report:
                a.report.parent.mkdir(parents=True,exist_ok=True);a.report.write_text(json.dumps({'status':'fail','error':str(exc),'curation_eligible':False},indent=2)+'\n')
            raise SystemExit(1)
    if a.report:
        a.report.parent.mkdir(parents=True,exist_ok=True);a.report.write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps(result,sort_keys=True))


if __name__=='__main__':main()
