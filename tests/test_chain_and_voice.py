"""Tests for Workflow 2 chaining (ZIP + .eml draft + EN/HI summary) and Sarvam voice endpoints."""

from __future__ import annotations

import base64
import email
import email.policy
import zipfile
from unittest.mock import MagicMock, patch

import pytest
from fastapi.testclient import TestClient

from context_pack import api
from context_pack.labpack import DEST
from context_pack.voice import synthesize_speech, transcribe_audio


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setattr(api, "RUNTIME", tmp_path)
    monkeypatch.setattr(api, "waiting", {})
    with TestClient(api.app, base_url="http://127.0.0.1:8000") as c:
        yield c


def _reply(client, state, value):
    res = client.post("/reply", json={"token": state["token"], "answer": value})
    assert res.status_code == 200
    return res.json()


def test_chained_zip_email_and_hindi_summary(client):
    started = client.post("/runs", json={"layout": "A", "chain": True, "lang": "hi"}).json()
    assert started["question"]["kind"] == "scope"
    preview = _reply(client, started, "y")
    assert preview["question"]["kind"] == "preview"

    chain_q = _reply(client, preview, "y")
    assert chain_q["status"] == "WAITING"
    assert chain_q["question"]["kind"] == "chain"
    assert chain_q["question"]["zip_name"] == "DEMO017_DSA_L04.zip"

    done = _reply(client, chain_q, "y")
    assert done["status"] == "COMPLETE"
    assert any("PACKAGED DEMO017_DSA_L04.zip" in m for m in done["messages"])

    out_dir = api.RUNTIME / "lab_samples/A" / DEST
    zip_path = out_dir / "DEMO017_DSA_L04.zip"
    eml_path = out_dir / "submission_draft.eml"
    sum_path = out_dir / "submission_summary.txt"
    assert zip_path.exists() and eml_path.exists() and sum_path.exists()

    with zipfile.ZipFile(zip_path, "r") as zf:
        assert set(zf.namelist()) == {"Lab04.java", "report.pdf", "output.png"}
        for name in zf.namelist():
            assert zf.read(name) == (out_dir / name).read_bytes()

    summary = sum_path.read_text(encoding="utf-8")
    assert "सबमिशन सारांश" in summary

    msg = email.message_from_bytes(eml_path.read_bytes(), policy=email.policy.default)
    assert msg["X-Unsent"] == "1"
    attachments = [p.get_filename() for p in msg.iter_attachments()]
    assert "DEMO017_DSA_L04.zip" in attachments

    for fname in ("DEMO017_DSA_L04.zip", "submission_draft.eml", "submission_summary.txt"):
        r = client.get(f"/result/A/{fname}")
        assert r.status_code == 200
        assert r.content == (out_dir / fname).read_bytes()


def test_chained_skip_keeps_verified_folder(client):
    started = client.post("/runs", json={"layout": "A", "chain": True, "lang": "en"}).json()
    preview = _reply(client, started, "y")
    chain_q = _reply(client, preview, "y")
    assert chain_q["question"]["kind"] == "chain"

    done = _reply(client, chain_q, "")
    assert done["status"] == "COMPLETE"
    out_dir = api.RUNTIME / "lab_samples/A" / DEST
    assert (out_dir / "Lab04.java").exists()
    assert not (out_dir / "DEMO017_DSA_L04.zip").exists()


def test_voice_status_endpoint(client):
    res = client.get("/voice/status")
    assert res.status_code == 200
    assert isinstance(res.json()["sarvam_configured"], bool)


