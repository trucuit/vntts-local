#!/usr/bin/env bash
set -euo pipefail

PROJECT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
ENGINE_DIR="$PROJECT_DIR/engines/Kani-TTS-Vie"
OUT_DIR="$PROJECT_DIR/demo_voices/lab"

cd "$ENGINE_DIR"

export PROJECT_DIR

"$ENGINE_DIR/.venv/bin/python" - <<'PY'
import os
from pathlib import Path
import soundfile as sf

from kani_vie.tts_core import Config, KaniModel, NemoAudioPlayer
from utils.normalize_text import VietnameseTTSNormalizer

project_dir = Path(os.environ["PROJECT_DIR"])
text = (project_dir / "demo_voices/lab/common_male_demo.txt").read_text(encoding="utf-8").strip()
out_dir = project_dir / "demo_voices/lab"

normalizer = VietnameseTTSNormalizer()
prompt = normalizer.normalize(text)

config = Config()
player = NemoAudioPlayer(config)
kani = KaniModel(config, player)

for speaker_id, filename in {
    "nam-mien-bac": "kani-khoa-nam-bac.wav",
    "nam-mien-nam": "kani-hung-nam-nam.wav",
}.items():
    audio, _ = kani.run_model(prompt, speaker_id=speaker_id)
    sf.write(out_dir / filename, audio, 22050)
    print(out_dir / filename)
PY
