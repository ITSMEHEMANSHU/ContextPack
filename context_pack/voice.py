"""Sarvam AI voice integration (Saaras STT + Bulbul TTS) using httpx.

Reads SARVAM_API_KEY from `.env` or environment variables.
Never logs, returns, or exposes the API key.
"""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any

import httpx
from dotenv import load_dotenv

BASE = Path(__file__).resolve().parents[1]
SARVAM_BASE_URL = "https://api.sarvam.ai"
DEFAULT_STT_MODEL = "saaras:v4"
DEFAULT_TTS_MODEL = "bulbul:v4-flash"
DEFAULT_TTS_SPEAKER = "ishita_enhi_companion"

LANG_MAP: dict[str, str] = {
    "en": "en-IN",
    "hi": "hi-IN",
    "mr": "mr-IN",
    "en-IN": "en-IN",
    "hi-IN": "hi-IN",
    "mr-IN": "mr-IN",
}


def _get_sarvam_key() -> str:
    load_dotenv(BASE / ".env")
    return (os.getenv("SARVAM_API_KEY") or "").strip()


def has_sarvam_key() -> bool:
    """Return True if a non-empty SARVAM_API_KEY is configured."""
    key = _get_sarvam_key()
    return bool(key and key != "your_sarvam_key_here")


def _resolve_lang(lang: str | None) -> str:
    if not lang:
        return "hi-IN"
    return LANG_MAP.get(lang.strip(), "en-IN")


def transcribe_audio(
    audio_bytes: bytes,
    filename: str = "recording.webm",
    content_type: str = "audio/webm",
    language_code: str | None = None,
) -> dict[str, Any]:
    """Transcribe short audio (<=30s) via Sarvam AI Saaras STT."""
    api_key = _get_sarvam_key()
    if not api_key or api_key == "your_sarvam_key_here":
        raise RuntimeError("SARVAM_API_KEY is not configured in .env.")
    if not audio_bytes:
        raise ValueError("Audio recording is empty.")
    if len(audio_bytes) > 10 * 1024 * 1024:
        raise ValueError("Audio file exceeds the 10 MB limit.")

    data: dict[str, str] = {"model": DEFAULT_STT_MODEL, "mode": "transcribe"}
    if language_code and language_code in LANG_MAP:
        data["language_code"] = LANG_MAP[language_code]

    headers = {"api-subscription-key": api_key}
    files = {"file": (filename or "recording.webm", audio_bytes, content_type or "audio/webm")}

    try:
        with httpx.Client(timeout=30.0) as client:
            response = client.post(
                f"{SARVAM_BASE_URL}/speech-to-text",
                headers=headers,
                data=data,
                files=files,
            )
    except httpx.HTTPError as exc:
        raise RuntimeError(f"Could not reach Sarvam STT service: {exc}") from exc

    if response.status_code >= 400:
        raise RuntimeError(f"Sarvam STT failed (HTTP {response.status_code}). Check key and audio format.")

    payload = response.json()
    transcript = (payload.get("transcript") or "").strip()
    return {
        "transcript": transcript,
        "language_code": payload.get("language_code") or (LANG_MAP.get(language_code or "", "unknown")),
        "model": DEFAULT_STT_MODEL,
    }


def synthesize_speech(
    text: str,
    lang: str = "hi",
    speaker: str = DEFAULT_TTS_SPEAKER,
) -> dict[str, Any]:
    """Synthesize Hindi/English speech via Sarvam AI Bulbul TTS."""
    api_key = _get_sarvam_key()
    if not api_key or api_key == "your_sarvam_key_here":
        raise RuntimeError("SARVAM_API_KEY is not configured in .env.")

    cleaned = (text or "").strip()
    if not cleaned:
        raise ValueError("Text for speech synthesis is empty.")
    if len(cleaned) > 1500:
        cleaned = cleaned[:1500]

    target_lang = _resolve_lang(lang)
    headers = {
        "api-subscription-key": api_key,
        "Content-Type": "application/json",
    }
    body = {
        "text": cleaned,
        "target_language_code": target_lang,
        "model": DEFAULT_TTS_MODEL,
        "speaker": speaker,
        "pace": 1.0,
    }

    try:
        with httpx.Client(timeout=30.0) as client:
            response = client.post(
                f"{SARVAM_BASE_URL}/text-to-speech",
                headers=headers,
                json=body,
            )
    except httpx.HTTPError as exc:
        raise RuntimeError(f"Could not reach Sarvam TTS service: {exc}") from exc

    if response.status_code >= 400:
        raise RuntimeError(f"Sarvam TTS failed (HTTP {response.status_code}). Check key, model, and speaker.")

    payload = response.json()
    audios = payload.get("audios") or []
    if not audios:
        raise RuntimeError("Sarvam TTS returned no audio data.")

    return {
        "audio_base64": audios[0],
        "audio_parts": audios,
        "mime_type": "audio/wav",
        "language_code": target_lang,
        "model": DEFAULT_TTS_MODEL,
    }
