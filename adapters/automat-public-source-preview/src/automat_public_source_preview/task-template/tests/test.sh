#!/bin/bash
set -euo pipefail
mkdir -p /logs/verifier
printf '0\n' > /logs/verifier/reward.txt
python /tests/verify_sources.py /tests/source-manifest.json /app/agent_view
python /tests/verify.py --data /app/agent_view/assets/input_data --submission /app/output --report /logs/verifier/verification.json
printf '1\n' > /logs/verifier/reward.txt
