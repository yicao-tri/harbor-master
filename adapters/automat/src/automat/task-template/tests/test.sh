#!/bin/sh
set -eu
mkdir -p /logs/verifier
printf '0\n' > /logs/verifier/reward.txt
printf '%s\n' '{"status":"evaluation_unavailable","failure_class":"benchmark_incomplete","scientific_success":null,"reason":"Upstream AutoMat uses a holistic LLM evaluator; no validated deterministic evaluator is installed. Exclude this trial from scientific scoring."}' > /logs/verifier/evaluation-status.json
printf '%s\n' 'EvaluationUnavailable: no validated scientific evaluator; this is not an agent failure.' >&2
exit 2
