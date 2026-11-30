#!/bin/bash -l
#SBATCH --job-name=automat-0005-indep-audit-v1
#SBATCH --account=pclancy3_dualx
#SBATCH --partition=med
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=2
#SBATCH --mem=4G
#SBATCH --time=00:10:00
#SBATCH --no-requeue
#SBATCH --signal=B:TERM@30
#SBATCH --comment=accept_cost
#SBATCH --chdir=/home/jhu/ycao73/scratch_pclancy3/yi/automat-harbor/20261130-0005-independent-audit-v1
#SBATCH --output=/home/jhu/ycao73/scratch_pclancy3/yi/automat-harbor/20261130-0005-independent-audit-v1/audit_%j.stdout
#SBATCH --error=/home/jhu/ycao73/scratch_pclancy3/yi/automat-harbor/20261130-0005-independent-audit-v1/audit_%j.stderr
set -euo pipefail
AUDITROOT=/home/jhu/ycao73/scratch_pclancy3/yi/automat-harbor/20261130-0005-independent-audit-v1
cd "$AUDITROOT"
export PYTHONDONTWRITEBYTECODE=1
export OMP_NUM_THREADS=1
export MKL_NUM_THREADS=1
export OPENBLAS_NUM_THREADS=1
export MPLCONFIGDIR="$AUDITROOT/matplotlib-cache"
export TMPDIR="$AUDITROOT/tmp"
mkdir -p "$TMPDIR"
module purge
module load gcc/9.3.0
module load pytorch/2.10.0-b200-py3.11
unset PYTHONPATH
python "$AUDITROOT/checkpoint-report-audit.py" --contract "$AUDITROOT/checkpoint-report-contract.json" --output-root "$AUDITROOT/result"
