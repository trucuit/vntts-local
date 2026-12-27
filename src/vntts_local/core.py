from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import subprocess
import tempfile
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Optional
from uuid import uuid4


DEFAULT_OUTPUT_DIR = Path("outputs")
DEFAULT_ENGINE = "edge"
DEFAULT_VOICE = "vi-VN-NamMinhNeural"
DEFAULT_VIENEU_VOICE = "male"
DEFAULT_RATE = "-4%"
DEFAULT_PITCH = "+0Hz"
DEFAULT_CHUNK_CHARS = 1200
EDGE_VOICES = [
    {"voice": "vi-VN-NamMinhNeural", "gender": "Male", "locale": "vi-VN", "default": True},
    {"voice": "vi-VN-HoaiMyNeural", "gender": "Female", "locale": "vi-VN", "default": False},
]


@dataclass(frozen=True)
class SpeechResult:
    text: str
    output_path: Path


def validate_text(text: str) -> str:
    normalized = " ".join(text.strip().split())
    if not normalized:
        raise ValueError("Text is empty.")
    return normalized


def _extract_json_value(data: Any, key: str) -> Any:
    value = data
    for part in key.split("."):
        if isinstance(value, dict):
            if part not in value:
                raise KeyError(f"JSON key not found: {key}")
            value = value[part]
            continue

        if isinstance(value, list) and part.isdigit():
            index = int(part)
            try:
                value = value[index]
            except IndexError as exc:
                raise KeyError(f"JSON index out of range: {key}") from exc
            continue

        raise KeyError(f"Cannot resolve JSON key: {key}")
    return value


def _json_value_to_text(value: Any) -> str:
    if isinstance(value, str):
        return value
    if isinstance(value, (int, float)):
        return str(value)
    if isinstance(value, list):
        return " ".join(_json_value_to_text(item) for item in value)
    raise ValueError("JSON value must be a string, number, or list of strings/numbers.")


def load_text_from_json(json_file: str, json_key: str = "text") -> str:
    path = Path(json_file).expanduser()
    with path.open("r", encoding="utf-8") as file:
        data = json.load(file)

    value = _extract_json_value(data, json_key)
    return validate_text(_json_value_to_text(value))


def load_text_from_file(text_file: str) -> str:
    path = Path(text_file).expanduser()
    return validate_text(path.read_text(encoding="utf-8"))


def resolve_output_path(output: Optional[str], output_dir: Path = DEFAULT_OUTPUT_DIR) -> Path:
    if output:
        path = Path(output).expanduser()
    else:
        path = output_dir / f"speech-{uuid4().hex[:10]}.wav"

    if path.suffix.lower() != ".wav":
        path = path.with_suffix(".wav")
    return path


def _split_long_token(token: str, max_chars: int) -> list[str]:
    return [token[index : index + max_chars] for index in range(0, len(token), max_chars)]


def split_text_for_tts(text: str, max_chars: int = DEFAULT_CHUNK_CHARS) -> list[str]:
    clean_text = validate_text(text)
    if max_chars < 200:
        raise ValueError("max_chars must be at least 200.")
    if len(clean_text) <= max_chars:
        return [clean_text]

    sentences = re.split(r"(?<=[.!?。！？;:])\s+", clean_text)
    chunks: list[str] = []
    current = ""

    def flush_current() -> None:
        nonlocal current
        if current:
            chunks.append(current)
            current = ""

    for sentence in sentences:
        sentence = sentence.strip()
        if not sentence:
            continue

        if len(sentence) > max_chars:
            flush_current()
            words = sentence.split()
            word_chunk = ""
            for word in words:
                if len(word) > max_chars:
                    if word_chunk:
                        chunks.append(word_chunk)
                        word_chunk = ""
                    chunks.extend(_split_long_token(word, max_chars))
                    continue

                candidate = f"{word_chunk} {word}".strip()
                if len(candidate) <= max_chars:
                    word_chunk = candidate
                    continue
                if word_chunk:
                    chunks.append(word_chunk)
                word_chunk = word
            if word_chunk:
                chunks.append(word_chunk)
            continue

        candidate = f"{current} {sentence}".strip()
        if len(candidate) <= max_chars:
            current = candidate
            continue

        flush_current()
        current = sentence

    flush_current()
    return chunks


def validate_edge_prosody(rate: str, pitch: str) -> tuple[str, str]:
    if not re.fullmatch(r"[+-]\d+%", rate):
        raise ValueError("Edge rate must look like -4%, +0%, or +10%.")
    if not re.fullmatch(r"[+-]\d+Hz", pitch):
        raise ValueError("Edge pitch must look like +0Hz, -2Hz, or +5Hz.")
    return rate, pitch


