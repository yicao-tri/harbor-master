#!/bin/bash
set -euo pipefail
mkdir -p /logs/verifier
printf '0\n' > /logs/verifier/reward.txt
python /tests/verify_sources.py /tests/source-manifest.json /app/agent_view
python /tests/runtime.py verify --claim-id 0053 --assets /app/agent_view/assets --output /app/output --report /logs/verifier/verification.json
printf '1\n' > /logs/verifier/reward.txt
