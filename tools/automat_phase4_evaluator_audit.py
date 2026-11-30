"""Independent post-terminal NumPy audit. Never consume a live/partial matrix.

Run with isolated NumPy2.4.2. Source scientific AST is unchanged; plotting and
printing statements are excluded. This does not execute training or inference.
"""
from __future__ import annotations
import argparse
import ast
import hashlib
import json
import math
import os
from pathlib import Path
import tempfile

AUTHOR_SHA = 'ab8d54118f3cbff7845dfabcd516ac9187b0556d0ec05e55b0087929edaec02a'
LABELS = ('training_last_minibatch', 'validation_full_fold', 'test_full_fixed_set')
RTOL, ATOL = 1e-12, 1e-15


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def compare(left, right):
    if not math.isclose(float(left), float(right), rel_tol=RTOL, abs_tol=ATOL):
        raise ValueError(f'Numerical parity failed: {left!r} vs {right!r}')
    return abs(float(left) - float(right))


def independent(rows):
    means = [[math.fsum(row[s::3]) / 10 for s in range(3)] for row in rows]
    epoch = min(range(len(rows)), key=lambda i: means[i][1])
    metrics = {}
    for s, label in enumerate(LABELS):
        values = rows[epoch][s::3]
        mean = means[epoch][s]
        roots = [math.sqrt(v) for v in values]
        rootmean = math.fsum(roots) / 10
        metrics[label] = dict(mse_mean=mean,
            mse_population_sd=math.sqrt(math.fsum((v-mean)**2 for v in values)/10),
            mean_fold_sqrt_mse=rootmean,
            population_sd_fold_sqrt_mse=math.sqrt(math.fsum((v-rootmean)**2 for v in roots)/10),
            sqrt_mean_mse=math.sqrt(mean))
    return epoch, metrics


def author_scientific_ast(notebook):
    if sha(notebook) != AUTHOR_SHA:
        raise ValueError('Recovered author evaluator hash differs from frozen source')
    source = '\n'.join(''.join(c['source']) for c in json.loads(Path(notebook).read_text())['cells'] if c['cell_type']=='code')
    nodes = []
    for node in ast.parse(source).body:
        if isinstance(node, ast.Import):
            if any(alias.name == 'numpy' for alias in node.names):
                nodes.append(node)
        elif isinstance(node, (ast.Assign, ast.For)):
            # Only the original computational prefix; stop at first plotting call.
            nodes.append(node)
        elif isinstance(node, ast.Expr) and isinstance(node.value, ast.Call):
            break
    tree = ast.fix_missing_locations(ast.Module(body=nodes, type_ignores=[]))
    return tree, hashlib.sha256(ast.dump(tree, include_attributes=False).encode()).hexdigest()


