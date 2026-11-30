"""Integrity checks for the native Slurm qualification; never admits curation."""
import argparse
import hashlib
import importlib.util
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[3]
HERE=Path(__file__).resolve().parent


def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()


def require(condition,message):
    if not condition:raise ValueError(message)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--require-private-readback',action='store_true')
    args=parser.parse_args()
    load=lambda name:json.loads((HERE/name).read_text())
    worker=load('worker-receipt.json');contract=load('contract.json');recovery=load('recovery-receipt.json');transfer=load('recovery-transfer-receipt.json')
    require(worker['state']=='budget_censored' and worker['source_exit_code']==-15,'Unexpected source terminal state')
    require(worker['input_integrity_after'] is True,'Input mutation')
    require(worker['contract_sha256']==sha(HERE/'contract.json'),'Contract changed')
    require(worker['worker_sha256']==sha(ROOT/'tools/automat_longrun.py')==contract['execution_wrapper_sha256'],'Executed worker changed')
    require(sha(HERE/'science.slurm')==contract['slurm_script_sha256'],'Allocation changed')
    require(recovery['source_worker_receipt_sha256']==sha(HERE/'worker-receipt.json'),'Recovery source differs')
    require(recovery['script_sha256']==sha(HERE/'recovery_check.py'),'Recovery producer differs')
    require(recovery['changed_parameter_tensors']>0 and recovery['latest_readable_epoch']>recovery['first_epoch'],'No actual learned-parameter update')
    require(transfer['all_checkpoint_bytes_match_terminal_recovery'] is True,'Recovery byte mismatch')
    if args.require_private_readback:
        path=Path(transfer['private_readback_root'])
        for name,digest in recovery['output_sha256'].items():require(sha(path/name)==digest,'Private checkpoint readback changed')
    public=load('public-source-byte-parity.json')
    require(public['all_four_byte_identical'] is True and len(public['files'])==4,'Public inputs not matched')
    require(all(row['matches_lfs_oid'] and row['matches_pinned_hf_input'] for row in public['files']),'Anonymous input mismatch')
    audit=load('source-evaluation-audit.json')
    require(audit['hf_training_function_ast_identical_to_author'] and audit['hf_reference_entrypoint_ast_identical_to_author_tail'],'Source method changed')
    future=load('full-run-contract.json')
    require(future['admission_state']=='HOLD' and future['launch_state']=='NOT_SUBMITTED' and future['hold_reason']=='metric_definition_conflict','Unresolved scientific gate bypassed')
    require(future['full_preflight_sha256']==sha(ROOT/'tools/automat_longrun_full.py'),'Full preflight source changed')
    require(future['slurm_script_sha256']==sha(HERE/'full-run.slurm'),'Full proposed allocation changed')
    spec=importlib.util.spec_from_file_location('full_preflight',ROOT/'tools/automat_longrun_full.py')
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    try:module.require_admission(future)
    except ValueError:pass
    else:raise ValueError('Held full run was admitted')
    result={'schema_version':1,'passed':True,'checks':['native actual-training watchdog and unchanged inputs','checkpoint learning/update/load and byte readback','anonymous four-file source byte parity','recovered source-method/evaluator identity','full-run scientific HOLD enforced'],'harbor_longrun_qualified':False,'scientific_claim_accepted':False}
    (HERE/'validation.json').write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps(result))


if __name__=='__main__':main()