def _sanitize_edge_chunk(text: str) -> str:
    """Sanitize punctuation for Edge-TTS while keeping English acronyms verbatim."""
    # Keep English acronyms/tech terms (BGM, DIY, ESLint, API, ...) in English rather
    # than translating them into Vietnamese words so neural Edge TTS reads them cleanly.
    clean_chunk = text.replace("…", ".")
    clean_chunk = clean_chunk.replace(":", ",")
    clean_chunk = clean_chunk.replace("*", "")
    clean_chunk = re.sub(r"_{3,}", "", clean_chunk)
    clean_chunk = re.sub(r"\.{2,}", ".", clean_chunk)
    clean_chunk = re.sub(r"[:;,\.…\s]+$", "", clean_chunk.strip())
    clean_chunk = re.sub(r"['’]”", "”", clean_chunk)
    if not clean_chunk.endswith((".", "!", "?", "”", '"', ")")):
        clean_chunk += "."
    return clean_chunk


def _resume_dir_name(output_path: Path, chunks: list[str], voice: str, rate: str, pitch: str) -> str:
    """Name the resume folder after everything that shapes the audio, so changed input never reuses old chunks."""
    key = json.dumps([str(output_path.resolve()), voice, rate, pitch, chunks], ensure_ascii=False)
    digest = hashlib.sha256(key.encode("utf-8")).hexdigest()[:16]
    return f"{output_path.stem}-{digest}-tmp"


class EdgeSubprocessTTS:
    def __init__(self, project_dir: Optional[Path] = None) -> None:
        self.project_dir = project_dir or Path(__file__).resolve().parents[2]
        self.edge_tts = self._find_edge_tts()
        self.ffmpeg = shutil.which("ffmpeg")
        if not self.edge_tts:
            raise RuntimeError("Edge TTS is not installed. Run: ./run.sh install-edge")
        if not self.ffmpeg:
            raise RuntimeError("ffmpeg is required. Install ffmpeg, then run again.")

    def _find_edge_tts(self) -> Optional[Path]:
        candidates = [
            self.project_dir / ".venv" / "bin" / "edge-tts",
            self.project_dir / "voice_projects" / "edge-tts" / ".venv" / "bin" / "edge-tts",
        ]
        for candidate in candidates:
            if candidate.exists() and os.access(candidate, os.X_OK):
                return candidate

        from_path = shutil.which("edge-tts")
        return Path(from_path) if from_path else None

    def _synthesize_chunk(
        self,
        text: str,
        voice: str,
        rate: str,
        pitch: str,
        temp_dir: Path,
        index: int,
        max_retries: int = 6,
    ) -> Path:
        text_file = temp_dir / f"chunk-{index:03d}.txt"
        mp3_file = temp_dir / f"chunk-{index:03d}.mp3"
        wav_file = temp_dir / f"chunk-{index:03d}.wav"

        clean_chunk = _sanitize_edge_chunk(text)
        text_file.write_text(clean_chunk, encoding="utf-8")

        cmd = [
            str(self.edge_tts),
            "--file",
            str(text_file),
            "--voice",
            voice,
            f"--rate={rate}",
            f"--pitch={pitch}",
            "--write-media",
            str(mp3_file),
        ]

        last_exc: Optional[Exception] = None
        for attempt in range(1, max_retries + 1):
            try:
                subprocess.run(
                    cmd,
                    cwd=self.project_dir,
                    check=True,
                    timeout=180,
                )
                if mp3_file.exists() and mp3_file.stat().st_size > 0:
                    break
                raise RuntimeError(f"Edge TTS generated empty audio for chunk {index}")
            except (subprocess.CalledProcessError, subprocess.TimeoutExpired, RuntimeError) as exc:
                last_exc = exc
                if mp3_file.exists():
                    try:
                        mp3_file.unlink()
                    except OSError:
                        pass
                if attempt < max_retries:
                    backoff = 5.0 * (2 ** (attempt - 1))
                    time.sleep(backoff)
        else:
            raise RuntimeError(
                f"Failed to synthesize chunk {index} after {max_retries} attempts: {last_exc}"
            )

        subprocess.run(
            [
                str(self.ffmpeg),
                "-y",
                "-loglevel",
                "error",
                "-i",
                str(mp3_file),
                "-ar",
                "24000",
                "-ac",
                "1",
                str(wav_file),
            ],
            check=True,
        )
        return wav_file

    def _concat_wavs(self, wav_files: list[Path], output_path: Path, temp_dir: Path) -> None:
        if len(wav_files) == 1:
            shutil.copyfile(wav_files[0], output_path)
            return

        list_file = temp_dir / "concat.txt"
        list_file.write_text(
            "\n".join(f"file '{path.as_posix()}'" for path in wav_files),
            encoding="utf-8",
        )
        subprocess.run(
            [
                str(self.ffmpeg),
                "-y",
                "-loglevel",
                "error",
                "-f",
                "concat",
                "-safe",
                "0",
                "-i",
                str(list_file),
                "-c",
                "copy",
                str(output_path),
            ],
            check=True,
        )

    def speak(
        self,
        text: str,
        output: Optional[str] = None,
        voice: str = DEFAULT_VOICE,
        rate: str = DEFAULT_RATE,
        pitch: str = DEFAULT_PITCH,
    ) -> SpeechResult:
        clean_text = validate_text(text)
        rate, pitch = validate_edge_prosody(rate, pitch)
        output_path = resolve_output_path(output)
        output_path.parent.mkdir(parents=True, exist_ok=True)

        chunks = split_text_for_tts(clean_text)
        temp_base = self.project_dir / "tmp"
        temp_base.mkdir(parents=True, exist_ok=True)
        temp_dir = temp_base / _resume_dir_name(output_path, chunks, voice, rate, pitch)
        temp_dir.mkdir(parents=True, exist_ok=True)
        wav_files = []
        for index, chunk in enumerate(chunks, start=1):
            chunk_wav = temp_dir / f"chunk-{index:03d}.wav"
            if chunk_wav.exists() and chunk_wav.stat().st_size > 1024:
                wav_files.append(chunk_wav)
                continue
            if index > 1:
                time.sleep(3.5)
            wav_path = self._synthesize_chunk(
                chunk, voice=voice, rate=rate, pitch=pitch, temp_dir=temp_dir, index=index
            )
            wav_files.append(wav_path)
        self._concat_wavs(wav_files, output_path, temp_dir)
        shutil.rmtree(temp_dir, ignore_errors=True)

        return SpeechResult(text=clean_text, output_path=output_path.resolve())


