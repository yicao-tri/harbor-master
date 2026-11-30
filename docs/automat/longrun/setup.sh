#!/bin/bash -l
set -euo pipefail
RUNROOT=/home/jhu/ycao73/scratch_pclancy3/yi/automat-harbor/20261129-0005-longrun-v1
cd "$RUNROOT/source"
tar -xf -
module purge
module load gcc/9.3.0
module load pytorch/2.10.0-b200-py3.11
export PYTHONDONTWRITEBYTECODE=1
export PIP_NO_INPUT=1
# Future reproductions pin the pip cache to this campaign scratch root.
export PIP_CACHE_DIR="$RUNROOT/pip-cache"
python -m pip install --target "$RUNROOT/packages" --no-deps --retries 1 --timeout 45 scipy==1.15.3 scikit-learn==1.6.1 matplotlib==3.10.3 bayesian-optimization==1.4.3 colorama==0.4.6 contourpy==1.3.2 cycler==0.12.1 fonttools==4.58.4 kiwisolver==1.4.8 packaging==25.0 pillow==11.2.1 pyparsing==3.2.3 python-dateutil==2.9.0.post0 six==1.17.0 joblib==1.5.1 threadpoolctl==3.6.0
export PYTHONPATH="$RUNROOT/packages"
export MPLBACKEND=Agg
export MPLCONFIGDIR="$RUNROOT/matplotlib-cache"
export OMP_NUM_THREADS=1
export MKL_NUM_THREADS=1
export OPENBLAS_NUM_THREADS=1
python - <<'PY'
import torch,numpy,sklearn,matplotlib,bayes_opt,json,os,sys
from pathlib import Path
r=Path('/home/jhu/ycao73/scratch_pclancy3/yi/automat-harbor/20261129-0005-longrun-v1')
Path(r/'setup_receipt.json').write_text(json.dumps({'status':'environment_ready','slurm_job_id':os.environ['SLURM_JOB_ID'],'python':sys.version,'torch':torch.__version__,'numpy':numpy.__version__,'sklearn':sklearn.__version__,'matplotlib':matplotlib.__version__},indent=2)+'\n')
PY
