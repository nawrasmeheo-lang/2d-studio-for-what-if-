import unittest
from combat_stage import Strike,combat_scene,strike_contact
class StageTests(unittest.TestCase):
    def test_deterministic(self):
        e=[Strike(0,1,2)]
        a=combat_scene(1,e); combat_scene(.5,e)
        self.assertEqual(a,combat_scene(1,e))
    def test_hit(self):
        self.assertEqual(combat_scene(1,[Strike(0,1,2)])["impact"],1)
    def test_contact(self):
        self.assertTrue(strike_contact((0,0),(10,0),(5,-2),(5,2)))
    def test_invalid(self):
        with self.assertRaises(ValueError): Strike(1,0,2)
if __name__=="__main__": unittest.main()
