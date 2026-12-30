import unittest
from performance_compiler import parse,compile_story
from character_quality import bone_error,jerk
from character_engine import character_frame,skeleton
class CompilerTests(unittest.TestCase):
    def test_arabic(self):
        cues=parse("يركض بغضب. يهاجم. يسقط.")
        self.assertEqual([c.action for c in cues],["run","attack","fall"])
        self.assertEqual(cues[0].expression,"angry")
    def test_duration(self):
        p,d=compile_story("walk. attack.")
        self.assertGreater(d,0)
        self.assertIn("joints",p.sample(d/2))
    def test_empty(self):
        self.assertEqual(parse("")[0].action,"idle")
    def test_bones(self):
        self.assertLess(bone_error(skeleton(character_frame("idle",0))),1e-8)
    def test_constant_jerk(self):
        self.assertEqual(jerk([0,1,2,3,4],1),0)
if __name__=="__main__": unittest.main()
