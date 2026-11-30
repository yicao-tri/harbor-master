#!/bin/bash
set -euo pipefail
mkdir -p /logs/verifier
printf '0\n' > /logs/verifier/reward.txt
python /tests/verify.py --data /tests/reference --submission /app/output --report /logs/verifier/verification.json
printf '1\n' > /logs/verifier/reward.txt
