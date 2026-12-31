"""Stable visual and voice identity records for recurring film characters."""
from __future__ import annotations
import hashlib
from pathlib import Path

def visual_fingerprint(asset_path: str | Path) -> str:
    """Hash every file in the character package directory deterministically."""
    asset = Path(asset_path).resolve()
    if not asset.is_file():
        raise FileNotFoundError(asset)
    root = asset.parent
    digest = hashlib.sha256()
    for path in sorted(p for p in root.rglob("*") if p.is_file()):
        if path.is_symlink():
            raise ValueError("character packages must not contain symlinks")
        digest.update(path.relative_to(root).as_posix().encode("utf-8"))
        digest.update(bytes([0]))
        digest.update(path.read_bytes())
    return digest.hexdigest()

def resolve_character_identity(name: str, entry, asset_root: str | Path) -> dict:
    """Resolve legacy paths or locked roster entries and reject visual drift."""
    if isinstance(entry, str):
        asset_value, expected, voice = entry, None, {}
    elif isinstance(entry, dict):
        asset_value = entry.get("asset")
        expected = entry.get("visual_fingerprint")
        voice = entry.get("voice", {})
    else:
        raise ValueError("character roster entry must be a path or object: " + name)
    if not isinstance(asset_value, str) or not asset_value.strip():
        raise ValueError("character needs an asset path: " + name)
    if not isinstance(voice, dict):
        raise ValueError("voice profile must be an object: " + name)
    provider, voice_id = voice.get("provider"), voice.get("voice_id")
    if provider is not None and provider not in ("openai", "gemini"):
        raise ValueError("unsupported voice provider: " + name)
    if voice_id is not None and (not isinstance(voice_id, str) or not voice_id.strip()):
        raise ValueError("voice_id must be non-empty: " + name)
    if bool(provider) != bool(voice_id):
        raise ValueError("voice requires both provider and voice_id: " + name)
    root = Path(asset_root).resolve()
    asset = (root / asset_value).resolve()
    if not asset.is_relative_to(root) or not asset.is_file():
        raise ValueError("character asset missing or outside asset root: " + name)
    fingerprint = visual_fingerprint(asset)
    if expected is not None and expected != fingerprint:
        raise ValueError("visual identity changed for " + name + "; restore package or deliberately update visual_fingerprint")
    return {"asset": asset_value, "visual_fingerprint": fingerprint, "voice": {"provider": provider, "voice_id": voice_id, "stability": voice.get("stability"), "similarity": voice.get("similarity"), "language": voice.get("language"), "style": voice.get("style")}}

def create_identity_lock(name: str, asset: str, asset_root: str | Path, provider=None, voice_id=None) -> dict:
    """Create the initial roster record for reuse across all scenes."""
    return resolve_character_identity(name, {"asset": asset, "voice": {"provider": provider, "voice_id": voice_id}}, asset_root)