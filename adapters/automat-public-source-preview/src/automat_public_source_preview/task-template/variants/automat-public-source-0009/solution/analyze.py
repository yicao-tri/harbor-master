"""Reproduce the published BCC equation on the canonical AutoMat test data."""
import argparse
import ast
import csv
import hashlib
import json
from pathlib import Path
import struct

COEFFICIENTS = {9:5.02,6:-31.96,34:-3.66,8:-60.86,3:-11.25,20:15.03,15:-15.91,
                14:-5.36,5:7.60,1:-19.64,21:-36.26,12:23.32,26:-16.43,4:1.64,
                11:-28.65,13:-1.97,10:-16.77,7:-1.38,2:4.65,23:-1.16,0:3.50}


def array(path):
    raw=path.read_bytes()
    if raw[:8] != b'\x93NUMPY\x01\x00':
        raise ValueError('Expected NumPy v1.0 array')
    length=struct.unpack('<H',raw[8:10])[0]
    meta=ast.literal_eval(raw[10:10+length].decode('latin1'))
    if meta['descr'] != '<f8':
        raise ValueError('Expected little endian float64')
    values=list(struct.unpack('<'+'d'*((len(raw)-10-length)//8),raw[10+length:]))
    if meta['fortran_order'] and len(meta['shape'])==2:
        n,m=meta['shape'];values=[values[j*n+i] for i in range(n) for j in range(m)]
    return values,meta['shape'],hashlib.sha256(raw).hexdigest()


def analyze(data, output):
    values,shape,xhash=array(data/'xlo_test.npy')
    truth,labelshape,yhash=array(data/'ylo_test1.npy')
    if len(shape)!=2 or shape[1]!=35 or len(truth)!=shape[0]:
        raise ValueError('Unexpected test-data dimensions')
    scores=[]
    for i in range(shape[0]):
        row=values[i*35:(i+1)*35]
        score=60.90
        for k,c in COEFFICIENTS.items():
            score+=c*row[k]
        scores.append(score)
    predictions=[int(s>=0) for s in scores]
    tp=sum(p==1 and t==1 for p,t in zip(predictions,truth))
    fp=sum(p==1 and t==0 for p,t in zip(predictions,truth))
    fn=sum(p==0 and t==1 for p,t in zip(predictions,truth))
    tn=sum(p==0 and t==0 for p,t in zip(predictions,truth))
    f1=2*tp/(2*tp+fp+fn)
    result=dict(schema_version=1,claim_id='AUTOMAT-PUBLIC-SOURCE-0009',row_count=shape[0],
                x_sha256=xhash,y_sha256=yhash,tp=tp,fp=fp,fn=fn,tn=tn,
                class1_f1=f1,reported_precision_f1=f'{f1:.2f}',
                decision_rule='F>=0',source='arXiv:2410.14614v2 Eq.1')
    output.mkdir(parents=True,exist_ok=True)
    with (output/'predictions.csv').open('w',newline='') as f:
        w=csv.writer(f);w.writerow(['row_id','decision_score','prediction'])
        w.writerows((i,s,p) for i,(s,p) in enumerate(zip(scores,predictions)))
    (output/'result.json').write_text(json.dumps(result,indent=2,allow_nan=False)+'\n')
    (output/'model.json').write_text(json.dumps(dict(intercept=60.90,coefficients=COEFFICIENTS),indent=2)+'\n')
    (output/'report.md').write_text(
        '# AutoMat0009 reproduction\n\nEvaluate Eq.1 of arXiv:2410.14614v2 on the provided normalized descriptors. '
        'Do not normalize these arrays a second time. Use the supplied descriptor column schema. '
        'The paper says F>0, while the released reference uses F>=0; no observed decision is exactly zero. '
        f'TP={tp}, FP={fp}, FN={fn}, TN={tn}. Class1 F1={f1:.15g}, which rounds to {f1:.2f}. '
        'This reproduces the released equation evaluation on the supplied test set, not model retraining, '
        'new CALPHAD calculations, independent label validation, full AutoMat judge parity, or general autonomous capability.\n')
    return result


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--data',type=Path,required=True);p.add_argument('--output',type=Path,required=True)
    a=p.parse_args();analyze(a.data,a.output)
