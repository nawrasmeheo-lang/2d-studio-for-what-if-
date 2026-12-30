"""Capability-based service registry for trusted addons."""
from dataclasses import dataclass
from threading import RLock
from .addons import AddonError

@dataclass(frozen=True)
class Service:
    provider: str
    capability: str
    version: int
    handler: object

class ServiceRegistry:
    def __init__(self):
        self._services = {}
        self._lock = RLock()

    def publish(self, provider, capability, version, handler):
        if not isinstance(version, int) or version < 1 or not callable(handler):
            raise AddonError("invalid service")
        key = (provider, capability)
        with self._lock:
            if any(s.capability == capability and s.version == version for s in self._services.values()):
                raise AddonError(f"capability already provided: {capability} v{version}")
            if key in self._services:
                raise AddonError(f"duplicate service: {key}")
            self._services[key] = Service(provider, capability, version, handler)

    def resolve(self, capability, version=1):
        with self._lock:
            matches = [s for s in self._services.values()
                       if s.capability == capability and s.version == version]
        if len(matches) != 1:
            raise AddonError(f"expected one provider for {capability} v{version}, found {len(matches)}")
        return matches[0]

    def call(self, capability, *args, version=1, **kwargs):
        return self.resolve(capability, version).handler(*args, **kwargs)

    def revoke(self, provider):
        with self._lock:
            keys = [k for k in self._services if k[0] == provider]
            for key in keys:
                del self._services[key]
        return len(keys)

    def snapshot(self):
        with self._lock:
            return tuple(sorted((s.provider, s.capability, s.version)
                                for s in self._services.values()))
