#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
PROJECT_DIR="$ROOT_DIR/voice_projects/f5-tts-mlx"
VENV_DIR="$PROJECT_DIR/.venv"
OUT_DIR="$ROOT_DIR/demo_voices/lab"
REF_DIR="$ROOT_DIR/demo_voices/real_ref"
TARGET_TEXT_FILE="${1:-$ROOT_DIR/demo_voices/lab/common_male_demo_2.txt}"

for name in ref-real-90 ref-real-240 ref-real-600; do
  if [[ ! -f "$REF_DIR/$name.wav" || ! -f "$REF_DIR/$name.txt" ]]; then
    echo "Missing local reference audio or transcript: $REF_DIR/$name" >&2
    exit 1
  fi
done

TARGET_TEXT="$(tr '\n' ' ' < "$TARGET_TEXT_FILE")"

if [[ ! -x "$VENV_DIR/bin/python" ]]; then
  uv venv --python 3.11 "$VENV_DIR"
fi

uv pip install --python "$VENV_DIR/bin/python" "f5-tts-mlx==0.2.6"

run_one() {
  local name="$1"
  local ref_audio="$REF_DIR/${name}.wav"
  local ref_text_file="$REF_DIR/${name}.txt"
  local output="$OUT_DIR/f5-real-${name#ref-real-}.wav"

  "$VENV_DIR/bin/python" -m f5_tts_mlx.generate \
    --text "$TARGET_TEXT" \
    --ref-audio "$ref_audio" \
    --ref-text "$(tr '\n' ' ' < "$ref_text_file")" \
    --q 4 \
    --seed 2026 \
    --output "$output"

  echo "$output"
}

run_one ref-real-90
run_one ref-real-240
run_one ref-real-600

if [[ -f "$REF_DIR/ref-real-300.wav" ]]; then
  run_one ref-real-300
fi
if [[ -f "$REF_DIR/ref-real-671.wav" ]]; then
  run_one ref-real-671
fi
if [[ -f "$REF_DIR/ref-real-982.wav" ]]; then
  run_one ref-real-982
fi
