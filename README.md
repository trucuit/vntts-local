# Vietnamese TTS NamMinh

`vntts-local` là project tạo audio tiếng Việt bằng Microsoft Edge neural TTS. Project mặc định dùng giọng nam:

```text
vi-VN-NamMinhNeural
```

> Cùng backend (Edge TTS WebSocket), khác frontend (FastAPI + HTML/Tailwind thay vì Tauri/Rust).

Output mặc định là file WAV mono 24 kHz, phù hợp để dùng tiếp cho video, podcast, narration, hoặc các pipeline xử lý audio.

## Tính năng chính

- Web UI local tại `http://127.0.0.1:8765/`
- Nhập text trực tiếp hoặc chọn file `.txt` / `.json`
- File picker thật trong browser, hỗ trợ bấm chọn file hoặc kéo thả
- Fallback đọc file theo path trong project, ví dụ `examples/script.txt`
- Không giới hạn ký tự ở tầng app: text dài được tự chia đoạn rồi ghép lại thành một WAV
- Chọn voice `vi-VN-NamMinhNeural` hoặc `vi-VN-HoaiMyNeural`
- Chỉnh `rate`, `pitch`, output path
- Nghe lại và tải WAV ngay trong UI
- CLI và HTTP API local
- Có scripts/demo cho các engine từng thử trong `voice_projects/`

## Screenshot

Giao diện chính:

![VN TTS NamMinh web UI](assets/images/web-ui-main.png)

Chọn file TXT/JSON:

![VN TTS NamMinh file picker](assets/images/web-ui-file-picker.png)

Mobile:

![VN TTS NamMinh mobile UI](assets/images/web-ui-mobile.png)

## Cách hoạt động

Project dùng package `edge-tts` để gọi Microsoft Edge online voices. Mỗi đoạn text dài được xử lý theo flow:

1. Normalize text.
2. Chia text thành các chunk nhỏ để tránh giới hạn request.
3. Gọi Edge TTS cho từng chunk.
4. Convert MP3 tạm sang WAV 24 kHz mono bằng `ffmpeg`.
5. Ghép các WAV chunk lại thành một file WAV cuối.

Vì dùng Edge online voices nên cần internet khi tạo audio.

## Yêu cầu

Các file audio mẫu không được lưu trong repo. Nếu chạy script dùng audio tham chiếu, hãy tự cung cấp file cục bộ tương ứng.

- macOS hoặc Linux shell
- Python `>=3.10,<3.13`
- `ffmpeg`
- Internet

`run.sh` ưu tiên `python3.11` trong `PATH`, sau đó dùng `python3`. Để chọn Python khác:

```bash
PYTHON_BIN="$(command -v python3.11)" ./run.sh server
```

## Cài đặt nhanh

```bash
git clone https://github.com/trucuit/vntts-local.git
cd vntts-local
./run.sh test
```

Lệnh `run.sh` sẽ tự tạo `.venv` và cài package editable khi cần.

## Hướng dẫn run dự án từ đầu

### 1. Clone repo

```bash
git clone https://github.com/trucuit/vntts-local.git
cd vntts-local
```

### 2. Kiểm tra Python và ffmpeg

```bash
python3 --version
ffmpeg -version
```

Nếu chưa có `ffmpeg` trên macOS:

```bash
brew install ffmpeg
```

Nếu muốn chỉ định Python cụ thể:

```bash
export PYTHON_BIN="$(command -v python3.11)"
```

### 3. Cài dependency và chạy test

```bash
./run.sh test
```

Lệnh này sẽ:

1. Tạo `.venv` nếu chưa có.
2. Cài package ở chế độ editable.
3. Cài dependency `edge-tts`, `fastapi`, `uvicorn`, `pytest`.
4. Chạy unit test.

### 4. Start Web UI

```bash
./run.sh server
```

Mở browser:

```text
http://127.0.0.1:8765/
```

### 5. Tạo audio đầu tiên

Cách nhanh nhất:

```bash
./run.sh
```

Lệnh trên đọc:

```text
examples/script.txt
```

và tạo:

```text
outputs/from-txt.wav
```

### 6. Dừng server

```bash
./run.sh stop
```

## Chạy Web UI

Start server:

```bash
./run.sh server
```

Mở UI:

```text
http://127.0.0.1:8765/
```

Kiểm tra server:

```bash
./run.sh status
```

Dừng server:

```bash
./run.sh stop
```

Server chạy trong `screen` session tên mặc định `vieneu-local`. Log uvicorn nằm tại:

```text
/tmp/vieneu-local-uvicorn.log
```

## Dùng UI

### Text trực tiếp

1. Chọn mode `Text`.
2. Dán nội dung vào ô văn bản.
3. Chọn voice/rate/pitch nếu cần.
4. Bấm `Tạo audio`.
5. Nghe lại hoặc tải file WAV.

### Chọn file TXT