class VieneuSubprocessTTS:
    def __init__(self, project_dir: Optional[Path] = None) -> None:
        self.project_dir = project_dir or Path(__file__).resolve().parents[2]
        self.python = self.project_dir / ".venv-vieneu" / "bin" / "python"
        if not self.python.exists():
            raise RuntimeError("VieNeu is not installed. Run: ./run.sh install-vieneu")

    def speak(self, text: str, output: Optional[str] = None, voice: str = DEFAULT_VIENEU_VOICE) -> SpeechResult:
        clean_text = validate_text(text)
        output_path = resolve_output_path(output)

        temp_base = self.project_dir / "tmp"
        temp_base.mkdir(parents=True, exist_ok=True)
        with tempfile.NamedTemporaryFile(
            "w",
            suffix=".txt",
            prefix="vieneu-text-",
            encoding="utf-8",
            dir=temp_base,
            delete=False,
        ) as temp_file:
            temp_file.write(clean_text)
            temp_text_path = Path(temp_file.name)

        try:
            env = os.environ.copy()
            env["PYTHONPATH"] = str(self.project_dir / "src")
            subprocess.run(
                [
                    str(self.python),
                    "-m",
                    "vntts_local.vieneu_runner",
                    "speak",
                    "--text-file",
                    str(temp_text_path),
                    "--output",
                    str(output_path),
                    "--voice",
                    voice,
                ],
                cwd=self.project_dir,
                env=env,
                check=True,
            )
        finally:
            temp_text_path.unlink(missing_ok=True)

        return SpeechResult(text=clean_text, output_path=output_path.resolve())


def synthesize_speech(
    text: str,
    output: Optional[str] = None,
    voice: str = DEFAULT_VOICE,
    engine: str = DEFAULT_ENGINE,
    rate: str = DEFAULT_RATE,
    pitch: str = DEFAULT_PITCH,
) -> SpeechResult:
    if engine == "edge":
        return EdgeSubprocessTTS().speak(text, output=output, voice=voice, rate=rate, pitch=pitch)
    if engine == "vieneu":
        if voice == DEFAULT_VOICE:
            voice = DEFAULT_VIENEU_VOICE
        return VieneuSubprocessTTS().speak(text, output=output, voice=voice)
    raise ValueError("engine must be edge or vieneu.")
