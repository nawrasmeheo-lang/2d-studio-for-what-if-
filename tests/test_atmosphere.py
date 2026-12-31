import unittest
from rig2d.atmosphere import Atmosphere,render_fog

class AtmosphereTests(unittest.TestCase):
    def test_deterministic(self):
        c=Atmosphere(seed=7,density=.8)
        self.assertEqual(render_fog((80,60),1,c).tobytes(),render_fog((80,60),1,c).tobytes())
    def test_motion(self):
        c=Atmosphere(seed=7,density=.8)
        self.assertNotEqual(render_fog((80,60),0,c).tobytes(),render_fog((80,60),1,c).tobytes())
    def test_zero_density(self):
        self.assertIsNone(render_fog((20,20),0,Atmosphere(density=0)).getbbox())
