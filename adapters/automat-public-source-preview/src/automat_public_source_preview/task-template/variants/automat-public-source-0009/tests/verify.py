"""Independently replay the published equation and scalar scientific criterion.

No submitted executable is run. Numerical evidence alone cannot prove how a
solver obtained it; original LLM holistic-judge parity remains unmeasured.
"""
import argparse
import ast
import csv
import hashlib
import json
import math
from pathlib import Path
import struct

# Ascending column order and fsum differ from the released scalar-loop reference.
WEIGHTS = (3.50,-19.64,4.65,-11.25,1.64,7.60,-31.96,-1.38,-60.86,5.02,
           -16.77,-28.65,23.32,-1.97,-5.36,-15.91,0,0,0,0,15.03,-36.26,
           0,-1.16,0,0,-16.43,0,0,0,0,0,0,0,-3.66)


def load(path):
    blob=path.read_bytes()
    if blob[:8]!=b'\x93NUMPY\x01\x00': raise ValueError('Not NPYv1')
    n=int.from_bytes(blob[8:10],'little');meta=ast.literal_eval(blob[10:10+n].decode('latin1'))
    if meta['descr']!='<f8': raise ValueError('Not float64')
    numbers=[v[0] for v in struct.iter_unpack('<d',blob[10+n:])]
    shape=meta['shape']
    if math.prod(shape)!=len(numbers) or not all(math.isfinite(v) for v in numbers): raise ValueError('Invalid array')
    if len(shape)==2:
        nr,nc=shape
        rows=[[numbers[j*nr+i] if meta['fortran_order'] else numbers[i*nc+j] for j in range(nc)] for i in range(nr)]
    else: rows=[[v] for v in numbers]
    return rows,hashlib.sha256(blob).hexdigest()


def verify(data, submission):
    rows,xhash=load(data/'xlo_test.npy');labels,yhash=load(data/'ylo_test1.npy')
    if len(rows)!=len(labels) or not rows or any(len(r)!=35 for r in rows) or any(len(y)!=1 or y[0] not in (0,1) for y in labels):
        raise ValueError('Invalid dimensions or labels')
    truth=[int(y[0]) for y in labels]
    expected=[60.90+math.fsum(w*x for w,x in zip(WEIGHTS,r)) for r in rows]
    pred=[int(s>=0) for s in expected]
    with (submission/'predictions.csv').open(newline='') as f:
        reader=csv.DictReader(f)
        if reader.fieldnames!=['row_id','decision_score','prediction']: raise ValueError('Invalid prediction columns')
        actual=list(reader)
    if len(actual)!=len(rows): raise ValueError('Incomplete predictions')
    for i,(item,score,p) in enumerate(zip(actual,expected,pred)):
        value=float(item['decision_score'])
        if item['row_id']!=str(i) or item['prediction']!=str(p) or not math.isfinite(value) or not math.isclose(value,score,rel_tol=1e-9,abs_tol=1e-10):
            raise ValueError(f'Invalid prediction or equation score at row {i}')
    tp=sum(p==1 and t==1 for p,t in zip(pred,truth));fp=sum(p==1 and t==0 for p,t in zip(pred,truth))
    fn=sum(p==0 and t==1 for p,t in zip(pred,truth));tn=sum(p==0 and t==0 for p,t in zip(pred,truth))
    f1=2*tp/(2*tp+fp+fn)
    result=json.loads((submission/'result.json').read_text())
    fields=dict(schema_version=1,claim_id='AUTOMAT-PUBLIC-SOURCE-0009',row_count=len(rows),x_sha256=xhash,y_sha256=yhash,
                tp=tp,fp=fp,fn=fn,tn=tn,reported_precision_f1=f'{f1:.2f}',decision_rule='F>=0',source='arXiv:2410.14614v2 Eq.1')
    for key,value in fields.items():
        if result.get(key)!=value: raise ValueError(f'Invalid {key}')
    value=result.get('class1_f1')
    if not isinstance(value,(int,float)) or not math.isfinite(value) or not math.isclose(value,f1,rel_tol=1e-12,abs_tol=1e-12):
        raise ValueError('Invalid class1_f1')
    model=json.loads((submission/'model.json').read_text())
    if model.get('intercept')!=60.90 or model.get('coefficients')!={str(i):w for i,w in enumerate(WEIGHTS) if w}:
        raise ValueError('Model differs from paper equation')
    if not (submission/'analysis.py').read_text().strip() or not (submission/'report.md').read_text().strip(): raise ValueError('Missing method artifacts')
    if f'{f1:.2f}'!='0.72': raise ValueError('Scientific claim not matched at reported precision')
    return dict(status='pass',reward_semantics='released_equation_test_set_reproduction',
                curation_eligible=False,scientific_claim_verdict='numerical_criterion_met',
                scientific_criterion='class1_f1_rounded_to_two_decimals_equals_0.72',
                class1_f1=f1,tp=tp,fp=fp,fn=fn,tn=tn,row_count=len(rows),
                minimum_absolute_margin=min(map(abs,expected)),original_llm_judge_parity='unmeasured',
                x_sha256=xhash,y_sha256=yhash)


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--data',type=Path,required=True);p.add_argument('--submission',type=Path,required=True);p.add_argument('--report',type=Path,required=True)
    a=p.parse_args()
    try: report=verify(a.data,a.submission)
    except Exception as exc:
        a.report.parent.mkdir(parents=True,exist_ok=True);a.report.write_text(json.dumps(dict(status='fail',error=str(exc),curation_eligible=False,scientific_claim_verdict='not_met'),indent=2)+'\n');raise SystemExit(1)
    a.report.parent.mkdir(parents=True,exist_ok=True);a.report.write_text(json.dumps(report,indent=2)+'\n')
