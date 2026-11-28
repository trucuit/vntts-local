from __future__ import annotations

import argparse
import contextlib
import os
import sys
from importlib.resources import files
from pathlib import Path


VOICE_ALIASES = {
    "male": "Bình (nam miền Bắc)",
    "default": None,
    "vieneu": None,
    "natural-male": "Bình (nam miền Bắc)",
    "male-natural": "Bình (nam miền Bắc)",
    "male-binh": "Bình (nam miền Bắc)",
    "binh": "Bình (nam miền Bắc)",
    "binh-bac": "Bình (nam miền Bắc)",
    "nam-bac-binh": "Bình (nam miền Bắc)",
    "xuan-vinh": "Xuân Vĩnh (Nam - Miền Nam)",
    "xuan_vinh": "Xuân Vĩnh (Nam - Miền Nam)",
    "male-nam": "Xuân Vĩnh (Nam - Miền Nam)",
    "nam-mien-nam": "Xuân Vĩnh (Nam - Miền Nam)",
    "pham-tuyen": "Phạm Tuyên (Nam - Miền Bắc)",
    "pham_tuyen": "Phạm Tuyên (Nam - Miền Bắc)",
    "male-bac": "Phạm Tuyên (Nam - Miền Bắc)",
    "nam-mien-bac": "Phạm Tuyên (Nam - Miền Bắc)",
}

SAMPLE_VOICE_FILES = {
    "Bình (nam miền Bắc)": "Bình (nam miền Bắc).wav",
}


def load_text(path: str) -> str:
    return Path(path).read_text(encoding="utf-8").strip()


@contextlib.contextmanager
def quiet_native_stderr():
    if os.environ.get("VIENEU_VERBOSE"):
        yield
        return

    sys.stderr.flush()
    old_stderr = os.dup(2)
    try:
        with open(os.devnull, "w", encoding="utf-8") as devnull:
            os.dup2(devnull.fileno(), 2)
            yield
    finally:
        sys.stderr.flush()
        os.dup2(old_stderr, 2)
        os.close(old_stderr)


def build_engine():
    with quiet_native_stderr():
        from vieneu import Vieneu

        return Vieneu()


def select_voice(tts, voice: str):
    normalized = voice.strip().lower()
    if normalized == "":
        return None
    if normalized in VOICE_ALIASES:
        alias_value = VOICE_ALIASES[normalized]
        if alias_value is None:
            return None
        normalized = alias_value.lower()

    for sample_id, filename in SAMPLE_VOICE_FILES.items():
        if normalized == sample_id.lower():
            sample_path = files("vieneu").joinpath("assets", "samples", filename)
            return tts.encode_reference(str(sample_path))

    for desc, voice_id in tts.list_preset_voices():
        if normalized.lower() in {str(voice_id).lower(), str(desc).lower()}:
            return tts.get_preset_voice(voice_id)

    available_ids = list(SAMPLE_VOICE_FILES) + [str(voice_id) for _, voice_id in tts.list_preset_voices()]
    available = ", ".join(available_ids)
    raise ValueError(f"VieNeu voice not found: {voice}. Available preset IDs: {available}")


def list_voices() -> int:
    tts = build_engine()
    try:
        print("male -> Bình (nam miền Bắc)")
        print("natural-male -> Bình (nam miền Bắc)")
        print("male-binh -> Bình (nam miền Bắc)")
        print("binh -> Bình (nam miền Bắc)")
        print("male-nam -> Xuân Vĩnh (Nam - Miền Nam)")
        print("xuan-vinh -> Xuân Vĩnh (Nam - Miền Nam)")
        print("male-bac -> Phạm Tuyên (Nam - Miền Bắc)")
        print("pham-tuyen -> Phạm Tuyên (Nam - Miền Bắc)")
        for sample_id in SAMPLE_VOICE_FILES:
            print(f"{sample_id}\tlocal sample voice")
        for desc, voice_id in tts.list_preset_voices():
            print(f"{voice_id}\t{desc}")
    finally:
        close = getattr(tts, "close", None)
        if callable(close):
            close()
    return 0


def synthesize(text_file: str, output: str, voice: str) -> int:
    text = load_text(text_file)
    tts = build_engine()
    try:
        voice_data = select_voice(tts, voice)
        if voice_data is None:
            audio = tts.infer(text=text, show_progress=False)
        else:
            audio = tts.infer(text=text, voice=voice_data, show_progress=False)

        output_path = Path(output)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        tts.save(audio, str(output_path))
        print(output_path.resolve())
    finally:
        close = getattr(tts, "close", None)
        if callable(close):
            close()
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="vieneu-runner")
    subparsers = parser.add_subparsers(dest="command", required=True)

    subparsers.add_parser("voices", help="List VieNeu preset voices.")

    speak = subparsers.add_parser("speak", help="Synthesize speech with VieNeu.")
    speak.add_argument("--text-file", required=True)
    speak.add_argument("--output", required=True)
    speak.add_argument("--voice", default="male")

    args = parser.parse_args(argv)
    try:
        if args.command == "voices":
            return list_voices()
        if args.command == "speak":
            return synthesize(args.text_file, args.output, args.voice)
    except Exception as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1

    parser.error(f"Unknown command: {args.command}")
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
