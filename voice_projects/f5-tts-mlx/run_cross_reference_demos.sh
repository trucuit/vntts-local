#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
PROJECT_DIR="$ROOT_DIR/voice_projects/f5-tts-mlx"
VENV_DIR="$PROJECT_DIR/.venv"
REF_DIR="$PROJECT_DIR/reference"
OUT_DIR="$ROOT_DIR/demo_voices/lab"

TARGET_TEXT="$(tr '\n' ' ' < "$ROOT_DIR/demo_voices/lab/common_male_demo.txt")"
REF_TEXT="$(tr '\n' ' ' < "$ROOT_DIR/demo_voices/lab/common_male_demo_2.txt")"

mkdir -p "$REF_DIR"
uv pip install --python "$VENV_DIR/bin/python" "f5-tts-mlx==0.2.6"

ffmpeg -y -loglevel error -i "$OUT_DIR/kani-khoa-nam-bac-2.wav" -ar 24000 -ac 1 "$REF_DIR/kani-khoa-demo2-24k.wav"
ffmpeg -y -loglevel error -i "$OUT_DIR/kani-hung-nam-nam-2.wav" -ar 24000 -ac 1 "$REF_DIR/kani-hung-demo2-24k.wav"

run_one() {
  local ref_audio="$1"
  local output="$2"

  "$VENV_DIR/bin/python" -m f5_tts_mlx.generate \
    --text "$TARGET_TEXT" \
    --ref-audio "$ref_audio" \
    --ref-text "$REF_TEXT" \
    --q 4 \
    --seed 123 \
    --output "$output"

  echo "$output"
}

run_one "$REF_DIR/kani-khoa-demo2-24k.wav" "$OUT_DIR/f5-ref-kani-khoa-cross.wav"
run_one "$REF_DIR/kani-hung-demo2-24k.wav" "$OUT_DIR/f5-ref-kani-hung-cross.wav"
