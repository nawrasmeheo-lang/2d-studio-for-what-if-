"""In-process extension registry for trusted Studio addons (Python 3.10+)."""
from dataclasses import dataclass, field
from typing import Callable, Mapping, Any
import logging
import re

_ID = re.compile(r"^[a-z][a-z0-9_.-]*$")
LOG = logging.getLogger(__name__)


class AddonError(RuntimeError):
    pass


@dataclass(frozen=True)
class Manifest:
    id: str
    version: str
    api: int = 1
    requires: tuple[str, ...] = ()
    provides: tuple[str, ...] = ()

    def __post_init__(self):
        if not _ID.fullmatch(self.id) or not self.version:
            raise ValueError("invalid addon id or version")
        if self.api != 1:
            raise ValueError("unsupported addon API")
        if any(not _ID.fullmatch(x) for x in (*self.requires, *self.provides)):
            raise ValueError("invalid dependency or capability id")
        if len(set(self.requires)) != len(self.requires):
            raise ValueError("duplicate dependency")


@dataclass(frozen=True)
class Context:
    services: Mapping[str, Any]


@dataclass
class _Entry:
    manifest: Manifest
    factory: Callable
    instance: Any = None
    state: str = "registered"
    error: str | None = None


class AddonManager:
    def __init__(self, services=None):
        self.context = Context(dict(services or {}))
        self.entries = {}

    def register(self, manifest: Manifest, factory: Callable):
        if manifest.id in self.entries:
            raise AddonError(f"duplicate addon: {manifest.id}")
        self.entries[manifest.id] = _Entry(manifest, factory)

    def order(self, ids=None):
        targets = list(self.entries if ids is None else ids)
        result, visiting, visited = [], set(), set()

        def visit(name):
            if name not in self.entries:
                raise AddonError(f"missing dependency: {name}")
            if name in visiting:
                raise AddonError(f"dependency cycle at {name}")
            if name in visited:
                return
            visiting.add(name)
            for dep in self.entries[name].manifest.requires:
                visit(dep)
            visiting.remove(name)
            visited.add(name)
            result.append(name)

        for name in targets:
            visit(name)
        return result

    def enable(self, name):
        # Validate entire dependency graph before starting anything.
        plan = self.order([name])
        started = []
        try:
            for item in plan:
                entry = self.entries[item]
                if entry.state == "active":
                    continue
                if entry.state == "failed":
                    raise AddonError(f"addon failed: {item}")
                instance = entry.factory()
                entry.instance = instance
                instance.start(self.context)
                entry.state = "active"
                entry.error = None
                started.append(item)
        except Exception as exc:
            if entry.state != "active":
                if entry.instance is not None:
                    try:
                        entry.instance.stop()
                    except Exception:
                        LOG.exception("cleanup failed: %s", item)
                entry.instance = None
                entry.state = "failed"
                entry.error = str(exc)
            for item in reversed(started):
                self._stop(item)
            raise AddonError(f"activation failed: {name}") from exc

    def _stop(self, name):
        entry = self.entries[name]
        try:
            entry.instance.stop()
        except Exception as exc:
            entry.error = str(exc)
            LOG.exception("stop failed: %s", name)
        finally:
            entry.instance = None
            entry.state = "registered"

    def disable(self, name, cascade=False):
        if name not in self.entries:
            raise AddonError(f"unknown addon: {name}")
        active = [x for x, e in self.entries.items() if e.state == "active"]
        order = self.order(active)
        dependents = {name}
        for item in order:
            if any(d in dependents for d in self.entries[item].manifest.requires):
                dependents.add(item)
        if len(dependents) > 1 and not cascade:
            raise AddonError("active dependents; use cascade=True")
        for item in reversed(order):
            if item in dependents:
                self._stop(item)

    def reset(self, name):
        entry = self.entries[name]
        if entry.state == "active":
            raise AddonError("disable active addon first")
        entry.state = "registered"
        entry.error = None

    def dispatch(self, hook, *args, **kwargs):
        """Call active hooks in dependency order; isolate failures per addon."""
        results = {}
        for name in self.order():
            entry = self.entries[name]
            if entry.state != "active":
                continue
            callback = getattr(entry.instance, hook, None)
            if not callable(callback):
                continue
            try:
                results[name] = callback(*args, **kwargs)
            except Exception as exc:
                entry.error = str(exc)
                LOG.exception("addon hook failed: %s.%s", name, hook)
        return results

    def status(self):
        return {name: (e.state, e.error) for name, e in self.entries.items()}
