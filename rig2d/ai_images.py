"""Image generation adapters for OpenAI and Gemini; credentials stay in environment variables."""
from __future__ import annotations

import base64
import json
import os
from pathlib import Path
from urllib.parse import quote
from urllib.request import Request, urlopen
from urllib.error import HTTPError, URLError

from .ai_text import AIProviderError


def generate_image(prompt: str, output: str | Path, *, provider: str | None = None,
                   model: str | None = None, size: str = "1024x1024", timeout: float = 120.0,
                   transparent_background: bool = False) -> Path:
    """Generate one PNG image using OpenAI Images or Gemini image output."""
    if not isinstance(prompt, str) or not prompt.strip():
        raise ValueError("prompt must be a non-empty string")
    selected = (provider or os.getenv("AI_PROVIDER", "openai")).lower()
    if selected == "openai":
        key = os.getenv("OPENAI_API_KEY")
        if not key:
            raise AIProviderError("OPENAI_API_KEY is not configured")
        payload = {"model": model or os.getenv("OPENAI_IMAGE_MODEL", "gpt-image-1"),
                   "prompt": prompt, "size": size, "quality": "high", "output_format": "png"}
        if transparent_background:
            payload["background"] = "transparent"
        url, headers = "https://api.openai.com/v1/images/generations", {"Authorization": f"Bearer {key}"}
    elif selected == "gemini":
        key = os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY")
        if not key:
            raise AIProviderError("GEMINI_API_KEY (or GOOGLE_API_KEY) is not configured")
        chosen = model or os.getenv("GEMINI_IMAGE_MODEL", "gemini-2.0-flash-preview-image-generation")
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{quote(chosen, safe='')}:generateContent?key={quote(key, safe='')}"
        headers = {}
        if transparent_background:
            prompt += "\\nThe output must be a PNG with a genuinely transparent alpha background; do not draw a checkerboard."
        payload = {"contents": [{"parts": [{"text": prompt}]}],
                   "generationConfig": {"responseModalities": ["TEXT", "IMAGE"]}}
    else:
        raise ValueError("provider must be 'openai' or 'gemini'")
    request = Request(url, data=json.dumps(payload).encode("utf-8"),
                      headers={**headers, "Content-Type": "application/json"}, method="POST")
    try:
        with urlopen(request, timeout=timeout) as response:
            result = json.loads(response.read().decode("utf-8"))
    except HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="replace")[:1000]
        raise AIProviderError(f"{selected} image API HTTP {exc.code}: {detail}") from exc
    except (URLError, TimeoutError, json.JSONDecodeError) as exc:
        raise AIProviderError(f"{selected} image generation failed: {exc}") from exc
    encoded = None
    if selected == "openai":
        data = result.get("data") or []
        if data:
            encoded = data[0].get("b64_json")
    else:
        for candidate in result.get("candidates", []):
            for part in candidate.get("content", {}).get("parts", []):
                inline = part.get("inlineData") or part.get("inline_data")
                if inline and inline.get("data"):
                    encoded = inline["data"]
                    break
            if encoded:
                break
    if not encoded:
        raise AIProviderError(f"{selected} returned no image data")
    try:
        image_bytes = base64.b64decode(encoded, validate=True)
    except ValueError as exc:
        raise AIProviderError("Image provider returned invalid base64 data") from exc
    if not image_bytes.startswith(b"\x89PNG\r\n\x1a\n"):
        raise AIProviderError("Image provider output is not a PNG image")
    target = Path(output)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(image_bytes)
    return target
