"""Trusted local addon discovery and loading."""
import importlib.util
import json
from pathlib import Path
from .addons import Manifest, AddonError


def discover(root):
    root = Path(root).resolve()
    found = {}
    for file in sorted(root.glob("*/addon.json")):
        folder = file.parent.resolve()
        if folder.parent != root:
            raise AddonError("addon directory escapes root")
        try:
            data = json.loads(file.read_text(encoding="utf-8"))
            if set(data) - {"id", "version", "api", "requires", "provides", "entry"}:
                raise ValueError("unknown manifest fields")
            entry = data.pop("entry", "plugin.py")
            if not isinstance(entry, str) or Path(entry).is_absolute():
                raise ValueError("invalid entry")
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
            return module.create_addon()
        manager.register(manifest, factory)
    return tuple(records)
