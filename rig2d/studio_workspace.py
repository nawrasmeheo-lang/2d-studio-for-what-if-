"""Qt-independent scene catalogue and state remapping for the desktop studio."""
from __future__ import annotations

from copy import deepcopy
from typing import MutableMapping


DEFAULT_SCENE_NAMES = ("Scene 01", "Scene 02", "Scene 03")


class SceneCatalog:
    """Manage scene names and keep index-keyed editor state aligned."""

    def __init__(self, names=None):
        source = list(DEFAULT_SCENE_NAMES if names is None else names)
        if not source:
            raise ValueError("a project must contain at least one scene")
        self._names = []
        for name in source:
            self._names.append(self._unique_name(str(name).strip() or "Scene"))

    @property
    def names(self):
        return tuple(self._names)

    def _unique_name(self, requested, excluding=None):
        base = requested.strip() or "Scene"
        used = {
            name.casefold() for index, name in enumerate(self._names)
            if index != excluding
        }
        if base.casefold() not in used:
            return base
        suffix = 2
        while f"{base} {suffix}".casefold() in used:
            suffix += 1
        return f"{base} {suffix}"

    def add(self, name=None):
        requested = name or f"Scene {len(self._names) + 1:02d}"
        self._names.append(self._unique_name(str(requested)))
        return len(self._names) - 1

    def duplicate(self, index, state_maps=None):
        self._check_index(index)
        source_name = self._names[index]
        new_index = self.add(f"{source_name} Copy")
        if state_maps is not None:
            for mapping in state_maps.values():
                if not isinstance(mapping, MutableMapping):
                    raise TypeError("scene state maps must be mutable mappings")
                source_key = str(index)
                if source_key in mapping:
                    mapping[str(new_index)] = deepcopy(mapping[source_key])
        return new_index

    def rename(self, index, name):
        self._check_index(index)
        cleaned = str(name).strip()
        if not cleaned:
            raise ValueError("scene name cannot be blank")
        self._names[index] = self._unique_name(cleaned, excluding=index)
        return self._names[index]

    def remove(self, index, state_maps=None):
        self._check_index(index)
        if len(self._names) == 1:
            raise ValueError("a project must contain at least one scene")
        self._names.pop(index)
        if state_maps is not None:
            for mapping in state_maps.values():
                if not isinstance(mapping, MutableMapping):
                    raise TypeError("scene state maps must be mutable mappings")
                remapped = {}
                for key, value in mapping.items():
                    try:
                        old_index = int(key)
                    except (TypeError, ValueError):
                        continue
                    if old_index == index:
                        continue
                    new_index = old_index - 1 if old_index > index else old_index
                    remapped[str(new_index)] = value
                mapping.clear()
                mapping.update(remapped)
        return index

    def _check_index(self, index):
        if not isinstance(index, int) or isinstance(index, bool):
            raise TypeError("scene index must be an integer")
        if not 0 <= index < len(self._names):
            raise IndexError("scene index out of range")
