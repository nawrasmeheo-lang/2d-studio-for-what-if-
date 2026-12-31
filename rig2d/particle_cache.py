"""Bounded cache for immutable particle definitions, not rendered frames."""
from functools import lru_cache
from random import Random
from .particles2d import ParticleStyle

@lru_cache(maxsize=64)
def particle_seeds(style):
    if not isinstance(style,ParticleStyle): raise TypeError("expected ParticleStyle")
    rng=Random(style.seed)
    return tuple((rng.random(),rng.random(),rng.uniform(.5,1.5),rng.randrange(50,201),rng.uniform(.5,2.5)) for _ in range(style.count))

def clear_particle_cache():
    particle_seeds.cache_clear()
