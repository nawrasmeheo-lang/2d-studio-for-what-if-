import unittest

from rig2d.secondary_profiles import chain_binding, profile_names


class SecondaryProfileTests(unittest.TestCase):
    def test_profiles_cover_film_character_secondary_motion(self):
        self.assertEqual(set(profile_names()), {"hair", "cloth", "accessory", "tail", "scarf"})
        binding = chain_binding("hair", "head", ("hair_1", "hair_2"),
                                (12, 9), direction=(0, 1))
        self.assertEqual(binding.frequency, 11.0)
        self.assertEqual(binding.damping, .78)

    def test_custom_values_override_profile(self):
        binding = chain_binding("tail", "pelvis", ("tail_1",), (8,),
                                frequency=4, damping=.9)
        self.assertEqual(binding.frequency, 4)
        self.assertEqual(binding.damping, .9)

    def test_rejects_unknown_profile(self):
        with self.assertRaises(ValueError):
            chain_binding("wings", "root", ("wing",), (8,))


if __name__ == "__main__":
    unittest.main()
