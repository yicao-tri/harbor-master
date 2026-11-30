#!/bin/bash -l
#SBATCH --job-name=automat-0005-terminal-v1
#SBATCH --account=pclancy3_dualx
#SBATCH --partition=med
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=1
#SBATCH --mem=4G
#SBATCH --time=00:10:00
#SBATCH --no-requeue
#SBATCH --comment=accept_cost
#SBATCH --chdir=/home/jhu/ycao73/scratch_pclancy3/yi/automat-harbor/20261130-0005-code-mse-v1
#SBATCH --output=/home/jhu/ycao73/scratch_pclancy3/yi/automat-harbor/20261130-0005-code-mse-v1/finalize_%j.stdout
#SBATCH --error=/home/jhu/ycao73/scratch_pclancy3/yi/automat-harbor/20261130-0005-code-mse-v1/finalize_%j.stderr
set -euo pipefail
RUNROOT=/home/jhu/ycao73/scratch_pclancy3/yi/automat-harbor/20261130-0005-code-mse-v1
PILOTROOT=/home/jhu/ycao73/scratch_pclancy3/yi/automat-harbor/20261129-0005-longrun-v1
SOURCE_JOB_ID=$1
module purge
module load gcc/9.3.0
module load pytorch/2.10.0-b200-py3.11
export PYTHONPATH="$PILOTROOT/packages"
export MPLBACKEND=Agg
export MPLCONFIGDIR="$RUNROOT/matplotlib-cache"
export PYTHONDONTWRITEBYTECODE=1
export OMP_NUM_THREADS=1
export MKL_NUM_THREADS=1
export OPENBLAS_NUM_THREADS=1
python "$RUNROOT/code/automat_phase3_longrun.py" followup --run-root "$RUNROOT" --job-id "$SOURCE_JOB_ID"
