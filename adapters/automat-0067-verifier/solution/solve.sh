#!/bin/bash
set -euo pipefail
mkdir -p /app/output
cp /solution/analyze.py /app/output/analysis.py
python /app/output/analysis.py --source /app/agent_view/assets/input_data/W-32.dat --output /app/output
