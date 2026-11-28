#!/usr/bin/env bash
set -euo pipefail

PROJECT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
VENV_DIR="$PROJECT_DIR/voice_projects/edge-tts/.venv"
TEXT_FILE="${1:-$PROJECT_DIR/demo_voices/lab/common_male_demo_2.txt}"
OUT_DIR="$PROJECT_DIR/demo_voices/lab/edge-more-voices"
RATE="${RATE:--4%}"
PITCH="${PITCH:-+0Hz}"

if [[ ! -x "$VENV_DIR/bin/edge-tts" ]]; then
  uv venv --python 3.11 "$VENV_DIR"
  uv pip install --python "$VENV_DIR/bin/python" edge-tts
fi

mkdir -p "$OUT_DIR"

voices=(
  "vi-VN-NamMinhNeural"
  "vi-VN-HoaiMyNeural"
  "en-US-AndrewMultilingualNeural"
  "en-US-BrianMultilingualNeural"
  "en-AU-WilliamMultilingualNeural"
  "fr-FR-RemyMultilingualNeural"
  "de-DE-FlorianMultilingualNeural"
  "it-IT-GiuseppeMultilingualNeural"
  "ko-KR-HyunsuMultilingualNeural"
)

for voice in "${voices[@]}"; do
  slug="$(echo "$voice" | tr '[:upper:]' '[:lower:]')"
  mp3="$OUT_DIR/${slug}.mp3"
  wav="$OUT_DIR/${slug}.wav"
  echo "==> $voice"
  "$VENV_DIR/bin/edge-tts" \
    --file "$TEXT_FILE" \
    --voice "$voice" \
    --rate="$RATE" \
    --pitch="$PITCH" \
    --write-media "$mp3"
  ffmpeg -y -loglevel error -i "$mp3" -ar 24000 -ac 1 "$wav"
  echo "$wav"
done
