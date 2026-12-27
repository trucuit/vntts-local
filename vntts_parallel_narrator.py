#!/usr/bin/env python3
"""Parallel batch TTS generator using vntts-local (Microsoft Edge Neural TTS).

Features:
- Multi-worker parallel chapter generation (ThreadPoolExecutor).
- Thread-safe resume: skips already completed WAV files.
- Staggered worker start to avoid simultaneous bursts to Edge-TTS.
- Thread-safe logging to console and `audio/vntts_generation.log`.
- 100% WAV output by default (MP3 conversion disabled).
- Retry per chapter with exponential backoff and jitter.

Usage:
    python vntts_parallel_narrator.py --story-dir path/to/story --workers 3
"""

from __future__ import annotations

import argparse
import concurrent.futures
import os
import random
import shutil
import subprocess
import sys
import threading
import time
from pathlib import Path

VNTTS_DIR = Path(__file__).resolve().parent
if str(VNTTS_DIR / "src") not in sys.path:
    sys.path.insert(0, str(VNTTS_DIR / "src"))

from vntts_local.core import DEFAULT_PITCH, DEFAULT_RATE, DEFAULT_VOICE, synthesize_speech, load_text_from_file

print_lock = threading.Lock()


def format_seconds(seconds: float) -> str:
    seconds = max(0, int(round(seconds)))
    minutes, secs = divmod(seconds, 60)
    hours, minutes = divmod(minutes, 60)
    if hours:
        return f"{hours}h{minutes:02d}m{secs:02d}s"
    if minutes:
        return f"{minutes}m{secs:02d}s"
    return f"{secs}s"


def get_audio_duration(wav_path: Path) -> float:
    try:
        import wave
        with wave.open(str(wav_path), "rb") as wf:
            frames = wf.getnframes()
            rate = wf.getframerate()
            return frames / float(rate)
    except Exception:
        return 0.0


