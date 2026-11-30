"""Equation replay must reject plausible scalar answers and label-copying."""
import importlib.util
import json
from pathlib import Path
import struct

import pytest

ROOT=Path(__file__).resolve().parents[1]/'adapters'/'automat-0009-verifier'


def module(name,path):
    spec=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m


SOLVER=module('automat0009_solver',ROOT/'solution/analyze.py')
VERIFIER=module('automat0009_verifier',ROOT/'tests/verify.py')


def npy(path,rows,fortran=False):
    nr,nc=len(rows),len(rows[0]);header=repr(dict(descr='<f8',fortran_order=fortran,shape=(nr,nc)))
    header=(header+' '*((64-(10+len(header)+1)%64)%64)+'\n').encode()
    values=[rows[i][j] for j in range(nc) for i in range(nr)] if fortran else [v for row in rows for v in row]
    path.write_bytes(b'\x93NUMPY\x01\x00'+len(header).to_bytes(2,'little')+header+struct.pack('<'+'d'*len(values),*values))


@pytest.fixture
def submission(tmp_path):
    data=tmp_path/'data';data.mkdir()
    positive=[0.0]*35;negative=[0.0]*35;negative[6]=negative[8]=1.0
    rows=[positive]*25+[negative]*25
    labels=[[1.0]]*18+[[0.0]]*7+[[1.0]]*7+[[0.0]]*18
    npy(data/'xlo_test.npy',rows,fortran=True);npy(data/'ylo_test1.npy',labels)
    out=tmp_path/'output';SOLVER.analyze(data,out);(out/'analysis.py').write_text('method artifact')
    return data,out


def test_known_confusion_counts_and_claim_precision(submission):
    result=VERIFIER.verify(*submission)
    assert (result['tp'],result['fp'],result['fn'],result['tn'])==(18,7,7,18)
    assert result['class1_f1']==pytest.approx(.72)
    assert result['original_llm_judge_parity']=='unmeasured'
    assert result['curation_eligible'] is False
    assert result['scientific_claim_verdict']=='numerical_criterion_met'


@pytest.mark.parametrize('field,value',[('class1_f1',float('nan')),('class1_f1',float('inf')),('tp',999),('x_sha256','forged'),('reported_precision_f1','0.71')])
def test_forged_summary_rejected(submission,field,value):
    data,out=submission;p=out/'result.json';d=json.loads(p.read_text());d[field]=value;p.write_text(json.dumps(d))
    with pytest.raises(ValueError): VERIFIER.verify(data,out)


@pytest.mark.parametrize('attack',['score','prediction','truncate','model','report'])
def test_incorrect_evidence_rejected(submission,attack):
    data,out=submission
    if attack in ('score','prediction','truncate'):
        p=out/'predictions.csv';lines=p.read_text().splitlines()
        if attack=='truncate': lines.pop()
        else:
            cells=lines[1].split(',');cells[1 if attack=='score' else 2]='0';lines[1]=','.join(cells)
        p.write_text('\n'.join(lines)+'\n')
    elif attack=='model': (out/'model.json').write_text('{"intercept":60.9,"coefficients":{}}')
    else: (out/'report.md').write_text('')
    with pytest.raises(ValueError): VERIFIER.verify(data,out)


def test_c_order_matches_fortran(submission,tmp_path):
    data,out=submission;rows,_=VERIFIER.load(data/'xlo_test.npy');npy(tmp_path/'c.npy',rows)
    assert VERIFIER.load(tmp_path/'c.npy')[0]==rows


def test_noop_rejected(tmp_path):
    with pytest.raises(FileNotFoundError): VERIFIER.verify(tmp_path,tmp_path)
