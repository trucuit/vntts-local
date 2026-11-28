#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
PROJECT_DIR="$ROOT_DIR/voice_projects/f5-tts-mlx"
TEXT_FILE="$ROOT_DIR/demo_voices/lab/common_male_demo.txt"
OUT_FILE="${1:-$ROOT_DIR/demo_voices/lab/f5-tts-mlx-male-demo.wav}"
VENV_DIR="$PROJECT_DIR/.venv"

if [[ "$(uname -m)" != "arm64" ]]; then
  echo "F5-TTS MLX requires Apple Silicon (arm64), current arch: $(uname -m)" >&2
  exit 2
fi

if ! command -v uv >/dev/null 2>&1; then
  echo "uv is required but was not found in PATH" >&2
  exit 2
fi

if [[ ! -f "$TEXT_FILE" ]]; then
  echo "Missing demo text: $TEXT_FILE" >&2
  exit 2
fi

mkdir -p "$(dirname "$OUT_FILE")" "$PROJECT_DIR"

if [[ ! -x "$VENV_DIR/bin/python" ]]; then
  uv venv --python 3.11 "$VENV_DIR"
fi

uv pip install --python "$VENV_DIR/bin/python" --upgrade pip
uv pip install --python "$VENV_DIR/bin/python" "f5-tts-mlx==0.2.6"

DEMO_TEXT="$(tr '\n' ' ' < "$TEXT_FILE")"

"$VENV_DIR/bin/python" -m f5_tts_mlx.generate \
  --text "$DEMO_TEXT" \
  --q 4 \
  --output "$OUT_FILE"

if [[ ! -s "$OUT_FILE" ]]; then
  echo "Generation finished but output WAV is missing or empty: $OUT_FILE" >&2
  exit 1
fi

echo "$OUT_FILE"
