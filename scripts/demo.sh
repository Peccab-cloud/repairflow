#!/usr/bin/env bash

set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

echo "======================================"
echo "        REPAIRFLOW DEMONSTRATION"
echo "======================================"

echo
echo "[1/4] Checking REPAIRFLOW..."
repairflow hello

echo
echo "[2/4] Running the intentionally failing sample test..."
(
    cd demo/sample_repo
    python -m pytest -q || true
)

echo
echo "[3/4] Diagnosing and investigating the failure..."
echo "[4/4] Proposing and verifying a repair..."

repairflow analyze \
    demo/sample_failure.log \
    --repo demo/sample_repo \
    --propose-patch \
    --verify-patch

echo
echo "======================================"
echo " DEMONSTRATION COMPLETED"
echo " Original source remains unchanged."
echo "======================================"
