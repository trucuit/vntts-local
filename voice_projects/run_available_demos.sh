#!/usr/bin/env bash
set -euo pipefail

PROJECT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$PROJECT_DIR"

for script in \
  voice_projects/vieneu-custom/run_demo.sh \
  voice_projects/kani-tts-vie/run_demo.sh \
  voice_projects/gwen-tts/run_demo.sh \
  voice_projects/f5-tts-mlx/run_demo.sh \
  voice_projects/melotts-vietnamese/run_demo.sh
do
  if [[ -x "$script" ]]; then
    echo "==> $script"
    "$script" || echo "WARN: failed: $script"
  else
    echo "SKIP: missing or not executable: $script"
  fi
done

echo
echo "Demo files:"
find demo_voices/lab -maxdepth 1 -type f -name '*.wav' -print | sort
