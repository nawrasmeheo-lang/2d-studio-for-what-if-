"""Small provider-neutral text generation client for OpenAI and Gemini.

API keys are read from environment variables and are never written to disk.
Uses the Python standard library only.
"""
from __future__ import annotations

import json
import os
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


class AIProviderError(RuntimeError):
    """Raised when an AI provider is unavailable or returns an invalid response."""


def available_providers() -> dict[str, bool]:
    """Return whether provider credentials are configured (without exposing them)."""
    return {
        "openai": bool(os.getenv("OPENAI_API_KEY")),
        "gemini": bool(os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY")),
    }


def _post_json(url: str, payload: dict, headers: dict[str, str], timeout: float) -> dict:
    data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    request = Request(url, data=data, headers={**headers, "Content-Type": "application/json"}, method="POST")
    try:
        with urlopen(request, timeout=timeout) as response:
            result = json.loads(response.read().decode("utf-8"))
    except HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="replace")[:1200]
        raise AIProviderError(f"AI provider HTTP {exc.code}: {detail}") from exc
    except (URLError, TimeoutError, json.JSONDecodeError) as exc:
        raise AIProviderError(f"AI provider connection failed: {exc}") from exc
    if not isinstance(result, dict):
        raise AIProviderError("AI provider returned an unexpected response")
    return result


def generate_text(
    prompt: str,
    *,
    provider: str | None = None,
    api_key: str | None = None,
    model: str | None = None,
    timeout: float = 60.0,
) -> str:
    """Generate text using OpenAI or Gemini.

    provider defaults to AI_PROVIDER (openai/gemini). Keys default to
    OPENAI_API_KEY or GEMINI_API_KEY (GOOGLE_API_KEY is also accepted).
    """
    if not isinstance(prompt, str) or not prompt.strip():
        raise ValueError("prompt must be a non-empty string")
    selected = (provider or os.getenv("AI_PROVIDER", "openai")).strip().lower()
    if selected == "openai":
        key = api_key or os.getenv("OPENAI_API_KEY")
        if not key:
            raise AIProviderError("OPENAI_API_KEY is not configured")
        payload = {
            "model": model or os.getenv("OPENAI_MODEL", "gpt-4.1-mini"),
            "input": prompt,
        }
        result = _post_json(
            "https://api.openai.com/v1/responses",
            payload,
            {"Authorization": f"Bearer {key}"},
            timeout,
        )
        text_parts = []
        for item in result.get("output", []):
            for part in item.get("content", []):
                if part.get("type") == "output_text" and isinstance(part.get("text"), str):
                    text_parts.append(part["text"])
        text = "\n".join(text_parts).strip()
    elif selected == "gemini":
        key = api_key or os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY")
        if not key:
            raise AIProviderError("GEMINI_API_KEY (or GOOGLE_API_KEY) is not configured")
        chosen_model = model or os.getenv("GEMINI_MODEL", "gemini-2.5-flash")
        from urllib.parse import quote
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{quote(chosen_model, safe='')}:generateContent?key={quote(key, safe='')}"
        result = _post_json(
            url,
            {"contents": [{"parts": [{"text": prompt}]}]},
            {},
            timeout,
        )
        text_parts = [
            part["text"]
            for candidate in result.get("candidates", [])
            for part in candidate.get("content", {}).get("parts", [])
            if isinstance(part.get("text"), str)
        ]
        text = "\n".join(text_parts).strip()
    else:
        raise ValueError("provider must be 'openai' or 'gemini'")
    if not text:
        raise AIProviderError(f"{selected} returned no text")
    return text


def generate_json(prompt: str, **kwargs) -> dict:
    """Generate and decode a JSON object; rejects non-object responses."""
    raw = generate_text(prompt, **kwargs).strip()
    if raw.startswith("```"):
        raw = raw.split("\n", 1)[-1]
        if raw.endswith("```"):
            raw = raw[:-3].strip()
        if raw.lower().startswith("json"):
            raw = raw[4:].strip()
    try:
        value = json.loads(raw)
    except json.JSONDecodeError as exc:
        raise AIProviderError(f"AI response was not valid JSON: {exc}") from exc
    if not isinstance(value, dict):
        raise AIProviderError("AI response must be a JSON object")
    return value

def analyze_image_json(image_path: str, prompt: str, *, provider: str | None = None,
                       model: str | None = None, timeout: float = 90.0) -> dict:
    """Ask a vision-capable text model to extract structured data from an image."""
    from pathlib import Path
    import base64
    path = Path(image_path)
    if not path.is_file():
        raise FileNotFoundError(path)
    suffix = path.suffix.lower()
    mime = {".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg",
            ".webp": "image/webp"}.get(suffix)
    if mime is None:
        raise ValueError("supported image formats are PNG, JPEG and WEBP")
    encoded = base64.b64encode(path.read_bytes()).decode("ascii")
    selected = (provider or os.getenv("AI_PROVIDER", "openai")).strip().lower()
    if selected == "openai":
        key = os.getenv("OPENAI_API_KEY")
        if not key:
            raise AIProviderError("OPENAI_API_KEY is not configured")
        payload = {
            "model": model or os.getenv("OPENAI_VISION_MODEL", os.getenv("OPENAI_MODEL", "gpt-4.1-mini")),
            "input": [{"role": "user", "content": [
                {"type": "input_text", "text": prompt},
                {"type": "input_image", "image_url": f"data:{mime};base64,{encoded}"},
            ]}],
        }
        result = _post_json("https://api.openai.com/v1/responses", payload,
                            {"Authorization": f"Bearer {key}"}, timeout)
        raw = "\\n".join(
            part["text"] for item in result.get("output", [])
            for part in item.get("content", [])
            if part.get("type") == "output_text" and isinstance(part.get("text"), str)
        ).strip()
    elif selected == "gemini":
        key = os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY")
        if not key:
            raise AIProviderError("GEMINI_API_KEY (or GOOGLE_API_KEY) is not configured")
        chosen = model or os.getenv("GEMINI_VISION_MODEL", os.getenv("GEMINI_MODEL", "gemini-2.5-flash"))
        from urllib.parse import quote
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{quote(chosen, safe='')}:generateContent?key={quote(key, safe='')}"
        result = _post_json(url, {"contents": [{"parts": [
            {"text": prompt}, {"inline_data": {"mime_type": mime, "data": encoded}},
        ]}]}, {}, timeout)
        raw = "\\n".join(
            part["text"] for candidate in result.get("candidates", [])
            for part in candidate.get("content", {}).get("parts", [])
            if isinstance(part.get("text"), str)
        ).strip()
    else:
        raise ValueError("provider must be 'openai' or 'gemini'")
    if raw.startswith("```"):
        raw = raw.split("\\n", 1)[-1]
        if raw.endswith("```"):
            raw = raw[:-3].strip()
        if raw.lower().startswith("json"):
            raw = raw[4:].strip()
    try:
        value = json.loads(raw)
    except json.JSONDecodeError as exc:
        raise AIProviderError(f"Vision model did not return valid JSON: {exc}") from exc
    if not isinstance(value, dict):
        raise AIProviderError("Vision model must return a JSON object")
    return value

