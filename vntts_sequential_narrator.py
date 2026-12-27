#!/usr/bin/env python3
"""Sequential batch TTS generator using vntts-local (Microsoft Edge Neural TTS).

Features:
- Sequential chapter-by-chapter generation (chuong-001 -> chuong-102).
- Automatic text splitting for long chapters.
- Resume-safe: automatically skips existing non-empty WAV files.
- Converts to MP3 (192kbps) next to each WAV using ffmpeg.
- Live progress bar with elapsed, ETA, audio duration, and speed metrics.
- Logs session progress to `audio/vntts_generation.log`.

Usage:
    python vntts_sequential_narrator.py --story-dir path/to/story
    python vntts_sequential_narrator.py --story-dir path/to/story --voice vi-VN-NamMinhNeural --rate -4%
"""

from __future__ import annotations

import argparse
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

VNTTS_DIR = Path(__file__).resolve().parent
if str(VNTTS_DIR / "src") not in sys.path:
    sys.path.insert(0, str(VNTTS_DIR / "src"))

from vntts_local.core import DEFAULT_PITCH, DEFAULT_RATE, DEFAULT_VOICE, synthesize_speech, load_text_from_file

PROGRESS_WIDTH = 24


def format_seconds(seconds: float) -> str:
    seconds = max(0, int(round(seconds)))
    minutes, secs = divmod(seconds, 60)
    hours, minutes = divmod(minutes, 60)
    if hours:
        return f"{hours}h{minutes:02d}m{secs:02d}s"
    if minutes:
        return f"{minutes}m{secs:02d}s"
    return f"{secs}s"


def progress_bar(done: int, total: int) -> str:
    if total <= 0:
        return "-" * PROGRESS_WIDTH
    filled = min(PROGRESS_WIDTH, int(round((done / total) * PROGRESS_WIDTH)))
    return "#" * filled + "." * (PROGRESS_WIDTH - filled)


