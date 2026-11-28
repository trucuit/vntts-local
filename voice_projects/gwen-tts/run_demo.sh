#!/usr/bin/env bash
set -euo pipefail

PROJECT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
LAB_DIR="$PROJECT_DIR/voice_projects/gwen-tts"
VENV_DIR="$LAB_DIR/.venv"
OUT_DIR="$PROJECT_DIR/demo_voices/lab"
OUT_FILE="$OUT_DIR/gwen-binh-clone.wav"
BLOCKER_FILE="$LAB_DIR/BLOCKER.md"

cd "$PROJECT_DIR"
mkdir -p "$OUT_DIR"

if [[ ! -x "$VENV_DIR/bin/python" ]]; then
  uv venv --python 3.12 "$VENV_DIR"
fi

INSTALL_LOG="$LAB_DIR/install.log"
if ! uv pip install --python "$VENV_DIR/bin/python" -U qwen-tts soundfile accelerate >"$INSTALL_LOG" 2>&1; then
  {
    echo "# Gwen-TTS blocker"
    echo
    echo "- Stage: dependency install"
    echo "- Python: $("$VENV_DIR/bin/python" --version 2>&1)"
    echo "- Install log: \`$INSTALL_LOG\`"
    echo
    echo "## Error"
    echo
    echo '```text'
    tail -n 80 "$INSTALL_LOG"
    echo '```'
  } > "$BLOCKER_FILE"
  cat "$BLOCKER_FILE" >&2
  exit 1
fi

export PROJECT_DIR OUT_FILE BLOCKER_FILE

set +e
"$VENV_DIR/bin/python" - <<'PY'
from __future__ import annotations

import os
import platform
import shutil
import signal
import subprocess
import sys
import traceback
from datetime import datetime
from pathlib import Path

PROJECT_DIR = Path(os.environ["PROJECT_DIR"])
OUT_FILE = Path(os.environ["OUT_FILE"])
BLOCKER_FILE = Path(os.environ["BLOCKER_FILE"])

MODEL_ID = "g-group-ai-lab/gwen-tts-0.6B"
TEXT_FILE = PROJECT_DIR / "demo_voices/lab/common_male_demo.txt"
REF_AUDIO = PROJECT_DIR / "demo_voices/male-natural-binh.wav"
REF_TEXT_FILE = PROJECT_DIR / "demo_voices/male_natural_demo.txt"
ATTEMPT_ERRORS: list[str] = []


class GenerationTimeout(RuntimeError):
    pass


def _timeout_handler(signum, frame):
    raise GenerationTimeout("Gwen-TTS CPU generation timed out")


def write_blocker(exc: BaseException) -> None:
    import torch

    lines = [
        "# Gwen-TTS blocker",
        "",
        f"- Time: {datetime.now().isoformat(timespec='seconds')}",
        f"- Python: {sys.version.split()[0]} ({sys.executable})",
        f"- Platform: {platform.platform()}",
        f"- Torch: {getattr(torch, '__version__', 'unknown')}",
        f"- CUDA available: {torch.cuda.is_available()}",
        f"- MPS available: {torch.backends.mps.is_available() if hasattr(torch.backends, 'mps') else False}",
        f"- Model: `{MODEL_ID}`",
        f"- Output target: `{OUT_FILE}`",
        "",
        "## Error",
        "",
        "```text",
        "".join(traceback.format_exception(type(exc), exc, exc.__traceback__)).strip(),
        "```",
        "",
        "## Attempts",
        "",
        "```text",
        "\n\n".join(ATTEMPT_ERRORS) if ATTEMPT_ERRORS else "No attempt details captured.",
        "```",
        "",
        "## Next step",
        "",
        "Thu lai tren may co CUDA, hoac doi sang backend Qwen3-TTS/Gwen ho tro MPS/MLX neu co.",
        "",
    ]
    BLOCKER_FILE.write_text("\n".join(lines), encoding="utf-8")


try:
    import soundfile as sf
    import torch
    from qwen_tts import Qwen3TTSModel

    text = TEXT_FILE.read_text(encoding="utf-8").strip()
    ref_text = REF_TEXT_FILE.read_text(encoding="utf-8").strip()

    generation_config = dict(
        temperature=0.3,
        top_k=20,
        top_p=0.9,
        max_new_tokens=4096,
        repetition_penalty=2.0,
        subtalker_do_sample=True,
        subtalker_temperature=0.1,
        subtalker_top_k=20,
        subtalker_top_p=1.0,
    )

    attempts = []
    if torch.cuda.is_available():
        attempts.append(("cuda:0", torch.bfloat16, "sdpa"))
    if hasattr(torch.backends, "mps") and torch.backends.mps.is_available():
        attempts.append(("mps", torch.float16, "sdpa"))
    attempts.append(("cpu", torch.float32, "eager"))

    last_exc: BaseException | None = None
    for device_map, dtype, attn_implementation in attempts:
        try:
            print(f"Trying Gwen-TTS on {device_map} ({dtype}, {attn_implementation})", flush=True)
            model = Qwen3TTSModel.from_pretrained(
                MODEL_ID,
                device_map=device_map,
                dtype=dtype,
                attn_implementation=attn_implementation,
            )
            if device_map == "cpu":
                timeout_seconds = int(os.environ.get("GWEN_CPU_TIMEOUT_SECONDS", "360"))
                signal.signal(signal.SIGALRM, _timeout_handler)
                signal.alarm(timeout_seconds)
            try:
                wavs, sr = model.generate_voice_clone(
                    text=text,
                    language="Vietnamese",
                    ref_audio=str(REF_AUDIO),
                    ref_text=ref_text,
                    **generation_config,
                )
            finally:
                if device_map == "cpu":
                    signal.alarm(0)
            break
        except BaseException as attempt_exc:
            last_exc = attempt_exc
            ATTEMPT_ERRORS.append(
                f"Attempt {device_map} ({dtype}, {attn_implementation}) failed:\n"
                + "".join(traceback.format_exception_only(type(attempt_exc), attempt_exc)).strip()
            )
            print(ATTEMPT_ERRORS[-1], file=sys.stderr, flush=True)
            try:
                del model
            except NameError:
                pass
            if device_map == "cuda:0":
                torch.cuda.empty_cache()
            elif device_map == "mps" and hasattr(torch.mps, "empty_cache"):
                torch.mps.empty_cache()
    else:
        assert last_exc is not None
        raise last_exc

    sf.write(OUT_FILE, wavs[0], sr)

    if OUT_FILE.exists() and OUT_FILE.stat().st_size > 0:
        BLOCKER_FILE.unlink(missing_ok=True)
        print(OUT_FILE)
    else:
        raise RuntimeError(f"Output was not created or is empty: {OUT_FILE}")
except BaseException as exc:
    try:
        write_blocker(exc)
    except BaseException:
        print(traceback.format_exc(), file=sys.stderr)
    print(f"Gwen-TTS demo failed; blocker written to {BLOCKER_FILE}", file=sys.stderr)
    raise
PY
status=$?
set -e

if [[ $status -ne 0 ]]; then
  exit "$status"
fi

if command -v afinfo >/dev/null 2>&1; then
  afinfo "$OUT_FILE" | sed -n '1,12p'
fi