1. Chọn mode `TXT`.
2. Bấm `Chọn file` hoặc kéo thả file `.txt`.
3. Bấm `Tạo audio`.

Khi dùng file picker, browser đọc nội dung file rồi gửi text sang API. Không phụ thuộc fake path của browser.

### Chọn file JSON

1. Chọn mode `JSON`.
2. Bấm `Chọn file` hoặc kéo thả file `.json`.
3. Nhập `JSON key`, ví dụ `text` hoặc `voice.parts`.
4. Bấm `Tạo audio`.

JSON value có thể là string, number, hoặc list string/number. List sẽ được nối lại thành text.

### Đọc file theo path trong project

Nếu không chọn file, UI dùng ô `Path trong project`, ví dụ:

```text
examples/script.txt
examples/script.json
```

Đây là cách tiện khi file đã nằm sẵn trong repo.

## Lệnh CLI nhanh

Đọc file TXT mặc định:

```bash
./run.sh
```

Đọc TXT và xuất WAV:

```bash
./run.sh txt examples/script.txt outputs/from-txt.wav
```

Đọc text trực tiếp:

```bash
./run.sh text "Xin chào, đây là giọng Nam Minh." outputs/text.wav
```

Đọc JSON:

```bash
./run.sh json examples/script.json text outputs/from-json.wav
```

Đọc key lồng nhau trong JSON:

```bash
./run.sh json examples/script.json voice.parts outputs/from-json-parts.wav
```

Chỉnh tốc độ và cao độ:

```bash
./run.sh txt examples/script.txt outputs/namminh-slower.wav vi-VN-NamMinhNeural -8% +0Hz
./run.sh txt examples/script.txt outputs/namminh-brighter.wav vi-VN-NamMinhNeural -4% +2Hz
```

Đổi sang giọng nữ:

```bash
./run.sh txt examples/script.txt outputs/hoaimy.wav vi-VN-HoaiMyNeural -4% +0Hz
```

Liệt kê voice:

```bash
./run.sh voices
```

## CLI Python trực tiếp

Sau khi `.venv` đã được tạo:

```bash
.venv/bin/vntts-local speak --text-file examples/script.txt -o outputs/demo.wav
.venv/bin/vntts-local speak "Xin chào từ CLI." --rate=-4% --pitch=+0Hz -o outputs/cli.wav
.venv/bin/vntts-local speak --json-file examples/script.json --json-key voice.parts -o outputs/json-parts.wav
.venv/bin/vntts-local voices
```

Tên script cũ vẫn còn để tương thích:

```bash
.venv/bin/vieneu-local speak --text-file examples/script.txt -o outputs/demo.wav
```

## API local

Base URL:

```text
http://127.0.0.1:8765
```

Health check:

```bash
curl http://127.0.0.1:8765/health
```

Danh sách voice:

```bash
curl http://127.0.0.1:8765/voices
```

Tạo WAV và trả JSON:

```bash
curl -X POST http://127.0.0.1:8765/tts \
  -H "Content-Type: application/json" \
  -d '{
    "text": "Xin chào, đây là API đọc tiếng Việt bằng Nam Minh.",
    "voice": "vi-VN-NamMinhNeural",
    "rate": "-4%",
    "pitch": "+0Hz",
    "output": "outputs/api-demo.wav"
  }'
```

Đọc TXT theo path trong project:

```bash
curl -X POST http://127.0.0.1:8765/tts \
  -H "Content-Type: application/json" \
  -d '{
    "text_file": "examples/script.txt",
    "output": "outputs/api-from-txt.wav"
  }'
```

Đọc JSON theo path và key:

```bash
curl -X POST http://127.0.0.1:8765/tts \
  -H "Content-Type: application/json" \
  -d '{
    "json_file": "examples/script.json",
    "json_key": "voice.parts",
    "output": "outputs/api-from-json.wav"
  }'
```

Trả trực tiếp audio WAV:

```bash
curl -X POST http://127.0.0.1:8765/tts/audio \
  -H "Content-Type: application/json" \
  -d '{"text":"Xin chào từ API local."}' \
  --output outputs/api-audio.wav
```

Phát file WAV đã tạo qua route `/audio`:

```text
http://127.0.0.1:8765/audio?path=/absolute/path/to/file.wav
```

Route `/audio` chỉ cho phép đọc file `.wav` nằm trong thư mục project.

## Voice và prosody

Voice chính thức cho tiếng Việt:

```text
vi-VN-NamMinhNeural   Male
vi-VN-HoaiMyNeural    Female
```

Default:

```text
voice = vi-VN-NamMinhNeural
rate  = -4%
pitch = +0Hz
```

Format hợp lệ:

```text
rate:  -8%, -4%, +0%, +2%, +10%
pitch: +0Hz, -2Hz, +5Hz
```

## Không giới hạn ký tự

Project không gửi toàn bộ text dài vào một request duy nhất. Text được chia theo câu/từ với chunk mặc định khoảng `1800` ký tự. Nếu gặp một token quá dài không có khoảng trắng, app vẫn chia cứng token đó thành nhiều phần nhỏ.

