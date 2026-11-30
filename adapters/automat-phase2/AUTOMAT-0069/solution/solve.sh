#!/bin/bash
set -euo pipefail
mkdir -p /app/output
cp /solution/runtime.py /app/output/analysis.py
python /solution/runtime.py solve --claim-id 0069 --assets /app/agent_view/assets --output /app/output
