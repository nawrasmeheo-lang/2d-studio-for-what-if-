"""Trusted local addon discovery and loading."""
import importlib.util
import json
from pathlib import Path
from .addons import Manifest, AddonError


def discover(root):
    root = Path(root).resolve()
    found = {}
    for child in sorted(root.iterdir()):
        if child.is_symlink():
            raise AddonError("symlink addon directory rejected")
        if not child.is_dir():
            continue
        file = child / "addon.json"
        if not file.exists():
            continue
        if file.is_symlink():
            raise AddonError("symlink manifest rejected")
        folder = file.parent.resolve()
        if folder.parent != root:
            raise AddonError("addon directory escapes root")
        try:
            if file.stat().st_size > 65536:
                raise ValueError("manifest too large")
            data = json.loads(file.read_text(encoding="utf-8"))
            if not isinstance(data, dict):
                raise ValueError("manifest must be an object")
            if set(data) - {"id", "version", "api", "requires", "provides", "entry"}:
                raise ValueError("unknown manifest fields")
            entry = data.pop("entry", "plugin.py")
            if not isinstance(entry, str) or Path(entry).is_absolute():
                raise ValueError("invalid entry")
            if Path(entry).name != entry or (folder / entry).is_symlink():
                raise ValueError("entry must be a direct non-symlink file")
            target = (folder / entry).resolve()
            if target.parent != folder or not target.is_file() or target.suffix != ".py":
                raise ValueError("entry must be a local Python file")
            manifest = Manifest(**data)
            if manifest.id in found:
                raise ValueError("duplicate addon id")
            found[manifest.id] = (manifest, target)
        except (ValueError, TypeError, OSError) as exc:
            raise AddonError(f"{file}: {exc}") from exc
    return found


def install(manager, root):
    records = discover(root)
    for name, (manifest, path) in records.items():
        if name in manager.entries:
            raise AddonError(f"duplicate addon: {name}")
        def factory(path=path, name=name):
            spec = importlib.util.spec_from_file_location("studio_addon_" + name.replace(".", "_").replace("-", "_"), path)
            if spec is None or spec.loader is None:
                raise AddonError(f"cannot load {name}")
            module = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(module)
            create = getattr(module, "create_addon", None)
            if not callable(create):
                raise AddonError(f"missing create_addon: {name}")
            return create()
        manager.register(manifest, factory)
    return tuple(records)
