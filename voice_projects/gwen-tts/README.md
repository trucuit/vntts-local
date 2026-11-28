# Gwen-TTS 0.6B lab

Lab rieng de thu `g-group-ai-lab/gwen-tts-0.6B` cho demo giong nam tieng Viet.

## Chay demo

```bash
cd /path/to/vntts-local
voice_projects/gwen-tts/run_demo.sh
```

Script se:

- tao venv rieng tai `voice_projects/gwen-tts/.venv`
- cai `qwen-tts` trong venv do
- doc text tu `demo_voices/lab/common_male_demo.txt`
- clone reference nam local `demo_voices/male-natural-binh.wav`
- xuat `demo_voices/lab/gwen-binh-clone.wav`
- fallback CPU neu MPS loi, voi timeout mac dinh 360 giay

Neu runtime macOS khong chay duoc do CUDA/MPS/dependency, script se ghi loi that vao:

```text
voice_projects/gwen-tts/BLOCKER.md
```

## Ghi chu

Model card Gwen khuyen nghi CUDA + `flash_attention_2`. Lab nay uu tien chay duoc tren macOS nen khong cai `flash-attn` mac dinh.

Co the doi timeout CPU:

```bash
GWEN_CPU_TIMEOUT_SECONDS=120 voice_projects/gwen-tts/run_demo.sh
```
