#!/usr/bin/env bash
# Offline tests for the assistant-review benchmark builder, runner, trace reader and scorer. No model calls.

set -euo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
PYTHONDONTWRITEBYTECODE=1 python3 -B "$REPO_ROOT/tools/evals/review-benchmark/test_review_benchmark.py"
