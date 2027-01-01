"""Reusable secondary-motion presets for hair, cloth, accessories and tails."""
from .secondary_rig import ChainBinding

_PROFILES = {
    "hair": (11.0, 0.78, (0.0, 1.0)),
    "cloth": (7.0, 0.88, (0.0, 1.0)),
    "accessory": (13.0, 0.72, (0.0, 1.0)),
    "tail": (5.5, 0.91, (0.0, 1.0)),
    "scarf": (6.5, 0.86, (0.0, 1.0)),
}


def chain_binding(kind, root, bones, lengths, *, direction=None,
                  frequency=None, damping=None):
    """Build a validated chain binding with material-appropriate defaults."""
    if kind not in _PROFILES:
        raise ValueError("unknown secondary motion profile: " + str(kind))
    default_frequency, default_damping, default_direction = _PROFILES[kind]
    return ChainBinding(
        root=root, bones=tuple(bones), lengths=tuple(lengths),
        direction=tuple(direction if direction is not None else default_direction),
        frequency=default_frequency if frequency is None else frequency,
        damping=default_damping if damping is None else damping,
    )


def profile_names():
    return tuple(_PROFILES)
