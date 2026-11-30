#!/bin/bash -l
#SBATCH --job-name=automat-0005-code-mse-v1
#SBATCH --account=pclancy3_dualx
#SBATCH --partition=med
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=4
#SBATCH --mem=8G
#SBATCH --time=1-00:00:00
#SBATCH --no-requeue
#SBATCH --signal=B:TERM@300
#SBATCH --comment=accept_cost
#SBATCH --chdir=/home/jhu/ycao73/scratch_pclancy3/yi/automat-harbor/20261130-0005-code-mse-v1
#SBATCH --output=/home/jhu/ycao73/scratch_pclancy3/yi/automat-harbor/20261130-0005-code-mse-v1/slurm_%j.stdout
#SBATCH --error=/home/jhu/ycao73/scratch_pclancy3/yi/automat-harbor/20261130-0005-code-mse-v1/slurm_%j.stderr
set -euo pipefail
RUNROOT=/home/jhu/ycao73/scratch_pclancy3/yi/automat-harbor/20261130-0005-code-mse-v1
PILOTROOT=/home/jhu/ycao73/scratch_pclancy3/yi/automat-harbor/20261129-0005-longrun-v1
module purge
module load gcc/9.3.0
module load pytorch/2.10.0-b200-py3.11
export PYTHONPATH="$PILOTROOT/packages"
export MPLBACKEND=Agg
export MPLCONFIGDIR="$RUNROOT/matplotlib-cache"
export PYTHONDONTWRITEBYTECODE=1
export OMP_NUM_THREADS=4
export MKL_NUM_THREADS=4
export OPENBLAS_NUM_THREADS=4
cd "$RUNROOT"
worker_pid=''
finish() {
  code=$?
  trap - EXIT
  python code/automat_phase3_longrun.py finalize --run-root "$RUNROOT" --job-id "$SLURM_JOB_ID" || true
  exit "$code"
}
interrupt() {
  if [ -n "$worker_pid" ]; then kill -TERM "$worker_pid" 2>/dev/null || true; wait "$worker_pid" || true; fi
  exit 143
}
trap finish EXIT
trap interrupt TERM INT
python code/automat_phase3_longrun.py train --run-root "$RUNROOT" &
worker_pid=$!
wait "$worker_pid"
