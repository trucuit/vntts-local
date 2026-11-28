#!/usr/bin/env bash
set -euo pipefail

PROJECT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PYTHON_BIN="${PYTHON_BIN:-$(command -v python3.11 || command -v python3)}"
VENV_DIR="$PROJECT_DIR/.venv"
EDGE_VENV_DIR="$PROJECT_DIR/voice_projects/edge-tts/.venv"
PORT="${PORT:-8765}"
HOST="${HOST:-127.0.0.1}"
SCREEN_NAME="${SCREEN_NAME:-vieneu-local}"
DEFAULT_EDGE_VOICE="${EDGE_VOICE:-vi-VN-NamMinhNeural}"
DEFAULT_EDGE_RATE="${EDGE_RATE:--4%}"
DEFAULT_EDGE_PITCH="${EDGE_PITCH:-+0Hz}"

cd "$PROJECT_DIR"

ensure_venv() {
  if [[ ! -x "$VENV_DIR/bin/python" ]]; then
    "$PYTHON_BIN" -m venv "$VENV_DIR"
  fi

  if [[ ! -x "$VENV_DIR/bin/vntts-local" ]] || ! "$VENV_DIR/bin/python" -c "import vntts_local, edge_tts" >/dev/null 2>&1; then
    "$VENV_DIR/bin/python" -m pip install --upgrade pip setuptools wheel
    "$VENV_DIR/bin/python" -m pip install -e ".[dev]"
  fi
}

ensure_vieneu_venv() {
  if [[ ! -x "$PROJECT_DIR/.venv-vieneu/bin/python" ]]; then
    "$PYTHON_BIN" -m venv "$PROJECT_DIR/.venv-vieneu"
    "$PROJECT_DIR/.venv-vieneu/bin/python" -m pip install --upgrade pip setuptools wheel
  fi

  if ! "$PROJECT_DIR/.venv-vieneu/bin/python" -c "import vieneu" >/dev/null 2>&1; then
    "$PROJECT_DIR/.venv-vieneu/bin/python" -m pip install --no-cache-dir "vieneu==2.4.3"
  fi
}

ensure_edge_venv() {
  if [[ ! -x "$EDGE_VENV_DIR/bin/edge-tts" ]]; then
    "$PYTHON_BIN" -m venv "$EDGE_VENV_DIR"
    "$EDGE_VENV_DIR/bin/python" -m pip install --upgrade pip setuptools wheel
    "$EDGE_VENV_DIR/bin/python" -m pip install edge-tts
  fi
}

usage() {
  cat <<EOF
Usage:
  ./run.sh                         Read examples/script.txt -> outputs/from-txt.wav with vi-VN-NamMinhNeural
  ./run.sh json [file] [key] [out] [voice] [rate] [pitch]
                                   Read text from JSON file
  ./run.sh txt [file] [out] [voice] [rate] [pitch]
                                   Read text from TXT file
  ./run.sh text "text" [out] [voice] [rate] [pitch]
                                   Read direct text
  ./run.sh edge [file] [out] [rate] [pitch]
                                   Read TXT using Microsoft Edge online TTS
  ./run.sh server                  Start API server in screen
  ./run.sh stop                    Stop API server
  ./run.sh status                  Check API server status
  ./run.sh voices                  List available Vietnamese Edge voices
  ./run.sh install-edge            Install Microsoft Edge TTS dependency
  ./run.sh install-vieneu          Install the natural VieNeu engine
  ./run.sh test                    Run pytest

Examples:
  ./run.sh json examples/script.json text outputs/from-json.wav vi-VN-NamMinhNeural -4% +0Hz
  ./run.sh txt examples/script.txt outputs/from-txt.wav
  ./run.sh txt examples/script.txt outputs/namminh-slower.wav vi-VN-NamMinhNeural -8% +0Hz
  ./run.sh txt examples/script.txt outputs/hoaimy.wav vi-VN-HoaiMyNeural -4% +0Hz
  ./run.sh edge examples/script.txt outputs/edge-namminh.wav -4% +0Hz
  ./run.sh json examples/script.json voice.parts outputs/from-json-parts.wav
  ./run.sh text "Xin chào từ local TTS" outputs/text.wav
EOF
}

run_json() {
  local json_file="${1:-examples/script.json}"
  local json_key="${2:-text}"
  local output="${3:-outputs/from-json.wav}"
  local voice="${4:-$DEFAULT_EDGE_VOICE}"
  local rate="${5:-$DEFAULT_EDGE_RATE}"
  local pitch="${6:-$DEFAULT_EDGE_PITCH}"

  ensure_venv
  echo "Input JSON: $json_file"
  echo "JSON key: $json_key"
  echo "Voice: $voice"
  echo "Rate: $rate"
  echo "Pitch: $pitch"
  echo "Output: $output"
  "$VENV_DIR/bin/vieneu-local" speak \
    --json-file "$json_file" \
    --json-key "$json_key" \
    --voice "$voice" \
    --rate="$rate" \
    --pitch="$pitch" \
    -o "$output"
}

