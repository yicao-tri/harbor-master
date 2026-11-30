#!/bin/bash -l
#SBATCH --job-name=automat-0005-recovery
#SBATCH --account=pclancy3_dualx
#SBATCH --partition=med
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=1
#SBATCH --mem=2G
#SBATCH --time=00:03:00
#SBATCH --comment=accept_cost
#SBATCH --output=/home/jhu/ycao73/scratch_pclancy3/yi/automat-harbor/20261129-0005-longrun-v1/recovery_%j.stdout
#SBATCH --error=/home/jhu/ycao73/scratch_pclancy3/yi/automat-harbor/20261129-0005-longrun-v1/recovery_%j.stderr
set -euo pipefail
RUNROOT=/home/jhu/ycao73/scratch_pclancy3/yi/automat-harbor/20261129-0005-longrun-v1
module purge
module load gcc/9.3.0
module load pytorch/2.10.0-b200-py3.11
export PYTHONPATH="$RUNROOT/packages"
export OMP_NUM_THREADS=1
export MKL_NUM_THREADS=1
export OPENBLAS_NUM_THREADS=1
export PYTHONDONTWRITEBYTECODE=1
python "$RUNROOT/recovery_check.py" --run-root "$RUNROOT"
