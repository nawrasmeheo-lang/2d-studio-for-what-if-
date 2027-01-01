"""Validated, owner-aware addon contributions for the desktop studio."""
from dataclasses import dataclass, field
from threading import RLock
from types import MappingProxyType
import re

from .addons import AddonError

_KINDS = frozenset({
    "ui.panel",
    "ui.command",
    "tool",
    "render.engine",
    "animation.engine",
    "audio.engine",
})
_ID = re.compile(r"^[a-z][a-z0-9_.-]*$")


@dataclass(frozen=True)
class Contribution:
    """A UI or engine contribution supplied by a trusted local addon.

    factory is called by the host when it mounts or selects the contribution.
    metadata is descriptive JSON-like data and is exposed read-only.
    """
    kind: str
    id: str
    title: str
    factory: object
    api_version: int = 1
    metadata: dict = field(default_factory=dict)

    def __post_init__(self):
        if self.kind not in _KINDS:
            raise AddonError("unsupported contribution kind")
        if not isinstance(self.id, str) or not _ID.fullmatch(self.id):
            raise AddonError("invalid contribution id")
        if not isinstance(self.title, str) or not self.title.strip():
            raise AddonError("contribution title is required")
        if not callable(self.factory):
            raise AddonError("contribution factory must be callable")
        if type(self.api_version) is not int or self.api_version != 1:
            raise AddonError("unsupported contribution API version")
        if not isinstance(self.metadata, dict):
            raise AddonError("contribution metadata must be an object")
        object.__setattr__(self, "metadata", MappingProxyType(dict(self.metadata)))


@dataclass(frozen=True)
class RegisteredContribution:
    owner: str
    contribution: Contribution

    @property
    def kind(self):
        return self.contribution.kind

    @property
    def id(self):
        return self.contribution.id


class ContributionRegistry:
    """Thread-safe registry; disabling an addon revokes all its contributions."""
    def __init__(self):
        self._items = {}
        self._lock = RLock()

    def register(self, owner, contribution):
        if not isinstance(owner, str) or not _ID.fullmatch(owner):
            raise AddonError("invalid contribution owner")
        if not isinstance(contribution, Contribution):
            raise AddonError("expected Contribution")
        key = (contribution.kind, contribution.id)
        with self._lock:
            if key in self._items:
                raise AddonError(f"duplicate contribution: {contribution.kind}/{contribution.id}")
            item = RegisteredContribution(owner, contribution)
            self._items[key] = item
            return item

    def snapshot(self, kind=None):
        if kind is not None and kind not in _KINDS:
            raise AddonError("unsupported contribution kind")
        with self._lock:
            items = tuple(self._items.values())
        if kind is not None:
            items = tuple(item for item in items if item.kind == kind)
        return tuple(sorted(items, key=lambda item: (item.kind, item.id)))

    def revoke_owner(self, owner):
        with self._lock:
            keys = [key for key, item in self._items.items() if item.owner == owner]
            for key in keys:
                del self._items[key]
            return len(keys)