def test_sarvam_stt_and_tts_mocked(monkeypatch):
    monkeypatch.setenv("SARVAM_API_KEY", "test-secret-key")

    mock_stt_resp = MagicMock(status_code=200)
    mock_stt_resp.json.return_value = {"transcript": "पुरानी रिपोर्ट चुनें", "language_code": "hi-IN"}

    mock_tts_resp = MagicMock(status_code=200)
    fake_wav = base64.b64encode(b"RIFFfakewav").decode("ascii")
    mock_tts_resp.json.return_value = {"audios": [fake_wav]}

    with patch("context_pack.voice.httpx.Client") as mock_client_cls:
        mock_client = mock_client_cls.return_value.__enter__.return_value
        mock_client.post.side_effect = [mock_stt_resp, mock_tts_resp]

        stt = transcribe_audio(b"fakeaudio", "clip.webm", "audio/webm", "hi")
        assert stt["transcript"] == "पुरानी रिपोर्ट चुनें"
        stt_call = mock_client.post.call_args_list[0]
        assert stt_call.kwargs["data"]["mode"] == "transcribe"
        assert stt_call.kwargs["headers"]["api-subscription-key"] == "test-secret-key"

        tts = synthesize_speech("नमस्ते", lang="hi")
        assert tts["audio_base64"] == fake_wav
        assert tts["audio_parts"] == [fake_wav]
        assert tts["language_code"] == "hi-IN"
        tts_call = mock_client.post.call_args_list[1]
        assert tts_call.kwargs["json"]["target_language_code"] == "hi-IN"


def _run_b(client, *answers):
    state = client.post("/runs", json={"layout": "B", "chain": True}).json()
    for answer in answers:
        state = _reply(client, state, answer)
    return state


def _outputs():
    return api.RUNTIME / "lab_samples" / "B" / DEST


def _undo():
    from context_pack.executor import undo_run, get_latest_undoable_run
    record = get_latest_undoable_run(runtime_dir=api.RUNTIME)
    result = undo_run(record["run_id"], runtime_dir=api.RUNTIME, confirm=lambda _: True)
    assert not result["errors"]


@pytest.mark.parametrize("source", [True, False])
def test_edit_during_chain_stops_packaging(client, source):
    state = _run_b(client, "y", "2", "y")
    assert state["question"]["kind"] == "chain"
    target = (api.RUNTIME / "lab_samples/B/Downloads/Lab04_report_v2.pdf"
              if source else _outputs() / "report.pdf")
    target.write_bytes(b"edited")
    assert _reply(client, state, "y")["status"] == "FAILED"
    assert not list(_outputs().glob("*.zip"))


@pytest.mark.parametrize("package", ["", "y"])
def test_archive_and_undo_chain(client, package):
    assert _run_b(client, "y", "2", "y", "y")["status"] == "COMPLETE"
    def contents():
        return {p.name: p.read_bytes() for p in _outputs().glob("*")}
    original = contents()
    assert len(original) == 6
    state = _run_b(client, "y", "1", "y", "REPLACE")
    assert state["question"]["archive"]
    assert _reply(client, state, "")["status"] == "CANCEL"
    assert contents() == original
    assert _run_b(client, "y", "1", "y", "REPLACE", "REPLACE", package)["status"] == "COMPLETE"
    assert len(contents()) == (6 if package else 3)
    assert contents()["report.pdf"] != original["report.pdf"]
    if package:
        with zipfile.ZipFile(_outputs() / "DEMO017_DSA_L04.zip") as z:
            assert z.read("report.pdf") == contents()["report.pdf"]
    else:
        assert client.get("/result/B/DEMO017_DSA_L04.zip").status_code == 404
    _undo()
    assert contents() == original
    _undo()
    assert not contents()


def test_repackage_protects_existing_and_respects_edits(client):
    _run_b(client, "y", "2", "y", "y")
    draft = _outputs() / "submission_draft.eml"
    draft.write_bytes(b"my draft")
    state = _run_b(client, "y", "2")
    assert draft.name in state["question"]["existing"]
    assert _reply(client, state, "y")["status"] == "COMPLETE"
    _undo()
    assert draft.read_bytes() == b"my draft"
    with pytest.raises(ValueError, match="changed"):
        _undo()