def audit(accuracy, notebook, primary=None, stored_independent=None):
    import numpy as np
    accuracy = Path(accuracy).resolve()
    before = sha(accuracy)
    matrix = np.load(accuracy, allow_pickle=False)
    if matrix.shape != (1500, 30) or matrix.dtype != np.dtype('float64'):
        raise ValueError('Expected complete (1500,30) float64 source matrix')
    if not np.isfinite(matrix).all() or (matrix < 0).any():
        raise ValueError('Nonfinite or negative loss matrix')
    tree, ast_sha = author_scientific_ast(notebook)
    namespace = {}
    previous = Path.cwd()
    with tempfile.TemporaryDirectory(prefix='automat-evaluator-audit-') as temp:
        (Path(temp)/'CNN_Accuracy.npy').symlink_to(accuracy)
        try:
            os.chdir(temp)
            exec(compile(tree, 'frozen-author-Eval-scientific-prefix', 'exec'), namespace)
        finally:
            os.chdir(previous)
    epoch = int(np.argmin(namespace['A'][:,2]))
    native = {'best_epoch_zero_based':epoch,
              'Avg':[float(v) for v in namespace['A'][epoch,1:4]],
              'SD':[float(v) for v in namespace['C'][epoch,1:4]]}
    other_epoch, metrics = independent(matrix.tolist())
    if epoch != other_epoch:
        raise ValueError('Author/independent selected epoch disagreement')
    differences = []
    for s,label in enumerate(LABELS):
        for key, field in [('Avg','mse_mean'),('SD','mse_population_sd')]:
            differences.append({'quantity':key+'/'+label,
                'absolute_difference':compare(native[key][s], metrics[label][field])})
    primary_status = 'not_supplied'
    if primary is not None:
        if primary.get('original_rmse_claim_status') != 'HOLD' or primary.get('formal_curation_eligible') is not False:
            raise ValueError('Stored primary receipt violates scientific HOLD boundary')
        saved = primary['primary_author_numpy']
        if saved['best_epoch_zero_based'] != epoch:
            raise ValueError('Stored primary selected epoch mismatch')
        for key in ('Avg','SD'):
            for a,b in zip(native[key],saved[key],strict=True): compare(a,b)
        primary_status='all_six_scalars_and_epoch_verified'
    independent_status = 'not_supplied'
    if stored_independent is not None:
        if stored_independent.get('accuracy_sha256') != before:
            raise ValueError('Stored independent matrix hash mismatch')
        if stored_independent['best_epoch_zero_based'] != epoch:
            raise ValueError('Stored independent selected epoch mismatch')
        for label in LABELS:
            for key,value in metrics[label].items(): compare(value,stored_independent['metrics'][label][key])
        independent_status='mse_and_all_sqrt_statistics_verified'
    if sha(accuracy) != before:
        raise ValueError('Input matrix changed during audit')
    checks = {}
    for label,target,actual in [('canonical_mean','0.00044',format(native['Avg'][0],'.5f')),
                                ('canonical_sd','0.000054',format(native['SD'][0],'.6f')),
                                ('paper_sd','0.0000536',format(native['SD'][0],'.7f'))]:
        checks[label]={'target':target,'observed':actual,'display_matches':target==actual}
    if primary is not None and checks != primary['primary_display_diagnostics']:
        raise ValueError('Stored primary displayed-precision diagnostics differ')
    return {'schema_version':1,'status':'evaluated_frozen_complete_matrix',
        'numpy_version':np.__version__,'accuracy_sha256':before,'matrix_shape':list(matrix.shape),
        'author_notebook_sha256':sha(notebook),'scientific_ast_sha256':ast_sha,
        'execution_scope':'Exact recovered-author scientific AST prefix; plotting/printing excluded; no training/inference',
        'primary_author_numpy':native,'independent_statistics':metrics,'six_scalar_parity':differences,
        'numeric_only_tolerance':{'rtol':RTOL,'atol':ATOL},
        'stored_primary_receipt':primary_status,'stored_independent_receipt':independent_status,
        'new_secondary_display_diagnostics':checks,
        'sqrt_boundary':'Training is final train-mode minibatch only; mean fold sqrt differs from sqrt mean; neither is pooled validation RMSE',
        'original_rmse_claim_status':'HOLD','formal_curation_eligible':False}


