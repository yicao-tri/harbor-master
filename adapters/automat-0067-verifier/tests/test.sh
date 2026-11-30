#!/bin/bash
set -euo pipefail
mkdir -p /logs/verifier
printf '0\n' > /logs/verifier/reward.txt
python /tests/verify.py --source /tests/reference/W-32.dat --submission /app/output --report /logs/verifier/verification.json
printf '1\n' > /logs/verifier/reward.txt
