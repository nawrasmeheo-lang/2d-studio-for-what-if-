import unittest
from rig2d.particles2d import ParticleStyle,render_particles

class ParticleTests(unittest.TestCase):
    def test_repeatable(self):
        for kind in ("dust","rain","snow","embers"):
            s=ParticleStyle(kind,50,42)
            self.assertEqual(render_particles((80,60),2,s).tobytes(),render_particles((80,60),2,s).tobytes())
    def test_motion(self):
        s=ParticleStyle("rain",50,42)
        self.assertNotEqual(render_particles((80,60),0,s).tobytes(),render_particles((80,60),1,s).tobytes())
    def test_empty(self):
        self.assertIsNone(render_particles((10,10),0,ParticleStyle(count=0)).getbbox())
    def test_invalid(self):
        with self.assertRaises(ValueError): ParticleStyle("unknown")
