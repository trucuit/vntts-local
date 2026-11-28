from __future__ import annotations

import argparse
import sys

from .core import (
    DEFAULT_ENGINE,
    DEFAULT_PITCH,
    DEFAULT_RATE,
    DEFAULT_VOICE,
    EDGE_VOICES,
    load_text_from_file,
    load_text_from_json,
    synthesize_speech,
)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="vieneu-local",
        description="Generate Vietnamese speech with Microsoft Edge neural TTS. Default voice: vi-VN-NamMinhNeural.",
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    voices = subparsers.add_parser("voices", help="List available Vietnamese Edge voices.")
    voices.set_defaults(command="voices")

    speak = subparsers.add_parser("speak", help="Convert Vietnamese text to a WAV file.")
    speak.add_argument("text", nargs="?", help="Vietnamese text to synthesize.")
    speak.add_argument("-o", "--output", help="Output WAV path. Defaults to outputs/speech-*.wav.")
    speak.add_argument("--text-file", help="Read text from a TXT file.")
    speak.add_argument("--json-file", help="Read text from a JSON file.")
    speak.add_argument("--json-key", default="text", help="Dot path to text in JSON. Defaults to text.")
    speak.add_argument(
        "--engine",
        choices=["edge", "vieneu"],
        default=DEFAULT_ENGINE,
        help="TTS engine. Defaults to edge.",
    )
    speak.add_argument(
        "--voice",
        default=DEFAULT_VOICE,
        help="Voice name. Defaults to vi-VN-NamMinhNeural.",
    )
    speak.add_argument("--rate", default=DEFAULT_RATE, help="Edge speaking rate, for example -4%, +0%, +8%.")
    speak.add_argument("--pitch", default=DEFAULT_PITCH, help="Edge pitch, for example +0Hz, -2Hz, +5Hz.")

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.command == "voices":
        for item in EDGE_VOICES:
            suffix = " (default)" if item.get("default") else ""
            print(f"{item['voice']} - {item['gender']} - {item['locale']}{suffix}")
        return 0

    if args.command == "speak":
        try:
            if args.text_file:
                text = load_text_from_file(args.text_file)
            elif args.json_file:
                text = load_text_from_json(args.json_file, args.json_key)
            elif args.text:
                text = args.text
            else:
                parser.error("Provide text, --text-file, or --json-file.")

            result = synthesize_speech(
                text,
                output=args.output,
                voice=args.voice,
                engine=args.engine,
                rate=args.rate,
                pitch=args.pitch,
            )
        except Exception as exc:
            print(f"Error: {exc}", file=sys.stderr)
            return 1

        print(result.output_path)
        return 0

    parser.error(f"Unknown command: {args.command}")
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
