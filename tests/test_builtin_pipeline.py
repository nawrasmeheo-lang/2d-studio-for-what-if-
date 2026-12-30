import unittest
from rig2d.addon_bootstrap import create_runtime
from rig2d.core import Rig, Bone, Transform, Skin, Vertex
from rig2d.secondary import Spring

class PipelineTests(unittest.TestCase):
    def test_skin_matches_reference(self):
        rig = Rig([Bone("root", None, Transform()), Bone("child","root",Transform(x=2))])
        skin = Skin([Vertex((2,1),(("root",.25),("child",.75)))],[])
        pose = {"root":Transform(x=4), "child":Transform(x=2,rotation=.4)}
        runtime = create_runtime()
        runtime.enable("skin")
        actual = runtime.registry.call("skin.deform",rig,skin,pose)
        expected = skin.deform(rig,pose)
        for a,b in zip(actual[0],expected[0]):
            self.assertAlmostEqual(a,b)
        with self.assertRaises(Exception):
            runtime.disable("skeleton")
        runtime.disable("skeleton",cascade=True)

    def test_physics(self):
        runtime=create_runtime()
        runtime.enable("physics")
        state=runtime.registry.call("physics.spring",Spring((0.,0.)),(1.,0.),.1)
        self.assertGreater(state.position[0],0)
        runtime.disable("physics")

if __name__=="__main__":
    unittest.main()
