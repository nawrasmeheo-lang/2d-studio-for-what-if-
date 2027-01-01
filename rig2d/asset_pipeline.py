"""Reliable, resumable AI image asset generation and quality checks.

Provider credentials are never accepted as arguments or written to disk. Generated
files are staged beside their destination and atomically promoted only after
Pillow can decode and validate the image.
"""
from __future__ import annotations

import hashlib
import json
import os
import time
from pathlib import Path
from typing import Callable

from PIL import Image

from .ai_text import AIProviderError


def inspect_png(path: str | Path, *, transparent: bool = False,
                expected_size: tuple[int, int] | None = None) -> dict:
    """Decode a PNG and return deterministic technical quality metadata."""
    target = Path(path)
    if not target.is_file():
        raise ValueError(f"asset does not exist: {target}")
    try:
        with Image.open(target) as source:
            source.load()
            if source.format != "PNG":
                raise ValueError(f"{target.name} is not a PNG")
            if source.width < 64 or source.height < 64:
                raise ValueError(f"{target.name} is too small: {source.size}")
            if expected_size is not None and source.size != tuple(expected_size):
                raise ValueError(
                    f"{target.name} has size {source.size}; expected {tuple(expected_size)}"
                )
            rgba = source.convert("RGBA")
            alpha = rgba.getchannel("A")
            alpha_min, alpha_max = alpha.getextrema()
            bbox = alpha.getbbox()
            if bbox is None or alpha_max == 0:
                raise ValueError(f"{target.name} contains no visible pixels")
            if transparent and alpha_min != 0:
                raise ValueError(f"{target.name} has no transparent background")
            if transparent and alpha_max == 0:
                raise ValueError(f"{target.name} is fully transparent")
            return {
                "path": target.name,
                "width": source.width,
                "height": source.height,
                "mode": source.mode,
                "alpha_min": alpha_min,
                "alpha_max": alpha_max,
                "visible_bbox": list(bbox),
                "bytes": target.stat().st_size,
                "sha256": hashlib.sha256(target.read_bytes()).hexdigest(),
                "transparent_background": alpha_min == 0,
            }
    except (OSError, SyntaxError) as exc:
        raise ValueError(f"{target.name} is not a readable PNG: {exc}") from exc


def _metadata_path(target: Path) -> Path:
    return target.with_name(target.name + ".asset.json")


def generate_asset(
    prompt: str,
    output: str | Path,
    provider: str,
    generate: Callable,
    *,
    transparent: bool = False,
    size: str = "1024x1024",
    expected_size: tuple[int, int] | None = None,
    resume: bool = True,
    attempts: int = 3,
    retry_delay: float | None = None,
) -> dict:
    """Generate, validate, and atomically cache one prompt-specific PNG."""
    if provider not in {"openai", "gemini"}:
        raise ValueError("provider must be openai or gemini")
    if not isinstance(prompt, str) or not prompt.strip():
        raise ValueError("asset prompt must be non-empty")
    if type(attempts) is not int or not 1 <= attempts <= 5:
        raise ValueError("attempts must be an integer from 1 to 5")
    target = Path(output)
    target.parent.mkdir(parents=True, exist_ok=True)
    prompt_sha = hashlib.sha256(prompt.encode("utf-8")).hexdigest()
    metadata_path = _metadata_path(target)
    model = (os.getenv("OPENAI_IMAGE_MODEL", "gpt-image-1") if provider == "openai"
             else os.getenv("GEMINI_IMAGE_MODEL", "gemini-2.0-flash-preview-image-generation"))
    expected = {
        "version": 1, "provider": provider, "model": model,
        "prompt_sha256": prompt_sha, "size": size,
        "transparent": bool(transparent),
        "expected_size": list(expected_size) if expected_size else None,
    }
    if resume and target.is_file() and metadata_path.is_file():
        try:
            cached = json.loads(metadata_path.read_text(encoding="utf-8"))
            if all(cached.get(key) == value for key, value in expected.items()):
                quality = inspect_png(target, transparent=transparent, expected_size=expected_size)
                return {**quality, "cached": True}
        except (OSError, ValueError, TypeError):
            pass

    delay = (float(os.getenv("AI_ASSET_RETRY_DELAY", "1")) if retry_delay is None
             else max(0.0, float(retry_delay)))
    last_error = None
    for attempt in range(1, attempts + 1):
        staged = target.with_name(f".{target.stem}.attempt-{attempt}.tmp.png")
        try:
            if staged.exists():
                staged.unlink()
            generate(prompt, staged, provider=provider, size=size,
                     transparent_background=transparent)
            quality = inspect_png(staged, transparent=transparent, expected_size=expected_size)
            os.replace(staged, target)
            metadata_path.write_text(
                json.dumps({**expected, "quality": quality}, ensure_ascii=False, indent=2) + "\n",
                encoding="utf-8",
            )
            return {**quality, "cached": False, "attempts": attempt}
        except (AIProviderError, OSError, ValueError) as exc:
            last_error = exc
            try:
                staged.unlink(missing_ok=True)
            except OSError:
                pass
            if attempt < attempts and delay:
                time.sleep(delay * attempt)
    raise AIProviderError(
        f"Could not generate valid asset {target.name} after {attempts} attempts: {last_error}"
    ) from last_error


def write_asset_quality_report(root: str | Path, assets: list[dict]) -> Path:
    """Write a compact, machine-readable report for all generated PNG assets."""
    base = Path(root)
    report = {
        "schema_version": 1,
        "asset_count": len(assets),
        "valid_count": len(assets),
        "assets": assets,
        "checks": [
            "PNG decoding", "minimum dimensions", "visible pixel content",
            "transparent alpha where requested", "prompt/provider cache identity",
            "SHA-256 file fingerprints",
        ],
        "limitations": [
            "Technical validation does not prove semantic correctness, character likeness, "
            "anatomical alignment, or visual continuity; review contact sheets before release."
        ],
    }
    path = base / "asset_quality_report.json"
    temporary = path.with_suffix(".json.tmp")
    temporary.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    os.replace(temporary, path)
    return path
