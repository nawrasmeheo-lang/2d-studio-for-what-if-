import unittest
from math import isclose
from ash_animation import human, pose, sample

class AnimationTests(unittest.TestCase):
    def test_lengths(self):
        r=human()
        for action in ("idle","walk","run","jump","punch","hit","fall","talk"):
            j=sample(action,.23,r)["joints"]
            self.assertEqual(set(j),set(r.parts))
            for n,(a,b,_) in j.items():
                self.assertTrue(isclose((a[0]-b[0])**2+(a[1]-b[1])**2,r.parts[n].length**2,abs_tol=1e-7))
    def test_facing(self):
        a=sample("walk",.3,facing=1)["joints"]
        b=sample("walk",.3,facing=-1)["joints"]
        for n in a:
            self.assertAlmostEqual(a[n][1][0],-b[n][1][0])
            self.assertAlmostEqual(a[n][1][1],b[n][1][1])
    def test_endpoints(self):
        self.assertEqual(pose("jump",1)["offset"],(120,0))
        self.assertAlmostEqual(pose("punch",.65)["offset"][0],0)
        self.assertEqual(pose("fall",1)["offset"],(45,45))
    def test_invalid(self):
        with self.assertRaises(ValueError): pose("fly",0)
        with self.assertRaises(ValueError): pose("idle",0,0)

if __name__=="__main__": unittest.main()
