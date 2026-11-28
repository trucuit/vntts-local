# Male Voice Demo Lab

Common text:

```text
common_male_demo.txt
```

Generated WAVs:

| File | Engine | Voice |
|---|---|---|
| `vieneu-custom-binh.wav` | VieNeu custom reference | Bình, nam miền Bắc |
| `kani-khoa-nam-bac.wav` | Kani TTS Vie | Khoa, nam miền Bắc |
| `kani-hung-nam-nam.wav` | Kani TTS Vie | Hùng, nam miền Nam |
| `f5-tts-mlx-male-demo.wav` | F5-TTS MLX | cloned/default male-style reference |

Extra demo set:

| File | Engine | Voice |
|---|---|---|
| `vieneu-custom-binh-2.wav` | VieNeu custom reference | Bình, nam miền Bắc |
| `kani-khoa-nam-bac-2.wav` | Kani TTS Vie | Khoa, nam miền Bắc |
| `kani-hung-nam-nam-2.wav` | Kani TTS Vie | Hùng, nam miền Nam |
| `f5-tts-mlx-male-demo-2.wav` | F5-TTS MLX | cloned/default male-style reference |

F5 reference experiments:

| File | Engine | Reference |
|---|---|---|
| `f5-ref-kani-khoa-cross.wav` | F5-TTS MLX | Kani Khoa demo 2, text-matched |
| `f5-ref-kani-hung-cross.wav` | F5-TTS MLX | Kani Hùng demo 2, text-matched |
| `f5-ref-kani-nam-bac.wav` | F5-TTS MLX | Kani repo sample nam Bắc |
| `f5-ref-kani-nam-nam.wav` | F5-TTS MLX | Kani repo sample nam Nam |

Real MP3 reference experiments:

| File | Engine | Reference |
|---|---|---|
| `f5-real-671-duration24.wav` | F5-TTS MLX | real MP3 reference at 671s, forced duration |
| `f5-real-300-better.wav` | F5-TTS MLX | real MP3 reference at 300s |
| `f5-real-671-better.wav` | F5-TTS MLX | real MP3 reference at 671s |
| `f5-real-982-better.wav` | F5-TTS MLX | real MP3 reference at 982s |

Prefer `f5-real-671-duration24.wav` first. The non-duration real-reference files came out too short for the target text.

Edge neural TTS experiments:

| File | Engine | Voice |
|---|---|---|
| `edge-namminh-natural.wav` | Microsoft Edge online TTS | `vi-VN-NamMinhNeural`, normal |
| `edge-namminh-balanced.wav` | Microsoft Edge online TTS | `vi-VN-NamMinhNeural`, rate -4% |
| `edge-namminh-slower.wav` | Microsoft Edge online TTS | `vi-VN-NamMinhNeural`, rate -8%, pitch -2Hz |

J2TEAM TTS uses the same family of approach: Tauri app + `edge_tts`/Microsoft Edge Read Aloud websocket + SSML prosody. This is cloud neural TTS, not local voice cloning.

More Edge voices:

```text
edge-more-voices/
```

Official Vietnamese voices are only `vi-VN-NamMinhNeural` and `vi-VN-HoaiMyNeural`. Extra `MultilingualNeural` male voices were rendered for comparison, but they are not official Vietnamese voices and may keep a foreign accent.

Note: `f5-ref-kani-nam-bac.wav` and `f5-ref-kani-nam-nam.wav` are less reliable because the original repo sample text may not exactly match the reference audio. Prefer the `cross` files first.

Not generated:

- Gwen-TTS 0.6B: MPS runtime failed with NaN probability tensor; CPU fallback was too slow for this Mac run. See `../../voice_projects/gwen-tts/BLOCKER.md`.
- MeloTTS Vietnamese: checkpoint exposes only `VI-default`, no clearly male speaker id. See `../../voice_projects/melotts-vietnamese/BLOCKER.md`.

Run again:

```bash
cd /path/to/vntts-local
voice_projects/run_available_demos.sh
voice_projects/run_extra_demos.sh
voice_projects/f5-tts-mlx/run_cross_reference_demos.sh
voice_projects/f5-tts-mlx/run_real_reference_demos.sh
voice_projects/edge-tts/run_demo.sh
voice_projects/edge-tts/run_more_voices.sh
```