def process_chapter(
    cf: Path,
    idx: int,
    total: int,
    audio_dir: Path,
    log_file: Path,
    voice: str,
    rate: str,
    pitch: str,
    max_retries: int,
    force: bool,
    mp3: bool,
    stagger_delay: float = 0.0,
) -> bool:
    stem = cf.stem
    out_wav = audio_dir / f"{stem}.wav"
    out_mp3 = audio_dir / f"{stem}.mp3"
    ffmpeg = shutil.which("ffmpeg") if mp3 else None

    # Check resume immediately without delay
    already_done = False
    if not force:
        if mp3 and out_mp3.exists() and out_mp3.stat().st_size > 1024:
            already_done = True
        elif out_wav.exists() and out_wav.stat().st_size > 1024:
            already_done = True

    if already_done:
        msg = f"[{idx:03d}/{total:03d}] skip — already done: {out_mp3.name if mp3 else out_wav.name}"
        with print_lock:
            print(msg)
            with open(log_file, "a", encoding="utf-8") as fh:
                fh.write(msg + "\n")
        return True

    if stagger_delay > 0:
        time.sleep(stagger_delay)

    try:
        text = load_text_from_file(str(cf))
    except Exception as e:
        err = f"[{idx:03d}/{total:03d}] ERROR reading {cf.name}: {e}"
        with print_lock:
            print(err, file=sys.stderr)
            with open(log_file, "a", encoding="utf-8") as fh:
                fh.write(err + "\n")
        return False

    char_count = len(text)
    with print_lock:
        print(f"[{idx:03d}/{total:03d}] START {stem} ({char_count:,} chars)...", flush=True)

    chap_start = time.time()
    success = False
    last_err = None

    for attempt in range(1, max_retries + 1):
        try:
            synthesize_speech(
                text,
                output=str(out_wav),
                voice=voice,
                rate=rate,
                pitch=pitch,
            )
            if out_wav.exists() and out_wav.stat().st_size > 1024:
                success = True
                break
            raise RuntimeError("Generated WAV is missing or empty")
        except Exception as exc:
            last_err = exc
            if out_wav.exists():
                try:
                    out_wav.unlink()
                except OSError:
                    pass
            if attempt < max_retries:
                wait_t = (8.0 * attempt) + random.uniform(1.0, 4.0)
                with print_lock:
                    print(f"  [{stem}] [retry {attempt}/{max_retries}] transient error: {exc}. Waiting {wait_t:.1f}s...")
                time.sleep(wait_t)

    if not success:
        err_msg = f"[{idx:03d}/{total:03d}] FAILED {stem} after {max_retries} attempts: {last_err}"
        with print_lock:
            print(err_msg, file=sys.stderr)
            with open(log_file, "a", encoding="utf-8") as fh:
                fh.write(err_msg + "\n")
        return False

    if ffmpeg and out_wav.exists() and out_wav.stat().st_size > 0:
        subprocess.run(
            [ffmpeg, "-hide_banner", "-loglevel", "error", "-y",
             "-i", str(out_wav), "-codec:a", "libmp3lame", "-b:a", "192k", str(out_mp3)],
            check=False,
        )

    gen_dur = time.time() - chap_start
    audio_dur = get_audio_duration(out_wav)
    ok_msg = f"[{idx:03d}/{total:03d}] DONE {stem} -> {out_wav.name} ({format_seconds(audio_dur)}, gen: {gen_dur:.1f}s)"

    with print_lock:
        print(ok_msg, flush=True)
        with open(log_file, "a", encoding="utf-8") as fh:
            fh.write(ok_msg + "\n")

    return True


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--story-dir",
        required=True,
        help="Directory containing chapter .txt files",
    )
    parser.add_argument("--audio-dir", help="Output directory for audio (defaults to <story-dir>/audio)")
    parser.add_argument("--voice", default=DEFAULT_VOICE, help=f"Voice name (default: {DEFAULT_VOICE})")
    parser.add_argument("--rate", default=DEFAULT_RATE, help="Speaking rate (default: %(default)s)")
    parser.add_argument("--pitch", default=DEFAULT_PITCH, help=f"Speaking pitch (default: {DEFAULT_PITCH})")
    parser.add_argument("--workers", type=int, default=3, help="Concurrent workers (default: 3)")
    parser.add_argument("--max-retries", type=int, default=4, help="Max retries per chapter (default: 4)")
    parser.add_argument("--force", action="store_true", help="Force regenerate existing audio files")
    parser.add_argument("--mp3", action="store_true", help="Also convert WAV to MP3 (default: False, WAV only)")
    args = parser.parse_args(argv)

    story_dir = Path(args.story_dir)
    audio_dir = Path(args.audio_dir) if args.audio_dir else (story_dir / "audio")
    audio_dir.mkdir(parents=True, exist_ok=True)

    chapter_files = sorted(story_dir.glob("chuong-*.txt"))
    if not chapter_files:
        chapter_files = sorted(story_dir.glob("[0-9]*.txt"))

    if not chapter_files:
        print(f"Error: No chapter files found in {story_dir}", file=sys.stderr)
        return 1

    total_chapters = len(chapter_files)
    log_file = audio_dir / "vntts_generation.log"

    print("=" * 65)
    print("Parallel TTS Narrator (vntts-local / Edge Neural TTS)")
    print("=" * 65)
    print(f"Story: {story_dir.name}")
    print(f"Total Chapters: {total_chapters}")
    print(f"Workers (Concurrency): {args.workers}")
    print(f"Voice: {args.voice}")
    print(f"Rate: {args.rate} | Pitch: {args.pitch}")
    print(f"Audio Output Directory: {audio_dir}")
    print(f"Log File: {log_file}")
    print(f"MP3 Conversion: {'Enabled' if args.mp3 else 'Disabled (WAV only)'}")
    print("=" * 65 + "\n")

    with open(log_file, "a", encoding="utf-8") as log_fh:
        log_fh.write(f"\n--- Parallel Session Started: {time.strftime('%Y-%m-%d %H:%M:%S')} (Workers: {args.workers}) ---\n\n")

    start_time = time.time()
    results = {}

    # Stagger workers by 2 seconds each on start
    with concurrent.futures.ThreadPoolExecutor(max_workers=args.workers) as executor:
        future_to_chapter = {}
        for idx, cf in enumerate(chapter_files, start=1):
            stagger = (idx % args.workers) * 2.5
            future = executor.submit(
                process_chapter,
                cf=cf,
                idx=idx,
                total=total_chapters,
                audio_dir=audio_dir,
                log_file=log_file,
                voice=args.voice,
                rate=args.rate,
                pitch=args.pitch,
                max_retries=args.max_retries,
                force=args.force,
                mp3=args.mp3,
                stagger_delay=stagger,
            )
            future_to_chapter[future] = cf.stem

        for future in concurrent.futures.as_completed(future_to_chapter):
            stem = future_to_chapter[future]
            try:
                ok = future.result()
                results[stem] = ok
            except Exception as e:
                with print_lock:
                    print(f"Exception processing {stem}: {e}", file=sys.stderr)
                results[stem] = False

    succeeded = sum(1 for v in results.values() if v)
    failed = total_chapters - succeeded
    total_time = time.time() - start_time

    summary = (
        f"\n=============================================================\n"
        f"FINISHED PARALLEL TTS RUN\n"
        f"Succeeded: {succeeded}/{total_chapters} chapters\n"
        f"Failed: {failed}/{total_chapters} chapters\n"
        f"Total Elapsed Time: {format_seconds(total_time)}\n"
        f"Audio Files Directory: {audio_dir}/\n"
        f"=============================================================\n"
    )
    with print_lock:
        print(summary)
        with open(log_file, "a", encoding="utf-8") as log_fh:
            log_fh.write(summary)

    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