run_txt() {
  local text_file="${1:-examples/script.txt}"
  local output="${2:-outputs/from-txt.wav}"
  local voice="${3:-$DEFAULT_EDGE_VOICE}"
  local rate="${4:-$DEFAULT_EDGE_RATE}"
  local pitch="${5:-$DEFAULT_EDGE_PITCH}"

  ensure_venv
  echo "Input TXT: $text_file"
  echo "Voice: $voice"
  echo "Rate: $rate"
  echo "Pitch: $pitch"
  echo "Output: $output"
  "$VENV_DIR/bin/vieneu-local" speak \
    --text-file "$text_file" \
    --voice "$voice" \
    --rate="$rate" \
    --pitch="$pitch" \
    -o "$output"
}

run_text() {
  local text="${1:-}"
  local output="${2:-outputs/from-text.wav}"
  local voice="${3:-$DEFAULT_EDGE_VOICE}"
  local rate="${4:-$DEFAULT_EDGE_RATE}"
  local pitch="${5:-$DEFAULT_EDGE_PITCH}"

  if [[ -z "$text" ]]; then
    echo "Error: missing text." >&2
    usage
    exit 1
  fi

  ensure_venv
  "$VENV_DIR/bin/vieneu-local" speak "$text" --voice "$voice" --rate="$rate" --pitch="$pitch" -o "$output"
}

run_edge() {
  local text_file="${1:-examples/script.txt}"
  local output="${2:-outputs/edge-namminh.wav}"
  local rate="${3:--4%}"
  local pitch="${4:-+0Hz}"
  local voice="$DEFAULT_EDGE_VOICE"

  if ! command -v ffmpeg >/dev/null 2>&1; then
    echo "Error: ffmpeg is required to convert Edge MP3 to WAV." >&2
    exit 1
  fi

  ensure_edge_venv
  mkdir -p "$(dirname "$output")"

  local temp_mp3
  temp_mp3="$(mktemp -t edge-tts-XXXXXX.mp3)"
  trap 'rm -f "$temp_mp3"' RETURN

  echo "Input TXT: $text_file"
  echo "Voice: $voice"
  echo "Rate: $rate"
  echo "Pitch: $pitch"
  echo "Output: $output"

  "$EDGE_VENV_DIR/bin/edge-tts" \
    --file "$text_file" \
    --voice "$voice" \
    --rate="$rate" \
    --pitch="$pitch" \
    --write-media "$temp_mp3"

  ffmpeg -y -loglevel error -i "$temp_mp3" -ar 24000 -ac 1 "$output"
  echo "$(cd "$(dirname "$output")" && pwd)/$(basename "$output")"
}

start_server() {
  ensure_venv

  if lsof -iTCP:"$PORT" -sTCP:LISTEN -n -P >/dev/null 2>&1; then
    echo "Server already running: http://$HOST:$PORT"
    return 0
  fi

  screen -dmS "$SCREEN_NAME" bash -lc \
    "cd '$PROJECT_DIR' && '$VENV_DIR/bin/python' -m uvicorn vntts_local.server:app --host '$HOST' --port '$PORT' > /tmp/vieneu-local-uvicorn.log 2>&1"

  sleep 2
  curl -fsS "http://$HOST:$PORT/health" >/dev/null
  echo "Server running: http://$HOST:$PORT"
}

stop_server() {
  screen -S "$SCREEN_NAME" -X quit >/dev/null 2>&1 || true
  local pids
  pids="$(lsof -tiTCP:"$PORT" -sTCP:LISTEN 2>/dev/null || true)"
  if [[ -n "$pids" ]]; then
    kill $pids >/dev/null 2>&1 || true
  fi
  for _ in {1..20}; do
    if ! lsof -iTCP:"$PORT" -sTCP:LISTEN -n -P >/dev/null 2>&1; then
      break
    fi
    sleep 0.2
  done
  echo "Server stopped."
}

status_server() {
  if curl -fsS "http://$HOST:$PORT/health" >/dev/null 2>&1; then
    echo "Server healthy: http://$HOST:$PORT"
  else
    echo "Server not running."
    exit 1
  fi
}

case "${1:-txt}" in
  json)
    shift || true
    run_json "$@"
    ;;
  txt)
    shift || true
    run_txt "$@"
    ;;
  text)
    shift || true
    run_text "$@"
    ;;
  edge)
    shift || true
    run_edge "$@"
    ;;
  server)
    start_server
    ;;
  stop)
    stop_server
    ;;
  status)
    status_server
    ;;
  voices)
    ensure_venv
    "$VENV_DIR/bin/vieneu-local" voices
    ;;
  install-edge)
    ensure_venv
    ensure_edge_venv
    echo "Edge TTS installed:"
    echo "  CLI: $VENV_DIR/bin/edge-tts"
    echo "  Lab CLI: $EDGE_VENV_DIR/bin/edge-tts"
    ;;
  install-vieneu)
    ensure_vieneu_venv
    echo "VieNeu installed: $PROJECT_DIR/.venv-vieneu"
    ;;
  test)
    ensure_venv
    "$VENV_DIR/bin/python" -m pytest -q
    ;;
  help|-h|--help)
    usage
    ;;
  *)
    echo "Error: unknown command: $1" >&2
    usage
    exit 1
    ;;
esac