def audit_collection(collection, notebook, submission):
    collection=Path(collection)
    submission=Path(submission)
    if not collection.exists():
        return {'schema_version':1,'status':'PENDING','reason':'Atomic terminal collection not present; no result inferred',
                'original_rmse_claim_status':'HOLD','formal_curation_eligible':False}
    paths={name:collection/name for name in ['collect-receipt.json','contract.json','final-receipt.json',
        'training-state.json','terminal-followup-receipt.json','terminal-accounting.txt',
        'analysis/primary-author-metrics.json','analysis/independent-metrics.json','outputs/CNN_Accuracy.npy']}
    collected=json.loads(paths['collect-receipt.json'].read_text())
    terminal=json.loads(paths['final-receipt.json'].read_text())
    contract=json.loads(paths['contract.json'].read_text())
    submitted=json.loads(submission.read_text())
    contract_sha=sha(paths['contract.json'])
    if not (submitted['contract_sha256']==terminal['contract_sha256']==contract_sha):
        raise ValueError('Submission/terminal/contract hash mismatch')
    if collected['remote_root']!=submitted['remote_root'] or contract['remote_run_root']!=submitted['remote_root']:
        raise ValueError('Collection root not bound to submission')
    for name,digest in collected['files'].items():
        rel=Path(name)
        if rel.is_absolute() or '..' in rel.parts: raise ValueError('Unsafe collection receipt path')
        if sha(collection/rel)!=digest: raise ValueError('Collected file hash mismatch: '+name)
    if terminal.get('original_rmse_claim_status')!='HOLD' or terminal.get('formal_curation_eligible') is not False:
        raise ValueError('Terminal receipt violates original scientific HOLD')
    follow=json.loads(paths['terminal-followup-receipt.json'].read_text())
    if follow['final_receipt_sha256']!=sha(paths['final-receipt.json']) or follow['artifact_rehash_passed'] is not True:
        raise ValueError('Terminal followup binding invalid')
    if str(follow['followup_job_id'])!=str(submitted['terminal_job_id']):
        raise ValueError('Terminal followup job differs from submission')
    if str(follow['source_job_id'])!=str(submitted['source_job_id']):
        raise ValueError('Source job differs from submission')
    if follow['accounting_sha256']!=sha(paths['terminal-accounting.txt']):
        raise ValueError('Accounting receipt binding invalid')
    if terminal['state']!='source_complete_author_parity_verified':
        return {'schema_version':1,'status':'terminal_not_eligible_for_successful_matrix_replay',
            'source_terminal_state':terminal['state'],'original_rmse_claim_status':'HOLD',
            'formal_curation_eligible':False,'scientific_failure_imputed':False,
            'submission_sha256':sha(submission),'terminal_receipt_sha256':sha(paths['final-receipt.json'])}
    required=set(paths)-{'collect-receipt.json','final-receipt.json'}
    if not required <= collected['files'].keys(): raise ValueError('Successful collection missing promised artifact bindings')
    state=json.loads(paths['training-state.json'].read_text())
    if state!=terminal['training_state'] or str(state['slurm_job_id'])!=str(submitted['source_job_id']):
        raise ValueError('Training state/job identity mismatch')
    if state['contract_sha256']!=contract_sha or state['driver_sha256']!=contract['driver_sha256']:
        raise ValueError('Training state provenance mismatch')
    if contract['author_eval_sha256']!=AUTHOR_SHA or sha(notebook)!=AUTHOR_SHA:
        raise ValueError('Author source does not match frozen contract')
    if terminal['outputs']['CNN_Accuracy.npy']['sha256']!=sha(paths['outputs/CNN_Accuracy.npy']):
        raise ValueError('Matrix differs from frozen terminal receipt')
    for field,alias in [('primary_metrics_path','analysis/primary-author-metrics.json'),
                        ('independent_metrics_path','analysis/independent-metrics.json')]:
        relative=Path(terminal[field])
        if relative.parts[0]!='analysis' or '..' in relative.parts: raise ValueError('Unsafe metric path')
        entry=terminal['analysis'][Path(*relative.parts[1:]).as_posix()]
        if entry['sha256']!=sha(paths[alias]): raise ValueError('Metric terminal inventory mismatch')
    primary=json.loads(paths['analysis/primary-author-metrics.json'].read_text())
    independent_saved=json.loads(paths['analysis/independent-metrics.json'].read_text())
    if primary.get('contract_sha256')!=contract_sha or independent_saved.get('contract_sha256')!=contract_sha:
        raise ValueError('Metric receipts not bound to frozen contract')
    result=audit(paths['outputs/CNN_Accuracy.npy'],notebook,primary,independent_saved)
    result['submission_job_ids']={key:submitted[key] for key in ('source_job_id','terminal_job_id')}
    result['input_receipt_sha256']={name:sha(path) for name,path in paths.items()}
    result['submission_sha256']=sha(submission)
    result['contract_sha256']=contract_sha
    result['boundary']='Numerical/evaluator audit only; not independent verification of all training epochs/checkpoints or scientific RMSE acceptance'
    return result


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--collection-dir',type=Path,required=True)
    p.add_argument('--author-notebook',type=Path,required=True)
    p.add_argument('--submission',type=Path,required=True)
    p.add_argument('--output-dir',type=Path,required=True)
    a=p.parse_args()
    if a.output_dir.exists(): raise ValueError('Refusing to overwrite audit evidence directory')
    import numpy as np
    if np.__version__!='2.4.2': raise ValueError('Use isolated frozen NumPy2.4.2')
    result=audit_collection(a.collection_dir,a.author_notebook,a.submission)
    a.output_dir.mkdir(parents=True,exist_ok=False)
    output=a.output_dir/'evaluator-audit.json'
    result['validator_sha256']=sha(Path(__file__))
    output.write_text(json.dumps(result,indent=2,sort_keys=True)+'\n')
    print(json.dumps({'status':result['status'],'output':str(output)}))

if __name__=='__main__': main()
