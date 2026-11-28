#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
PROJECT_DIR="$ROOT_DIR/voice_projects/f5-tts-mlx"
TEXT_FILE="${1:-$ROOT_DIR/demo_voices/lab/common_male_demo_2.txt}"
OUT_DIR="$ROOT_DIR/demo_voices/lab"
VENV_DIR="$PROJECT_DIR/.venv"
REF_DIR="$PROJECT_DIR/reference"

if [[ ! -x "$VENV_DIR/bin/python" ]]; then
  uv venv --python 3.11 "$VENV_DIR"
fi

uv pip install --python "$VENV_DIR/bin/python" "f5-tts-mlx==0.2.6"

mkdir -p "$REF_DIR"
ffmpeg -y -loglevel error -i "$ROOT_DIR/engines/Kani-TTS-Vie/test/audio-nam-mien-bac.wav" -ar 24000 -ac 1 "$REF_DIR/kani-nam-bac-24k.wav"
ffmpeg -y -loglevel error -i "$ROOT_DIR/engines/Kani-TTS-Vie/test/audio-nam-mien-nam.wav" -ar 24000 -ac 1 "$REF_DIR/kani-nam-nam-24k.wav"

DEMO_TEXT="$(tr '\n' ' ' < "$TEXT_FILE")"
REF_TEXT="Hôm qua tôi thức dậy từ sáng sớm lúc 6 giờ, sau khi ăn sáng xong thì mở máy tính ra kiểm tra thư điện tử và trả lời một số tin nhắn quan trọng từ nhóm làm việc."

run_one() {
  local ref_audio="$1"
  local output="$2"

  "$VENV_DIR/bin/python" -m f5_tts_mlx.generate \
    --text "$DEMO_TEXT" \
    --ref-audio "$ref_audio" \
    --ref-text "$REF_TEXT" \
    --q 4 \
    --seed 42 \
    --output "$output"

  echo "$output"
}

run_one "$REF_DIR/kani-nam-bac-24k.wav" "$OUT_DIR/f5-ref-kani-nam-bac.wav"
run_one "$REF_DIR/kani-nam-nam-24k.wav" "$OUT_DIR/f5-ref-kani-nam-nam.wav"
