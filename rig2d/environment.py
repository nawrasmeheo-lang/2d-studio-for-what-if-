"""Story-independent environment and first-class prop models."""
from dataclasses import dataclass, field
from math import isfinite


PROP_CATEGORIES = frozenset({
    "weapons_tools", "furniture", "kitchen", "architecture",
    "decoration", "nature", "materials", "containers",
})
PROP_INTERACTIONS = frozenset({
    "none", "pickup", "use", "open_close", "operate", "breakable",
    "container", "buildable", "sit", "crafting",
})


def _finite_pair(value, label, *, positive=False):
    if not isinstance(value, (tuple, list)) or len(value) != 2:
        raise ValueError("invalid " + label)
    if any(isinstance(v, bool) or not isinstance(v, (int, float)) or not isfinite(v) for v in value):
        raise ValueError("invalid " + label)
    if positive and any(v <= 0 for v in value):
        raise ValueError("invalid " + label)
    return tuple(float(v) for v in value)


@dataclass(frozen=True)
class Layer:
    asset: str
    depth: float = 1.0
    offset: tuple = (0.0, 0.0)
    opacity: float = 1.0

    def __post_init__(self):
        if not isinstance(self.asset, str) or not self.asset:
            raise ValueError("asset required")
        if isinstance(self.depth, bool) or not isinstance(self.depth, (int, float)) or not isfinite(self.depth) or self.depth < 0:
            raise ValueError("invalid depth")
        object.__setattr__(self, "offset", _finite_pair(self.offset, "offset"))
        if isinstance(self.opacity, bool) or not isinstance(self.opacity, (int, float)) or not isfinite(self.opacity) or not 0 <= self.opacity <= 1:
            raise ValueError("invalid opacity")


@dataclass(frozen=True)
class EnvironmentProp:
    id: str
    name: str
    category: str
    asset: str
    position: tuple
    size: tuple
    depth: float = 1.0
    rotation: float = 0.0
    opacity: float = 1.0
    tags: tuple = ()
    interaction: str = "none"
    collision: tuple | None = None
    attachment_points: dict = field(default_factory=dict)
    states: dict = field(default_factory=dict)

    def __post_init__(self):
        if not all(isinstance(v, str) and v.strip() for v in (self.id, self.name, self.category, self.asset)):
            raise ValueError("prop id, name, category and asset are required")
        if self.category not in PROP_CATEGORIES:
            raise ValueError("unsupported prop category: " + self.category)
        object.__setattr__(self, "position", _finite_pair(self.position, "prop position"))
        object.__setattr__(self, "size", _finite_pair(self.size, "prop size", positive=True))
        if isinstance(self.depth, bool) or not isinstance(self.depth, (int, float)) or not isfinite(self.depth) or self.depth < 0:
            raise ValueError("invalid prop depth")
        if isinstance(self.rotation, bool) or not isinstance(self.rotation, (int, float)) or not isfinite(self.rotation):
            raise ValueError("invalid prop rotation")
        if isinstance(self.opacity, bool) or not isinstance(self.opacity, (int, float)) or not isfinite(self.opacity) or not 0 <= self.opacity <= 1:
            raise ValueError("invalid prop opacity")
        if self.interaction not in PROP_INTERACTIONS:
            raise ValueError("unsupported prop interaction: " + str(self.interaction))
        if not isinstance(self.tags, (tuple, list)) or not all(isinstance(tag, str) and tag.strip() for tag in self.tags):
            raise ValueError("prop tags must be non-empty strings")
        object.__setattr__(self, "tags", tuple(self.tags))
        if self.collision is not None:
            if not isinstance(self.collision, (tuple, list)) or len(self.collision) != 4:
                raise ValueError("collision must be [x, y, width, height]")
            values = self.collision
            if any(isinstance(v, bool) or not isinstance(v, (int, float)) or not isfinite(v) for v in values):
                raise ValueError("invalid collision rectangle")
            if (values[0] < 0 or values[1] < 0 or values[2] <= 0 or values[3] <= 0
                    or values[0] + values[2] > 1 or values[1] + values[3] > 1):
                raise ValueError("collision must be a normalized rectangle inside the prop bounds")
            object.__setattr__(self, "collision", tuple(float(v) for v in values))
        if not isinstance(self.attachment_points, dict):
            raise ValueError("attachment_points must be an object")
        attachments = {}
        for name, point in self.attachment_points.items():
            if not isinstance(name, str) or not name.strip():
                raise ValueError("invalid attachment point name")
            normalized = _finite_pair(point, "attachment point")
            if any(value < 0 or value > 1 for value in normalized):
                raise ValueError("attachment points must be normalized")
            attachments[name] = normalized
        object.__setattr__(self, "attachment_points", attachments)
        if not isinstance(self.states, dict):
            raise ValueError("states must be an object")
        if not all(isinstance(name, str) and name.strip() and isinstance(asset, str) and asset for name, asset in self.states.items()):
            raise ValueError("prop states must map names to asset paths")
        object.__setattr__(self, "states", dict(self.states))


@dataclass(frozen=True)
class Environment:
    size: tuple
    layers: tuple
    anchors: dict = field(default_factory=dict)
    props: tuple = ()

    def __post_init__(self):
        if not isinstance(self.size, (tuple, list)) or len(self.size) != 2 or any(type(v) != int or v <= 0 for v in self.size):
            raise ValueError("invalid size")
        if not all(isinstance(v, Layer) for v in self.layers):
            raise ValueError("invalid layers")
        for name, point in self.anchors.items():
            if not isinstance(name, str) or not name or len(point) != 2 or not all(isfinite(v) for v in point):
                raise ValueError("invalid anchor")
        if not isinstance(self.props, (tuple, list)) or not all(isinstance(prop, EnvironmentProp) for prop in self.props):
            raise ValueError("invalid environment props")
        ids = [prop.id for prop in self.props]
        if len(ids) != len(set(ids)):
            raise ValueError("duplicate environment prop id")
        object.__setattr__(self, "props", tuple(self.props))

    def ordered_layers(self):
        return tuple(sorted(self.layers, key=lambda layer: layer.depth))

    def ordered_props(self):
        return tuple(sorted(self.props, key=lambda prop: prop.depth))

    def projected_layers(self, camera=(0., 0.)):
        if len(camera) != 2 or not all(isfinite(v) for v in camera):
            raise ValueError("invalid camera")
        return tuple((layer, (layer.offset[0] - camera[0] * layer.depth,
                              layer.offset[1] - camera[1] * layer.depth))
                     for layer in self.ordered_layers())
