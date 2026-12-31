"""Text-to-speech adapters for OpenAI and Gemini."""
from __future__ import annotations
import base64
import json
import os
import wave
import io
from pathlib import Path
from urllib.parse import quote
from urllib.request import Request, urlopen
from urllib.error import HTTPError, URLError
from .ai_text import AIProviderError


def generate_speech(text: str, output: str | Path, *, provider: str | None = None,
                    voice: str | None = None, model: str | None = None,
                    timeout: float = 120.0, instructions: str | None = None) -> Path:
    if not isinstance(text, str) or not text.strip():
        raise ValueError("speech text must not be empty")
    selected = (provider or os.getenv("AI_PROVIDER", "openai")).lower()
    if selected == "openai":
        key = os.getenv("OPENAI_API_KEY")
        if not key:
            raise AIProviderError("OPENAI_API_KEY is not configured")
        payload = {"model": model or os.getenv("OPENAI_TTS_MODEL", "gpt-4o-mini-tts"),
                   "voice": voice or os.getenv("OPENAI_TTS_VOICE", "alloy"),
                   "input": text, "response_format": "mp3"}
        if instructions:
            payload["instructions"] = instructions
        url = "https://api.openai.com/v1/audio/speech"
        headers = {"Authorization": f"Bearer {key}", "Content-Type": "application/json"}
    elif selected == "gemini":
        key = os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY")
        if not key:
            raise AIProviderError("GEMINI_API_KEY (or GOOGLE_API_KEY) is not configured")
        chosen = model or os.getenv("GEMINI_TTS_MODEL", "gemini-2.5-flash-preview-tts")
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{quote(chosen, safe='')}:generateContent?key={quote(key, safe='')}"
        payload = {"contents": [{"parts": [{"text": text}]}],
                   "generationConfig": {"responseModalities": ["AUDIO"],
                       "speechConfig": {"voiceConfig": {"prebuiltVoiceConfig": {
                           "voiceName": voice or os.getenv("GEMINI_TTS_VOICE", "Kore")}}}}}
        headers = {"Content-Type": "application/json"}
    else:
        raise ValueError("provider must be 'openai' or 'gemini'")
    request = Request(url, data=json.dumps(payload, ensure_ascii=False).encode(),
                      headers=headers, method="POST")
    try:
        with urlopen(request, timeout=timeout) as response:
            raw = response.read()
            if selected == "openai":
                audio_bytes = raw
            else:
                result = json.loads(raw.decode("utf-8"))
                encoded = next((part.get("inlineData", {}).get("data") or
                                part.get("inline_data", {}).get("data")
                                for candidate in result.get("candidates", [])
                                for part in candidate.get("content", {}).get("parts", [])
                                if part.get("inlineData") or part.get("inline_data")), None)
                if not encoded:
                    raise AIProviderError("Gemini returned no audio data")
                pcm = base64.b64decode(encoded)
                wav_buffer = io.BytesIO()
                with wave.open(wav_buffer, "wb") as wav:
                    wav.setnchannels(1); wav.setsampwidth(2); wav.setframerate(24000)
                    wav.writeframes(pcm)
                audio_bytes = wav_buffer.getvalue()
    except HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="replace")[:1000]
        raise AIProviderError(f"{selected} speech API HTTP {exc.code}: {detail}") from exc
    except (URLError, TimeoutError, json.JSONDecodeError, ValueError) as exc:
        if isinstance(exc, AIProviderError):
            raise
        raise AIProviderError(f"{selected} speech generation failed: {exc}") from exc
    if not audio_bytes:
        raise AIProviderError(f"{selected} returned empty audio")
    target = Path(output)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(audio_bytes)
    return target
