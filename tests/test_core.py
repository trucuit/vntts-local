from pathlib import Path

import pytest

from vntts_local.core import (
    EdgeSubprocessTTS,
    _sanitize_edge_chunk,
    load_text_from_file,
    load_text_from_json,
    resolve_output_path,
    split_text_for_tts,
    validate_edge_prosody,
    validate_text,
)


def test_validate_text_normalizes_whitespace() -> None:
    assert validate_text("  xin   chào   bạn  ") == "xin chào bạn"


def test_validate_text_rejects_empty_text() -> None:
    with pytest.raises(ValueError):
        validate_text("   ")


def test_resolve_output_path_adds_wav_suffix() -> None:
    assert resolve_output_path("outputs/demo").suffix == ".wav"


def test_resolve_output_path_uses_default_directory() -> None:
    path = resolve_output_path(None)
    assert path.parent == Path("outputs")
    assert path.suffix == ".wav"


def test_load_text_from_json_default_key(tmp_path: Path) -> None:
    json_file = tmp_path / "script.json"
    json_file.write_text('{"text":"  xin   chào từ json  "}', encoding="utf-8")

    assert load_text_from_json(str(json_file)) == "xin chào từ json"


def test_load_text_from_json_nested_key_and_list(tmp_path: Path) -> None:
    json_file = tmp_path / "script.json"
    json_file.write_text(
        '{"voice":{"parts":["xin chào", "đây là file json"]}}',
        encoding="utf-8",
    )

    assert load_text_from_json(str(json_file), "voice.parts") == "xin chào đây là file json"


def test_load_text_from_file(tmp_path: Path) -> None:
    text_file = tmp_path / "script.txt"
    text_file.write_text("  xin chào\n\nđây là file txt  ", encoding="utf-8")

    assert load_text_from_file(str(text_file)) == "xin chào đây là file txt"


def test_split_text_for_tts_keeps_chunks_under_limit() -> None:
    text = "Câu một rất ngắn. " * 80

    chunks = split_text_for_tts(text, max_chars=220)

    assert len(chunks) > 1
    assert all(len(chunk) <= 220 for chunk in chunks)
    assert " ".join(chunks) == validate_text(text)


def test_split_text_for_tts_hard_splits_very_long_token() -> None:
    text = "x" * 520

    chunks = split_text_for_tts(text, max_chars=200)

    assert [len(chunk) for chunk in chunks] == [200, 200, 120]
    assert "".join(chunks) == text


def test_validate_edge_prosody_accepts_edge_format() -> None:
    assert validate_edge_prosody("-4%", "+0Hz") == ("-4%", "+0Hz")


def test_validate_edge_prosody_rejects_bad_format() -> None:
    with pytest.raises(ValueError):
        validate_edge_prosody("slow", "+0Hz")


def test_sanitize_edge_chunk_preserves_english_acronyms() -> None:
    out = _sanitize_edge_chunk("Dùng ESLint, API, BGM và DIY cho dự án")
    assert out == "Dùng ESLint, API, BGM và DIY cho dự án."
    assert "nhạc nền" not in out
    assert "thủ công" not in out


@pytest.mark.parametrize(
    "change",
    [{}, {"text": "Hai."}, {"voice": "vi-VN-HoaiMyNeural"}, {"rate": "+0%"}, {"pitch": "+5Hz"}],
)
def test_edge_resume_reuses_chunks_only_for_identical_input(tmp_path, monkeypatch, change) -> None:
    tts = EdgeSubprocessTTS.__new__(EdgeSubprocessTTS)
    tts.project_dir = tmp_path
    synthesized: list[str] = []

    def fake_synthesize(text, *, voice, rate, pitch, temp_dir, index):
        synthesized.append(text)
        wav = temp_dir / f"chunk-{index:03d}.wav"
        wav.write_bytes(b"x" * 2048)
        return wav

    def interrupted(*args):
        raise RuntimeError("interrupted")

    monkeypatch.setattr(tts, "_synthesize_chunk", fake_synthesize)
    monkeypatch.setattr(tts, "_concat_wavs", interrupted)
    request = {"text": "Một.", "output": str(tmp_path / "a.wav"), "voice": "vi-VN-NamMinhNeural",
               "rate": "-4%", "pitch": "+0Hz"}
    for call in (request, {**request, **change}):
        with pytest.raises(RuntimeError, match="interrupted"):
            tts.speak(**call)

    assert len(synthesized) == (2 if change else 1)
