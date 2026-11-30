#!/bin/bash
set -euo pipefail
mkdir -p /logs/verifier
printf '0\n' > /logs/verifier/reward.txt
python /tests/runtime.py verify --claim-id 0053 --assets /tests/reference/assets --output /app/output --report /logs/verifier/verification.json
printf '1\n' > /logs/verifier/reward.txt
