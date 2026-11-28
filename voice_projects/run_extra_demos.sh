#!/usr/bin/env bash
set -euo pipefail

PROJECT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
TEXT_FILE="$PROJECT_DIR/demo_voices/lab/common_male_demo_2.txt"
OUT_DIR="$PROJECT_DIR/demo_voices/lab"

cd "$PROJECT_DIR"

echo "==> VieNeu"
./run.sh txt "$TEXT_FILE" "$OUT_DIR/vieneu-custom-binh-2.wav" male-binh

echo "==> Kani TTS Vie"
ENGINE_DIR="$PROJECT_DIR/engines/Kani-TTS-Vie"
PROJECT_DIR="$PROJECT_DIR" TEXT_FILE="$TEXT_FILE" OUT_DIR="$OUT_DIR" PYTHONPATH="$ENGINE_DIR" "$ENGINE_DIR/.venv/bin/python" - <<'PY'
import os
from pathlib import Path

import soundfile as sf

from kani_vie.tts_core import Config, KaniModel, NemoAudioPlayer
from utils.normalize_text import VietnameseTTSNormalizer

project_dir = Path(os.environ["PROJECT_DIR"])
text_file = Path(os.environ["TEXT_FILE"])
out_dir = Path(os.environ["OUT_DIR"])

prompt = VietnameseTTSNormalizer().normalize(text_file.read_text(encoding="utf-8").strip())

config = Config()
player = NemoAudioPlayer(config)
kani = KaniModel(config, player)

for speaker_id, filename in {
    "nam-mien-bac": "kani-khoa-nam-bac-2.wav",
    "nam-mien-nam": "kani-hung-nam-nam-2.wav",
}.items():
    audio, _ = kani.run_model(prompt, speaker_id=speaker_id)
    output = out_dir / filename
    sf.write(output, audio, 22050)
    print(output)
PY

echo "==> F5-TTS MLX"
F5_PROJECT="$PROJECT_DIR/voice_projects/f5-tts-mlx"
F5_VENV="$F5_PROJECT/.venv"
F5_OUT="$OUT_DIR/f5-tts-mlx-male-demo-2.wav"

if [[ ! -x "$F5_VENV/bin/python" ]]; then
  uv venv --python 3.11 "$F5_VENV"
fi

uv pip install --python "$F5_VENV/bin/python" "f5-tts-mlx==0.2.6"

DEMO_TEXT="$(tr '\n' ' ' < "$TEXT_FILE")"
"$F5_VENV/bin/python" -m f5_tts_mlx.generate \
  --text "$DEMO_TEXT" \
  --q 4 \
  --output "$F5_OUT"

echo "$F5_OUT"

echo
echo "Extra demo files:"
find "$OUT_DIR" -maxdepth 1 -type f -name '*-2.wav' -print | sort
