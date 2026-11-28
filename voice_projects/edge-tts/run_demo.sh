#!/usr/bin/env bash
set -euo pipefail

PROJECT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
VENV_DIR="$PROJECT_DIR/voice_projects/edge-tts/.venv"
TEXT_FILE="${1:-$PROJECT_DIR/demo_voices/lab/common_male_demo_2.txt}"
OUT_DIR="$PROJECT_DIR/demo_voices/lab"
VOICE="${VOICE:-vi-VN-NamMinhNeural}"

if [[ ! -x "$VENV_DIR/bin/edge-tts" ]]; then
  uv venv --python 3.11 "$VENV_DIR"
  uv pip install --python "$VENV_DIR/bin/python" edge-tts
fi

mkdir -p "$OUT_DIR"

"$VENV_DIR/bin/edge-tts" \
  --file "$TEXT_FILE" \
  --voice "$VOICE" \
  --rate="+0%" \
  --pitch="+0Hz" \
  --write-media "$OUT_DIR/edge-namminh-natural.mp3"

"$VENV_DIR/bin/edge-tts" \
  --file "$TEXT_FILE" \
  --voice "$VOICE" \
  --rate="-8%" \
  --pitch="-2Hz" \
  --write-media "$OUT_DIR/edge-namminh-slower.mp3"

"$VENV_DIR/bin/edge-tts" \
  --file "$TEXT_FILE" \
  --voice "$VOICE" \
  --rate="-4%" \
  --pitch="+0Hz" \
  --write-media "$OUT_DIR/edge-namminh-balanced.mp3"

for file in "$OUT_DIR"/edge-namminh-*.mp3; do
  ffmpeg -y -loglevel error -i "$file" -ar 24000 -ac 1 "${file%.mp3}.wav"
  echo "${file%.mp3}.wav"
done
