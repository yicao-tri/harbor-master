"""Prospective 24-hour original-schedule controller; blocked by metric conflict.

The supplied claim calls the statistic RMSE, but recovered author Eval.ipynb
averages MSE values without a square root. This controller never silently fixes
that discrepancy or treats a successful training job as scientific acceptance.
"""
import argparse
import ast
import hashlib
import json
import math
from pathlib import Path
import struct


def require_admission(contract):
    if contract.get('admission_state') != 'admitted':
        raise ValueError('Full run HOLD: '+contract.get('hold_reason','scientific_admission_missing'))
    resolution=contract.get('metric_resolution',{})
    if resolution.get('status')!='resolved' or not resolution.get('decision_record'):
        raise ValueError('Full run needs a traceable scientific metric resolution')
    if resolution.get('scope') not in ('explicit_code_reported_mse_variant','author_clarified_original_claim'):
        raise ValueError('Unrecognized or silently altered scientific scope')


def load_accuracy(path, epochs=1500, folds=10):
    blob=path.read_bytes()
    if blob[:8]!=b'\x93NUMPY\x01\x00':raise ValueError('Expected NPYv1')
    size=int.from_bytes(blob[8:10],'little')
    if size>4096:raise ValueError('Unexpected NPY header size')
    header=ast.literal_eval(blob[10:10+size].decode('latin1'))
    if header.get('descr')!='<f8' or header.get('shape')!=(epochs,3*folds):
        raise ValueError('Incomplete training accuracy shape/dtype')
    values=[v[0] for v in struct.iter_unpack('<d',blob[10+size:])]
    if len(values)!=epochs*3*folds or not all(math.isfinite(v) and v>=0 for v in values):
        raise ValueError('Incomplete or invalid full-schedule loss values')
    return [[values[j*epochs+i] if header['fortran_order'] else values[i*3*folds+j]
             for j in range(3*folds)] for i in range(epochs)]


def author_eval_metrics(rows, folds=10):
    if not rows or any(len(row)!=3*folds for row in rows):raise ValueError('Invalid loss matrix')
    means=[[math.fsum(row[split::3])/folds for split in range(3)] for row in rows]
    index=min(range(len(rows)),key=lambda i:means[i][1])
    standard_deviations=[math.sqrt(math.fsum((v-means[index][split])**2 for v in rows[index][split::3])/folds)
                         for split in range(3)]
    return {'best_epoch_zero_based':index,'author_Avg':means[index],'author_SD':standard_deviations,
            'author_metric_quantity':'MSE; training entry is last minibatch MSE',
            'claimed_metric_label':'RMSE','metric_definition_conflict':True,
            'square_root_of_author_training_mean_mse':math.sqrt(means[index][0]),
            'square_root_interpretation':'Diagnostic transform only, not the absent full-training-set RMSE',
            'scientific_claim_verdict':'unresolved_metric_definition'}


def array_header(path):
    with path.open('rb') as stream:
        prefix=stream.read(10)
        if prefix[:8]!=b'\x93NUMPY\x01\x00':raise ValueError('Expected NPYv1 array')
        size=int.from_bytes(prefix[8:10],'little')
        if size>4096:raise ValueError('Unexpected NPY header')
        header=ast.literal_eval(stream.read(size).decode('latin1'))
    return header,10+size


def validate_post_array(path, shape):
    header,offset=array_header(path)
    if header.get('shape')!=shape or header.get('descr')!='<f4':raise ValueError('Incomplete post-analysis array shape/dtype')
    if path.stat().st_size!=offset+math.prod(shape)*4:raise ValueError('Truncated post-analysis data')
    nonzero=False
    with path.open('rb') as stream:
        stream.seek(offset)
        for block in iter(lambda:stream.read(1024*1024),b''):
            for value, in struct.iter_unpack('<f',block):
                if not math.isfinite(value):raise ValueError('Non-finite post-analysis output')
                nonzero=nonzero or value!=0
    if not nonzero:raise ValueError('Unpopulated post-analysis output')


def completion_gate(run):
    required=['CNN_Accuracy.npy','Post_analysis_train.npy','Post_analysis_test.npy']
    for name in required:
        if not (run/'outputs'/name).is_file():raise ValueError('Incomplete full-schedule artifacts: '+name)
    training_header,_=array_header(run/'source/agent_view/assets/input_data/xlo.npy')
    test_header,_=array_header(run/'source/agent_view/assets/input_data/xlo_test.npy')
    validate_post_array(run/'outputs/Post_analysis_train.npy',(10,training_header['shape'][0],16))
    validate_post_array(run/'outputs/Post_analysis_test.npy',(10,test_header['shape'][0],16))
    metrics=author_eval_metrics(load_accuracy(run/'outputs/CNN_Accuracy.npy'))
    return {'source_training_completion':'full_accuracy_matrix_1500_epochs_x_10_folds',
            'required_output_sha256':{name:hashlib.sha256((run/'outputs'/name).read_bytes()).hexdigest() for name in required},
            'metrics':metrics,'scientific_acceptance':False}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('action',choices=['preflight','metrics'])
    p.add_argument('--contract',type=Path)
    p.add_argument('--run-root',type=Path)
    p.add_argument('--output',type=Path)
    a=p.parse_args()
    if a.action=='preflight':
        if a.contract is None:p.error('--contract required')
        require_admission(json.loads(a.contract.read_text()))
        print('Scientific metric admission passed; source/runtime/resource checks still required')
    else:
        if a.run_root is None or a.output is None:p.error('--run-root and --output required')
        if a.output.exists():raise ValueError('Refusing to overwrite a historical result')
        a.output.write_text(json.dumps(completion_gate(a.run_root),indent=2)+'\n')


if __name__=='__main__':main()
