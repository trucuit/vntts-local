#!/usr/bin/env bash
set -euo pipefail

PROJECT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
ENGINE_DIR="$PROJECT_DIR/engines/melotts-vietnamese"
TEXT_FILE="$PROJECT_DIR/demo_voices/lab/common_male_demo.txt"
OUT_FILE="$PROJECT_DIR/demo_voices/lab/melotts-vietnamese-male.wav"
BLOCKER_FILE="$PROJECT_DIR/voice_projects/melotts-vietnamese/BLOCKER.md"
MODEL_DIR="$ENGINE_DIR/pretrain"
CONFIG_FILE="$MODEL_DIR/config.json"
CKPT_FILE="$MODEL_DIR/G_463000.pth"
CONFIG_URL="https://huggingface.co/nmcuong/MeloTTS-Vietnamese/resolve/main/pretrain/config.json"
CKPT_URL="https://huggingface.co/nmcuong/MeloTTS-Vietnamese/resolve/main/pretrain/G_463000.pth"

mkdir -p "$MODEL_DIR" "$(dirname "$OUT_FILE")" "$(dirname "$BLOCKER_FILE")"

write_blocker() {
  local reason="$1"
  REASON="$reason" PROJECT_DIR="$PROJECT_DIR" CONFIG_FILE="$CONFIG_FILE" TEXT_FILE="$TEXT_FILE" python3 - <<'PY'
import json
import os
from pathlib import Path

blocker_path = Path(os.environ["PROJECT_DIR"]) / "voice_projects/melotts-vietnamese/BLOCKER.md"
config_path = Path(os.environ["CONFIG_FILE"])
text_path = Path(os.environ["TEXT_FILE"])
reason = os.environ["REASON"]

speakers = []
if config_path.exists():
    try:
        config = json.loads(config_path.read_text(encoding="utf-8"))
        speakers = list(config.get("data", {}).get("spk2id", {}).keys())
    except Exception as exc:
        speakers = [f"could not parse config: {exc}"]

blocker_path.write_text(
    "\n".join(
        [
            "# MeloTTS Vietnamese blocker",
            "",
            f"Reason: {reason}",
            "",
            f"Input text: `{text_path}`",
            f"Model config: `{config_path}`",
            f"Detected speakers: {speakers if speakers else 'none'}",
            "",
            "This worker is scoped to male Vietnamese voice demos. The available MeloTTS Vietnamese checkpoint does not expose a clearly male speaker id, so no `melotts-*.wav` was generated.",
            "",
        ]
    ),
    encoding="utf-8",
)
print(blocker_path)
PY
}

if [[ ! -f "$TEXT_FILE" ]]; then
  write_blocker "missing shared demo text file"
  exit 2
fi

if [[ ! -f "$CONFIG_FILE" ]]; then
  CONFIG_URL="$CONFIG_URL" CONFIG_FILE="$CONFIG_FILE" python3 - <<'PY'
import os
import urllib.request

urllib.request.urlretrieve(os.environ["CONFIG_URL"], os.environ["CONFIG_FILE"])
PY
fi

MALE_SPEAKER="$(
  CONFIG_FILE="$CONFIG_FILE" python3 - <<'PY'
import json
import os
import re

config = json.loads(open(os.environ["CONFIG_FILE"], encoding="utf-8").read())
speaker_ids = config.get("data", {}).get("spk2id", {})
male_tokens = {"male", "man", "nam", "boy"}

for name in speaker_ids:
    tokens = [token for token in re.split(r"[^a-z0-9]+", name.lower()) if token]
    if any(token in male_tokens for token in tokens):
        print(name)
        break
PY
)"

if [[ -z "$MALE_SPEAKER" ]]; then
  write_blocker "no clearly male speaker id in MeloTTS Vietnamese checkpoint config"
  exit 2
fi

if [[ ! -x "$ENGINE_DIR/.venv/bin/python" ]]; then
  python3.11 -m venv "$ENGINE_DIR/.venv"
fi

"$ENGINE_DIR/.venv/bin/python" -m pip install --upgrade pip
"$ENGINE_DIR/.venv/bin/python" -m pip install -e "$ENGINE_DIR"
"$ENGINE_DIR/.venv/bin/python" -m unidic download || true

if [[ ! -f "$CKPT_FILE" ]]; then
  CKPT_URL="$CKPT_URL" CKPT_FILE="$CKPT_FILE" "$ENGINE_DIR/.venv/bin/python" - <<'PY'
import os
import urllib.request

urllib.request.urlretrieve(os.environ["CKPT_URL"], os.environ["CKPT_FILE"])
PY
fi

PROJECT_DIR="$PROJECT_DIR" ENGINE_DIR="$ENGINE_DIR" TEXT_FILE="$TEXT_FILE" OUT_FILE="$OUT_FILE" CONFIG_FILE="$CONFIG_FILE" CKPT_FILE="$CKPT_FILE" MALE_SPEAKER="$MALE_SPEAKER" "$ENGINE_DIR/.venv/bin/python" - <<'PY'
import os
from pathlib import Path

from melo.api import TTS

text = Path(os.environ["TEXT_FILE"]).read_text(encoding="utf-8").strip()
model = TTS(
    language="VI",
    device="cpu",
    config_path=os.environ["CONFIG_FILE"],
    ckpt_path=os.environ["CKPT_FILE"],
)
speaker_ids = model.hps.data.spk2id
speaker = os.environ["MALE_SPEAKER"]
model.tts_to_file(text, speaker_ids[speaker], os.environ["OUT_FILE"], speed=1.0, quiet=True)
print(os.environ["OUT_FILE"])
PY
