from __future__ import annotations

from pathlib import Path
from typing import Optional
import logging
import ipaddress
from threading import BoundedSemaphore
from urllib.parse import urlsplit

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse, JSONResponse
from pydantic import BaseModel, Field

from .core import (
    DEFAULT_ENGINE,
    DEFAULT_PITCH,
    DEFAULT_RATE,
    DEFAULT_VOICE,
    EDGE_VOICES,
    load_text_from_file,
    load_text_from_json,
    synthesize_speech,
    validate_text,
    resolve_output_path,
)


PROJECT_DIR = Path(__file__).resolve().parents[2]
STATIC_DIR = Path(__file__).resolve().parent / "static"
MAX_TEXT_BYTES = 100_000
MAX_REQUEST_BYTES = 120_000
SYNTHESIS_SLOTS = BoundedSemaphore(2)
logger = logging.getLogger(__name__)


class TTSRequest(BaseModel):
    text: Optional[str] = Field(default=None, min_length=1, max_length=MAX_TEXT_BYTES)
    text_file: Optional[str] = Field(default=None, description="Read text from a TXT file on this machine.")
    json_file: Optional[str] = Field(default=None, description="Read text from a JSON file on this machine.")
    json_key: str = Field(default="text", description="Dot path to text in JSON. Defaults to text.")
    output: Optional[str] = Field(
        default=None,
        description="Optional output WAV path. Defaults to outputs/speech-*.wav.",
    )
    engine: str = Field(default=DEFAULT_ENGINE, pattern="^(edge|vieneu)$", description="TTS engine. Defaults to edge.")
    voice: str = Field(default=DEFAULT_VOICE, description="Edge voice. Defaults to vi-VN-NamMinhNeural.")
    rate: str = Field(default=DEFAULT_RATE, description="Edge speaking rate, for example -4%, +0%, +8%.")
    pitch: str = Field(default=DEFAULT_PITCH, description="Edge pitch, for example +0Hz, -2Hz, +5Hz.")


class TTSResponse(BaseModel):
    text: str
    output_path: str


app = FastAPI(title="Vietnamese TTS NamMinh", version="0.1.0")


def _local_host(host: str | None) -> bool:
    if not host:
        return False
    if host.lower() == "localhost":
        return True
    try:
        return ipaddress.ip_address(host).is_loopback
    except ValueError:
        return False


@app.middleware("http")
async def local_only(request: Request, call_next):
    try:
        host = urlsplit("http://" + request.headers.get("host", "")).hostname
        origin = request.headers.get("origin")
        parsed_origin = urlsplit(origin) if origin else None
    except ValueError:
        return JSONResponse(status_code=400, content={"detail": "Invalid host or origin."})
    if not request.client or not _local_host(request.client.host) or not _local_host(host):
        return JSONResponse(status_code=403, content={"detail": "Local access only."})
    if parsed_origin and (parsed_origin.scheme != request.url.scheme or
                          parsed_origin.netloc.lower() != request.headers.get("host", "").lower()):
        return JSONResponse(status_code=403, content={"detail": "Same origin required."})
    if request.method == "POST":
        content_length = request.headers.get("content-length")
        if content_length:
            try:
                if int(content_length) > MAX_REQUEST_BYTES or int(content_length) < 0:
                    return JSONResponse(status_code=413, content={"detail": "Request too large."})
            except ValueError:
                return JSONResponse(status_code=400, content={"detail": "Invalid content length."})
        body = bytearray()
        async for chunk in request.stream():
            body.extend(chunk)
            if len(body) > MAX_REQUEST_BYTES:
                return JSONResponse(status_code=413, content={"detail": "Request too large."})
        request._body = bytes(body)
    return await call_next(request)


@app.get("/")
def index() -> FileResponse:
    return FileResponse(STATIC_DIR / "index.html")


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/voices")
def voices() -> dict[str, object]:
    return {"default": DEFAULT_VOICE, "voices": EDGE_VOICES}


@app.get("/audio")
def audio(path: str) -> FileResponse:
    audio_path = Path(path).expanduser().resolve()
    try:
        audio_path.relative_to(PROJECT_DIR)
    except ValueError as exc:
        raise HTTPException(status_code=403, detail="Audio path must be inside the project directory.") from exc

    if not audio_path.exists() or audio_path.suffix.lower() != ".wav":
        raise HTTPException(status_code=404, detail="Audio file not found.")

    return FileResponse(audio_path, media_type="audio/wav", filename=audio_path.name)


def _validate_sandbox_path(raw_path: str, label: str) -> str:
    resolved = Path(raw_path).expanduser().resolve()
    try:
        resolved.relative_to(PROJECT_DIR)
    except ValueError as exc:
        raise PermissionError(f"{label} must be inside the project directory.") from exc
    return str(resolved)


def resolve_request_text(request: TTSRequest) -> str:
    if request.text_file:
        safe_text_file = _validate_sandbox_path(request.text_file, "text_file")
        if Path(safe_text_file).stat().st_size > MAX_TEXT_BYTES:
            raise ValueError("Input file is too large.")
        return load_text_from_file(safe_text_file)
    if request.json_file:
        safe_json_file = _validate_sandbox_path(request.json_file, "json_file")
        if Path(safe_json_file).stat().st_size > MAX_TEXT_BYTES:
            raise ValueError("Input file is too large.")
        return load_text_from_json(safe_json_file, request.json_key)
    if request.text:
        return validate_text(request.text)
    raise ValueError("Provide text, text_file, or json_file.")


def _safe_output(output: Optional[str]) -> str:
    path = resolve_output_path(output, PROJECT_DIR / "outputs")
    return _validate_sandbox_path(str(path), "output")


def _synthesize_request(request: TTSRequest):
    if not SYNTHESIS_SLOTS.acquire(blocking=False):
        raise HTTPException(status_code=429, detail="Too many synthesis requests.")
    try:
        text = resolve_request_text(request)
        if len(text.encode("utf-8")) > MAX_TEXT_BYTES:
            raise ValueError("Input text is too large.")
        return synthesize_speech(text, output=_safe_output(request.output), voice=request.voice,
                                 engine=request.engine, rate=request.rate, pitch=request.pitch)
    finally:
        SYNTHESIS_SLOTS.release()


@app.post("/tts", response_model=TTSResponse)
def synthesize(request: TTSRequest) -> TTSResponse:
    try:
        result = _synthesize_request(request)
    except HTTPException:
        raise
    except PermissionError as exc:
        raise HTTPException(status_code=403, detail="Path outside project directory.") from exc
    except (ValueError, FileNotFoundError) as exc:
        raise HTTPException(status_code=400, detail="Invalid input.") from exc
    except Exception as exc:
        logger.exception("Synthesis failed")
        raise HTTPException(status_code=500, detail="Synthesis failed.") from exc

    return TTSResponse(text=result.text, output_path=str(result.output_path))


@app.post("/tts/audio")
def synthesize_audio(request: TTSRequest) -> FileResponse:
    try:
        result = _synthesize_request(request)
    except HTTPException:
        raise
    except PermissionError as exc:
        raise HTTPException(status_code=403, detail="Path outside project directory.") from exc
    except (ValueError, FileNotFoundError) as exc:
        raise HTTPException(status_code=400, detail="Invalid input.") from exc
    except Exception as exc:
        logger.exception("Synthesis failed")
        raise HTTPException(status_code=500, detail="Synthesis failed.") from exc

    path = Path(result.output_path)
    return FileResponse(path, media_type="audio/wav", filename=path.name)