Kết quả cuối cùng vẫn là một file WAV duy nhất.

## Cấu trúc project

```text
.
├── run.sh                         # script chạy chính
├── pyproject.toml                  # package/dependencies
├── README.md
├── examples/
│   ├── script.txt
│   └── script.json
├── src/vntts_local/
│   ├── core.py                     # TTS engine, chunking, ffmpeg concat
│   ├── cli.py                      # CLI vntts-local / vieneu-local
│   ├── server.py                   # FastAPI + UI routes
│   ├── static/index.html           # Web UI
│   └── vieneu_runner.py            # VieNeu lab/backcompat
├── tests/
│   └── test_core.py
├── demo_voices/                    # audio demo/reference đã tạo
├── voice_projects/                 # script/notes cho các engine đã thử
└── plans/research/                 # research notes
```

## Thư mục bị ignore

Các thư mục này không push lên GitHub:

```text
.venv/
.venv-vieneu/
**/.venv/
outputs/
engines/
__pycache__/
.pytest_cache/
*.egg-info/
```

Lý do:

- `.venv` là dependency local, có thể cài lại.
- `outputs/` là file sinh ra khi chạy TTS.
- `engines/` là clone nghiên cứu bên ngoài, rất nặng và có file >100 MB.
- Repo GitHub chỉ chứa app chính, scripts, docs, tests, demo/reference nhỏ.

## Demo đã có

Demo 1 phút bằng `vi-VN-NamMinhNeural`:

```text
demo_voices/lab/edge-namminh-1m.wav
```

Các demo voice Edge khác:

```text
demo_voices/lab/edge-more-voices/
```

Các demo local engine từng thử nằm trong:

```text
demo_voices/lab/
```

## Engine local đã thử

Project chính hiện tại dùng Edge TTS vì giọng `vi-VN-NamMinhNeural` tự nhiên hơn các hướng local đã thử.

Các hướng đã thử/ghi chú:

- VieNeu custom reference
- Kani TTS Vie
- F5-TTS Vietnamese / MLX
- Gwen-TTS 0.6B
- MeloTTS Vietnamese

Script và blocker notes nằm trong `voice_projects/`.

Nếu cần cài lại VieNeu để test lab:

```bash
./run.sh install-vieneu
.venv/bin/vntts-local speak --engine vieneu --voice male --text-file examples/script.txt -o outputs/vieneu.wav
```

## Test và kiểm tra

Chạy unit test:

```bash
./run.sh test
```

Kiểm tra file WAV:

```bash
ffprobe -v error \
  -show_entries format=duration \
  -show_entries stream=codec_name,sample_rate,channels \
  -of default=noprint_wrappers=1 \
  outputs/from-txt.wav
```

Kết quả mong muốn:

```text
codec_name=pcm_s16le
sample_rate=24000
channels=1
```

## Troubleshooting

### `Edge TTS is not installed`

Chạy:

```bash
./run.sh install-edge
```

Hoặc cài lại môi trường:

```bash
rm -rf .venv
./run.sh test
```

### `ffmpeg is required`

Cài `ffmpeg`.

macOS Homebrew:

```bash
brew install ffmpeg
```

### Server đang chiếm port

```bash
./run.sh stop
PORT=8766 ./run.sh server
```

Sau đó mở:

```text
http://127.0.0.1:8766/
```

### Tạo audio lâu với text dài

Text dài sẽ được chia thành nhiều chunk. Việc tạo audio phụ thuộc số chunk và tốc độ mạng tới Edge TTS. Chờ tới khi UI báo `Đã tạo audio.`

### File picker JSON báo không tìm thấy key

Kiểm tra `JSON key`. Ví dụ:

```json
{
  "voice": {
    "parts": ["câu 1", "câu 2"]
  }
}
```

Key đúng là:

```text
voice.parts
```

## Authentication

Project **không yêu cầu API key hay token** nào:

- **Edge TTS**: Package `edge-tts` gọi trực tiếp Microsoft Edge TTS public endpoint. Không cần đăng ký, không cần key, không có rate-limit chính thức phía Microsoft nhưng nên dùng hợp lý (chunk 1800 ký tự, không spam).
- **Local server**: Server FastAPI mặc định bind `127.0.0.1:8765`, chỉ chấp nhận kết nối local và kiểm tra origin. Các tiến trình local vẫn có thể gọi API.

Tóm lại: clone repo, `./run.sh server`, mở `http://127.0.0.1:8765/` là dùng được ngay — không cần đăng ký tài khoản hay nhập key.

## Tác giả

- [trucuit](https://github.com/trucuit)

## GitHub

Repo public:

```text
https://github.com/trucuit/vntts-local
```

Remote local:

```bash
git remote -v
```

Push update:

```bash
git status
git add README.md
git commit -m "Update README"
git push
```
