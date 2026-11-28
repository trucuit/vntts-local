from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from vntts_local import server
from vntts_local.core import SpeechResult


@pytest.fixture
def client(monkeypatch, tmp_path):
    monkeypatch.setattr(server, "PROJECT_DIR", tmp_path)
    with TestClient(server.app, base_url="http://127.0.0.1:8765", client=("127.0.0.1", 12345)) as client:
        yield client


def test_blocks_remote_origin_and_dns_rebinding(client):
    assert client.get("/health", headers={"host": "attacker.example"}).status_code == 403
    assert client.post("/tts", headers={"origin": "http://127.0.0.1:1234"}, json={"text": "hi"}).status_code == 403


def test_blocks_remote_clients():
    with TestClient(server.app, base_url="http://127.0.0.1:8765", client=("192.0.2.1", 12345)) as client:
        assert client.get("/health").status_code == 403


def test_rejects_symlink_after_output_suffix_change(client, tmp_path):
    outside = tmp_path.parent / "outside.wav"
    (tmp_path / "target.wav").symlink_to(outside)
    response = client.post("/tts", json={"text": "hello", "output": str(tmp_path / "target.txt")})
    assert response.status_code == 403
    assert not outside.exists()


def test_limits_body_and_uses_project_output(client, monkeypatch, tmp_path):
    assert client.post("/tts", content=b"x" * (server.MAX_REQUEST_BYTES + 1)).status_code == 413
    def synthesize(text, output, **kwargs):
        return SpeechResult(text, Path(output))
    monkeypatch.setattr(server, "synthesize_speech", synthesize)
    response = client.post("/tts", json={"text": "hello"})
    assert response.status_code == 200
    assert Path(response.json()["output_path"]).parent == tmp_path / "outputs"
