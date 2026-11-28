#!/usr/bin/env bash
set -euo pipefail

PROJECT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
cd "$PROJECT_DIR"

./run.sh txt \
  demo_voices/lab/common_male_demo.txt \
  demo_voices/lab/vieneu-custom-binh.wav \
  male-binh
