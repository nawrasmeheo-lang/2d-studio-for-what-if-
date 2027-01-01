"""Managed addon runtime with transactional service lifecycle."""
from types import MappingProxyType
from threading import RLock
from .addons import AddonManager, AddonError, Context
from .addon_services import ServiceRegistry
from .addon_contributions import Contribution

class Publisher:
    def __init__(self, registry, manifest):
        self._registry = registry
        self._manifest = manifest
        self._contributions = None
        self._open = True

    def publish(self, capability, handler, version=1):
        if not self._open:
            raise AddonError("publisher closed")
        if capability not in self._manifest.provides:
            raise AddonError(f"undeclared capability: {capability}")
        self._registry.publish(self._manifest.id, capability, version, handler)

    def contribute(self, contribution):
        if not self._open:
            raise AddonError("publisher closed")
        if not isinstance(contribution, Contribution):
            raise AddonError("expected Contribution")
        if contribution.kind not in self._manifest.provides:
            raise AddonError(f"undeclared contribution: {contribution.kind}")
        if self._contributions is None:
            raise AddonError("contribution registry unavailable")
        self._contributions.register(self._manifest.id, contribution)

    def close(self):
        self._open = False

class Runtime(AddonManager):
    """Trusted synchronous addons. Service publication only during start."""
    def __init__(self, services=None):
        super().__init__(services)
        self.registry = ServiceRegistry()
        from .addon_contributions import ContributionRegistry
        self.contributions = ContributionRegistry()
        self._publishers = {}
        self._lifecycle_lock = RLock()

    def _stop(self, name):
        publisher = self._publishers.pop(name, None)
        if publisher:
            publisher.close()
        try:
            super()._stop(name)
        finally:
            self.registry.revoke(name)
            self.contributions.revoke_owner(name)

    def enable(self, name):
        with self._lifecycle_lock:
            return self._enable_locked(name)

    def disable(self, name, cascade=False):
        with self._lifecycle_lock:
            return super().disable(name, cascade)

    def reset(self, name):
        with self._lifecycle_lock:
            return super().reset(name)

    def _enable_locked(self, name):
        plan = self.order([name])
        started = []
        current = None
        try:
            for current in plan:
                entry = self.entries[current]
                if entry.state == "active":
                    continue
                if entry.state == "failed":
                    raise AddonError(f"addon failed: {current}")
                publisher = Publisher(self.registry, entry.manifest)
                publisher._contributions = self.contributions
                self._publishers[current] = publisher
                entry.instance = entry.factory()
                entry.instance.start(Context(MappingProxyType({
                    **self.context.services,
                    "publish": publisher.publish,
                    "contribute": publisher.contribute,
                    "call": self.registry.call,
                })))
                published = {cap for provider, cap, version in self.registry.snapshot() if provider == current}
                contributed = {item.kind for item in self.contributions.snapshot() if item.owner == current}
                if published | contributed != set(entry.manifest.provides):
                    raise AddonError(f"service/contribution contract mismatch: {current}")
                publisher.close()
                entry.state = "active"
                entry.error = None
                started.append(current)
        except Exception as exc:
            if current and current in self._publishers and current not in started:
                entry = self.entries[current]
                publisher = self._publishers.pop(current)
                publisher.close()
                try:
                    if entry.instance is not None:
                        entry.instance.stop()
                except Exception:
                    pass
                finally:
                    self.registry.revoke(current)
                    self.contributions.revoke_owner(current)
                    entry.instance = None
                    entry.state = "failed"
                    entry.error = str(exc)
            for item in reversed(started):
                self._stop(item)
            raise AddonError(f"activation failed: {name}") from exc
