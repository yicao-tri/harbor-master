"""Scientific negative controls for the independent checkpoint graders.

Synthetic arrays/models here are test fixtures, never reported benchmark tasks.
"""
import importlib.util
import json
from pathlib import Path

import pytest

np=pytest.importorskip('numpy')
ROOT=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location('phase2_runtime',ROOT/'adapters/automat-phase2/runtime.py')
runtime=importlib.util.module_from_spec(spec);spec.loader.exec_module(runtime)


class Tensor:
    def __init__(self,a):self.a=np.asarray(a,dtype=np.float32)
    def numpy(self):return self.a


@pytest.fixture(params=['0069','0053'])
def submission(tmp_path,monkeypatch,request):
    claim=request.param;assets=tmp_path/'assets';out=tmp_path/'output'
    (assets/'input_data').mkdir(parents=True);(assets/'checkpoint').mkdir();out.mkdir()
    features=34 if claim=='0069' else 41
    np.save(assets/'input_data/xlo_test.npy',np.zeros((10,features)))
    labels=np.ones((10,8)) if claim=='0069' else np.tile(np.linspace(.1,.9,10)[:,None],(1,8))
    if claim=='0069':labels[-1,:]=0
    np.save(assets/'input_data/ylo_test.npy',labels)
    names=['model-211.pt'] if claim=='0069' else ['model-87.pt','model-298.pt']
    for name in names:(assets/'checkpoint'/name).write_bytes(b'synthetic sealed checkpoint')
    def weights(path):
        if claim=='0069':return {'stack.0.L.weight':Tensor(np.zeros((8,34))),'stack.0.L.bias':Tensor(np.full(8,np.log(3)))}
        # Constant .50 predictions outperform .40 on a target with mean .50.
        mu=0 if path.name=='model-87.pt' else np.arctanh(-.2)
        return {'z_h.0.weight':Tensor(np.zeros((1,41))),'z_h.0.bias':Tensor([0]),
                'z_pi.weight':Tensor([[0]]),'z_pi.bias':Tensor([0]),
                'z_mu.weight':Tensor([[0]]),'z_mu.bias':Tensor([mu])}
    monkeypatch.setattr(runtime,'weights',weights)
    arrays=runtime.numpy_forward(claim,assets)
    np.savez(out/'predictions.npz',**arrays)
    result=runtime.metrics(claim,arrays,assets)
    result.update(schema_version=1,claim_id='AUTOMAT-'+claim,input_sha256=runtime.inputs(assets))
    (out/'result.json').write_text(json.dumps(result));(out/'analysis.py').write_text('# synthetic analysis fixture\n');(out/'report.md').write_text('Synthetic method report')
    return claim,assets,out


def test_independent_known_metric(submission):
    claim,assets,out=submission
    result=runtime.verify(claim,assets,out)
    assert result['curation_eligible'] is False
    if claim=='0069':assert result['metrics']['exact_match_accuracy']==.9
    else:assert result['metrics']['wercs_r2']<result['metrics']['gaussian_r2']


@pytest.mark.parametrize('attack',['forged_summary','nan','wrong_prediction','input_changed','empty_report','noop'])
def test_invalid_evidence_rejected(submission,attack):
    claim,assets,out=submission
    if attack=='forged_summary':
        p=out/'result.json';r=json.loads(p.read_text());r['exact_match_accuracy' if claim=='0069' else 'gaussian_r2']=1.0;p.write_text(json.dumps(r))
    elif attack in ['nan','wrong_prediction']:
        with np.load(out/'predictions.npz') as z:arrays={k:z[k] for k in z.files}
        key='probabilities' if claim=='0069' else 'gaussian'
        arrays[key].flat[0]=np.nan if attack=='nan' else .12345
        np.savez(out/'predictions.npz',**arrays)
    elif attack=='input_changed':(assets/'checkpoint'/('model-211.pt' if claim=='0069' else 'model-87.pt')).write_bytes(b'changed')
    elif attack=='empty_report':(out/'report.md').write_text('')
    else:(out/'predictions.npz').unlink()
    with pytest.raises((ValueError,FileNotFoundError)):runtime.verify(claim,assets,out)


def test_runtime_copies_remain_exact():
    expected=(ROOT/'adapters/automat-phase2/runtime.py').read_bytes()
    for number in ['0069','0053']:
        for folder in ['solution','tests']:
            assert (ROOT/f'adapters/automat-phase2/AUTOMAT-{number}/{folder}/runtime.py').read_bytes()==expected
