import unittest

from rig2d.core import Transform
from rig2d.lip_sync import VisemeCue, lip_sync_pose, viseme_weights


class LipSyncTests(unittest.TestCase):
    def setUp(self):
        self.base = {"mouth": Transform(), "jaw": Transform(),
                     "mouth_round": Transform()}

    def test_viseme_shapes_change_mouth_and_jaw(self):
        cue = VisemeCue(0., 1., "AI")
        pose = lip_sync_pose(self.base, .5, (cue,), transition=0.)
        self.assertGreater(pose["mouth"].sy, 1.)
        self.assertGreater(pose["jaw"].rotation, 0.)

    def test_coarticulation_normalizes_overlapping_visemes(self):
        cues = (VisemeCue(0., .8, "AI"), VisemeCue(.4, 1.2, "O"))
        weights = viseme_weights(.6, cues, transition=0.)
        self.assertAlmostEqual(sum(weights.values()), 1.)
        self.assertEqual(set(weights), {"AI", "O"})

    def test_silence_returns_neutral_shape(self):
        self.assertEqual(viseme_weights(2., (VisemeCue(0., 1., "AI"),)),
                         {"sil": 1.})
        self.assertEqual(lip_sync_pose(self.base, 2.,
                                       (VisemeCue(0., 1., "AI"),)), self.base)

    def test_intensity_and_optional_channels(self):
        self.assertEqual(lip_sync_pose(self.base, .5,
                         (VisemeCue(0., 1., "O"),), transition=0.,
                         intensity=0.), self.base)
        self.assertEqual(lip_sync_pose({"torso": Transform()}, .5,
                         (VisemeCue(0., 1., "O"),), transition=0.),
                         {"torso": Transform()})

    def test_invalid_cues_and_time_are_rejected(self):
        with self.assertRaises(ValueError):
            VisemeCue(1., 1., "AI")
        with self.assertRaises(ValueError):
            VisemeCue(0., 1., "not-a-viseme")
        with self.assertRaises(ValueError):
            viseme_weights(-1., ())
        with self.assertRaises(ValueError):
            viseme_weights(.2, (), transition=-.1)
        with self.assertRaises(TypeError):
            viseme_weights(.2, ("AI",))


if __name__ == "__main__":
    unittest.main()
