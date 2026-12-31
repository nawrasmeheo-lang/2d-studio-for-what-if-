import unittest
from rig2d.particle_cache import particle_seeds,clear_particle_cache
from rig2d.particles2d import ParticleStyle

class ParticleCacheTests(unittest.TestCase):
    def test_reuse(self):
        clear_particle_cache()
        s=ParticleStyle(count=10,seed=5)
        self.assertIs(particle_seeds(s),particle_seeds(s))
        self.assertEqual(particle_seeds.cache_info().hits,1)
    def test_seed_difference(self):
        self.assertNotEqual(particle_seeds(ParticleStyle(count=10,seed=1)),particle_seeds(ParticleStyle(count=10,seed=2)))
    def test_clear(self):
        particle_seeds(ParticleStyle(count=1))
        clear_particle_cache()
        self.assertEqual(particle_seeds.cache_info().currsize,0)
