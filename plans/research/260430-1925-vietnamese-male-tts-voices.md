# Research Report: Vietnamese Male TTS Voices

Timestamp: 2026-04-30 19:25 Asia/Ho_Chi_Minh

## Executive Summary

Best practical next test: **Kani TTS Vie**. It is Vietnamese-first, Apache-2.0, supports built-in male voices `Khoa - Nam miền Bắc` and `Hùng - Nam miền Nam`, and claims fast local inference. This is the cleanest next candidate for “voice nam tự nhiên hơn” without needing a custom dataset.

Second test: **Gwen-TTS 0.6B**. It is 2026, MIT, optimized for Vietnamese, supports voice cloning, but the published example is CUDA/bfloat16 oriented. Good quality candidate, but higher install risk on Mac.

Keep **VieNeu** as the stable default. It already runs locally on this Mac, supports instant voice cloning, offline mode after model download, and custom model/repo paths. Better naturalness can still come from better 5-10s male reference audio.

## Sources Consulted

- VieNeu docs: https://docs.vieneu.io/
- VieNeu custom models: https://docs.vieneu.io/docs/advanced/custom-models/
- Kani TTS Vie model card: https://huggingface.co/pnnbao-ump/kani-tts-370m-vie
- Gwen-TTS model card: https://huggingface.co/g-group-ai-lab/gwen-tts-0.6B
- F5-TTS Vietnamese repo: https://github.com/nguyenthienhy/F5-TTS-Vietnamese
- F5-TTS MLX repo: https://github.com/lucasnewman/f5-tts-mlx
- VietTTS model card: https://huggingface.co/dangvansam/viet-tts
- Fish Speech repo: https://github.com/fishaudio/fish-speech
- MeloTTS Vietnamese model card: https://huggingface.co/nmcuong/MeloTTS-Vietnamese
- XTTS-v2 docs: https://github.com/coqui-ai/TTS/blob/dev/docs/source/models/xtts.md
- Chatterbox Multilingual docs: https://www.resemble.ai/learn/models/chatterbox-multilingual

## Candidate Ranking

| Rank | Candidate | Male Vietnamese fit | Mac/local fit | License | Verdict |
|---|---|---:|---:|---|---|
| 1 | Kani TTS Vie | High: Khoa, Hùng | Likely good | Apache-2.0 | Try next |
| 2 | VieNeu custom reference | High if reference is good | Already works | Apache-2.0 | Keep default |
| 3 | Gwen-TTS 0.6B | High, Vietnamese optimized | Unknown on Mac | MIT | Good experiment |
| 4 | F5-TTS Vietnamese / MLX | Medium-high with ref audio | Good if MLX path works | Mixed: repo MIT; weights vary | Test later |
| 5 | Fish Speech S2 | Good multilingual incl `vi` | Heavy; likely GPU oriented | Research license | Not first for Mac |
| 6 | VietTTS | Native Vietnamese | Linux/Docker/CUDA leaning | Check before use | Not first for this Mac |
| 7 | MeloTTS Vietnamese | Fast | Supports CPU/MPS | MIT | Useful fallback, may sound flatter |
| Reject | XTTS-v2 | No official Vietnamese | Okay | CPML | Do not use for this |
| Reject | Chatterbox Multilingual | No Vietnamese in listed 23 languages | Good | MIT | Do not use for Vietnamese now |

## Key Findings

### Kani TTS Vie

- Vietnamese-first model.
- Model card says it is fast and expressive Vietnamese TTS.
- Supports multiple Vietnamese voices, explicitly including:
  - `Khoa - Nam miền Bắc`
  - `Hùng - Nam miền Nam`
- Apache-2.0.
- Python API example uses `speaker_id="nam-mien-nam"`.
- Claimed model size: 370M, sample rate 22.05 kHz, short text inference around 3s, RTF around 0.1-0.3x.

Risk: project integration unknown until local install test. Voice cloning/emotion control appears future/finetune oriented, not already the same as VieNeu zero-shot cloning.

### VieNeu

- Already installed and working.
- Official docs: voice cloning from 3-5 seconds, offline after model download, Vietnamese + English, flexible backends.
- Custom model path/repo is supported via `Vieneu(backbone_repo="...")`.
- Best immediate improvement is not another preset; it is better reference audio:
  - clean male voice
  - 5-10 seconds
  - mono
  - no music/no background
  - transcript matches reference

### Gwen-TTS 0.6B

- Model card says it is a Vietnamese TTS model with natural voice cloning.
- MIT license.
- Optimized for Vietnamese, finetuned from Qwen3-TTS on around 1,000 hours Vietnamese audio.
- Supports Vietnamese primarily plus other languages.
- Example uses `qwen-tts`, `Qwen3TTSModel`, `device_map="cuda:0"`, bfloat16, optional flash-attn.

Risk: Mac/MPS path not proven from docs. Good quality candidate, but likely needs separate isolated experiment.

### F5-TTS Vietnamese / MLX

- Vietnamese F5 repo is a fine-tuning pipeline and has HF demos/checkpoints.
- Repo recommends clear reference audio under 10 seconds and accurate reference text.
- MLX implementation exists for Apple Silicon and supports 5-10s reference voice matching.

Risk: Vietnamese weights + MLX compatibility needs live test. Good second-phase experiment, not fastest path.

### Fish Speech S2

- Strong quality claims, 80+ languages incl `vi`, short reference cloning 10-30s.
- Heavy 4B S2 Pro, SGLang/GPU-oriented. Good if using server/GPU, not ideal first move on this Mac project.
- License is not simple Apache/MIT; repo says Fish Audio Research License.

### MeloTTS Vietnamese

- MIT and CPU/MPS option documented.
- Vietnamese adaptation uses PhoBERT / Vietnamese phoneme work.
- Training data note says the public checkpoint uses around 25h Infore data with quality limitations.

Verdict: fast fallback, probably less natural than Kani/VieNeu/Gwen for target.

## Recommendation

Do next in this order:

1. Add `Kani TTS Vie` as a second local engine in isolated `.venv-kani`.
2. Generate same demo text with:
   - `Khoa - Nam miền Bắc`
   - `Hùng - Nam miền Nam`
3. Compare against current:
   - `male-binh`
   - `male-bac`
   - `male-nam`
4. If Kani wins, expose aliases:
   - `kani-khoa`
   - `kani-hung`
   - maybe set default `male` to best one.
5. If Kani does not beat VieNeu, test Gwen-TTS 0.6B in `.venv-gwen`.

## Quick Test Commands To Try Next

```bash
cd /path/to/vntts-local
git clone https://github.com/pnnbao97/Kani-TTS-Vie.git engines/kani-tts-vie
cd engines/kani-tts-vie
uv sync
uv run uvicorn server:app
```

Then test Python API from its model card and save WAVs under:

```text
demo_voices/kani-khoa-demo.wav
demo_voices/kani-hung-demo.wav
```

## Unresolved Questions

- Does Kani TTS Vie install cleanly on this Mac with current Python/uv?
- Exact speaker IDs for `Khoa` and `Hùng` must be confirmed from repo/runtime.
- Does Kani output sound more natural than current VieNeu `Bình` on the same long `.txt`?
- Can Gwen-TTS 0.6B run on Mac MPS without CUDA-specific patches?
