#!/bin/bash -l
#SBATCH --job-name=automat-0005-full-censored
#SBATCH --account=pclancy3_dualx
#SBATCH --partition=med
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=4
#SBATCH --mem=8G
#SBATCH --time=00:12:00
#SBATCH --comment=accept_cost
#SBATCH --output=/home/jhu/ycao73/scratch_pclancy3/yi/automat-harbor/20261129-0005-longrun-v1/science_%j.slurm.stdout
#SBATCH --error=/home/jhu/ycao73/scratch_pclancy3/yi/automat-harbor/20261129-0005-longrun-v1/science_%j.slurm.stderr
set -euo pipefail
RUNROOT=/home/jhu/ycao73/scratch_pclancy3/yi/automat-harbor/20261129-0005-longrun-v1
module purge
module load gcc/9.3.0
module load pytorch/2.10.0-b200-py3.11
export PYTHONPATH="$RUNROOT/packages"
export MPLBACKEND=Agg
export MPLCONFIGDIR="$RUNROOT/matplotlib-cache"
export PYTHONDONTWRITEBYTECODE=1
export OMP_NUM_THREADS=4
export MKL_NUM_THREADS=4
export OPENBLAS_NUM_THREADS=4
export VECLIB_MAXIMUM_THREADS=4
cd "$RUNROOT"
python automat_longrun.py worker --run-root "$RUNROOT" --seconds 600