def get_audio_duration(wav_path: Path) -> float:
    try:
        import wave
        with wave.open(str(wav_path), "rb") as wf:
            frames = wf.getnframes()
            rate = wf.getframerate()
            return frames / float(rate)
    except Exception:
        return 0.0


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
    parser.add_argument("--cooldown", type=float, default=2.0, help="Seconds between chapters (default: 2.0s)")
    parser.add_argument("--max-retries", type=int, default=4, help="Max retries per chapter (default: 4)")
    parser.add_argument("--force", action="store_true", help="Force regenerate existing audio files")
    parser.add_argument("--mp3", action="store_true", help="Also convert WAV to MP3 (default: False, WAV only)")
    args = parser.parse_args(argv)

    story_dir = Path(args.story_dir)
    audio_dir = Path(args.audio_dir) if args.audio_dir else (story_dir / "audio")
    audio_dir.mkdir(parents=True, exist_ok=True)

    ffmpeg = shutil.which("ffmpeg") if args.mp3 else None

    # Discover all chapter files sequentially
    chapter_files = sorted(story_dir.glob("chuong-*.txt"))
    if not chapter_files:
        chapter_files = sorted(story_dir.glob("[0-9]*.txt"))

    if not chapter_files:
        print(f"Error: No chapter files found in {story_dir}", file=sys.stderr)
        return 1

    total_chapters = len(chapter_files)
    log_file = audio_dir / "vntts_generation.log"

    print("=" * 65)
    print("Sequential TTS Narrator (vntts-local / Edge Neural TTS)")
    print("=" * 65)
    print(f"Story: {story_dir.name}")
    print(f"Total Chapters: {total_chapters} (Sequential 1 -> {total_chapters})")
    print(f"Voice: {args.voice}")
    print(f"Rate: {args.rate} | Pitch: {args.pitch}")
    print(f"Audio Output Directory: {audio_dir}")
    print(f"Log File: {log_file}")
    print(f"MP3 Conversion: {'Enabled' if ffmpeg else 'Disabled'}")
    print("=" * 65 + "\n")

    start_batch_time = time.time()
    total_chars_all = 0
    for cf in chapter_files:
        try:
            total_chars_all += len(cf.read_text(encoding="utf-8"))
        except Exception:
            pass

    processed = 0
    skipped = 0
    failed = 0
    processed_chars = 0

    with open(log_file, "a", encoding="utf-8") as log_fh:
        log_fh.write(f"\n--- Session Started: {time.strftime('%Y-%m-%d %H:%M:%S')} ---\n")
        log_fh.write(f"Voice: {args.voice}, Rate: {args.rate}, Chapters: {total_chapters}\n\n")

        for idx, cf in enumerate(chapter_files, start=1):
            stem = cf.stem
            out_wav = audio_dir / f"{stem}.wav"
            out_mp3 = audio_dir / f"{stem}.mp3"

            # Check resume-safety
            if out_wav.exists() and out_wav.stat().st_size > 1024 and not args.force:
                dur = get_audio_duration(out_wav)
                msg = f"[{idx:03d}/{total_chapters:03d}] skip — already done: {out_wav.name} ({format_seconds(dur)})"
                print(msg)
                log_fh.write(msg + "\n")
                log_fh.flush()
                skipped += 1
                continue

            try:
                text = load_text_from_file(str(cf))
            except Exception as e:
                err_msg = f"[{idx:03d}/{total_chapters:03d}] ERROR reading {cf.name}: {e}"
                print(err_msg, file=sys.stderr)
                log_fh.write(err_msg + "\n")
                log_fh.flush()
                failed += 1
                continue

            char_count = len(text)
            pct = ((idx - 1) / total_chapters) * 100
            print(
                f"[{idx:03d}/{total_chapters:03d}] {pct:5.1f}% [{progress_bar(idx - 1, total_chapters)}] "
                f"generating: {stem} ({char_count:,} chars)...",
                flush=True,
            )

            # Synthesize with retry
            chap_start = time.time()
            success = False
            last_err = None

            for attempt in range(1, args.max_retries + 1):
                try:
                    res = synthesize_speech(
                        text,
                        output=str(out_wav),
                        voice=args.voice,
                        rate=args.rate,
                        pitch=args.pitch,
                    )
                    success = True
                    break
                except Exception as exc:
                    last_err = exc
                    if out_wav.exists():
                        try:
                            out_wav.unlink()
                        except OSError:
                            pass
                    if attempt < args.max_retries:
                        wait_t = 10.0 * attempt
                        print(f"  [retry {attempt}/{args.max_retries}] transient error: {exc}. Waiting {wait_t:.0f}s...")
                        time.sleep(wait_t)

            if not success:
                err_msg = f"  -> FAILED {stem} after {args.max_retries} attempts: {last_err}"
                print(err_msg, file=sys.stderr)
                log_fh.write(err_msg + "\n")
                log_fh.flush()
                failed += 1
                continue

            # Convert to MP3
            if ffmpeg and out_wav.exists() and out_wav.stat().st_size > 0:
                subprocess.run(
                    [ffmpeg, "-hide_banner", "-loglevel", "error", "-y",
                     "-i", str(out_wav), "-codec:a", "libmp3lame", "-b:a", "192k", str(out_mp3)],
                    check=False,
                )

            gen_dur = time.time() - chap_start
            audio_dur = get_audio_duration(out_wav)
            processed += 1
            processed_chars += char_count

            elapsed_total = time.time() - start_batch_time
            remaining_chaps = total_chapters - idx
            avg_per_chap = elapsed_total / (processed + skipped) if (processed + skipped) else 0
            eta = avg_per_chap * remaining_chaps

            ok_msg = (
                f"  -> SAVED {out_wav.name} | Audio: {format_seconds(audio_dur)} | "
                f"Gen: {gen_dur:.1f}s | ETA: {format_seconds(eta)}"
            )
            print(ok_msg)
            log_fh.write(f"[{idx:03d}/{total_chapters:03d}] {stem} -> {out_wav.name} ({format_seconds(audio_dur)}, gen: {gen_dur:.1f}s)\n")
            log_fh.flush()

            if args.cooldown > 0 and idx < total_chapters:
                time.sleep(args.cooldown)

    total_time = time.time() - start_batch_time
    summary = (
        f"\n=============================================================\n"
        f"FINISHED SEQUENTIAL TTS RUN\n"
        f"Completed: {processed} generated, {skipped} skipped, {failed} failed out of {total_chapters} total.\n"
        f"Total Elapsed Time: {format_seconds(total_time)}\n"
        f"Audio Files Directory: {audio_dir}/\n"
        f"=============================================================\n"
    )
    print(summary)
    with open(log_file, "a", encoding="utf-8") as log_fh:
        log_fh.write(summary)

    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
