#!/usr/bin/env bash
set -euo pipefail

PROJECT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
TEXT_FILE="$PROJECT_DIR/demo_voices/lab/edge_demo_1m.txt"
OUT_FILE="$PROJECT_DIR/demo_voices/lab/edge-namminh-1m.wav"

"$PROJECT_DIR/run.sh" edge "$TEXT_FILE" "$OUT_FILE" -4% +0Hz
