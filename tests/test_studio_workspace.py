import unittest

from rig2d.studio_workspace import SceneCatalog


class SceneCatalogTests(unittest.TestCase):
    def test_starts_with_three_default_scene_names(self):
        catalog = SceneCatalog()
        self.assertEqual(list(catalog.names), [
            "Scene 01", "Scene 02", "Scene 03",
        ])

    def test_add_scene_appends_a_unique_name(self):
        catalog = SceneCatalog()
        index = catalog.add("Forest")
        self.assertEqual(index, 3)
        self.assertEqual(catalog.names[-1], "Forest")
        self.assertEqual(catalog.add("Forest"), 4)
        self.assertEqual(catalog.names[-1], "Forest 2")

    def test_duplicate_copies_all_scene_state_maps(self):
        catalog = SceneCatalog(["Intro", "Forest"])
        maps = {
            "keys": {"0": {0: {"head": [1, 2, 3]}}, "1": {24: {"head": [4, 5, 6]}}},
            "objects": {"0": [{"kind": "tree"}], "1": [{"kind": "lamp"}]},
            "backgrounds": {"1": "#123456"},
        }
        index = catalog.duplicate(1, maps)
        self.assertEqual(index, 2)
        self.assertEqual(catalog.names[2], "Forest Copy")
        self.assertEqual(maps["keys"]["2"], maps["keys"]["1"])
        self.assertEqual(maps["objects"]["2"], maps["objects"]["1"])
        self.assertEqual(maps["backgrounds"]["2"], maps["backgrounds"]["1"])
        maps["objects"]["2"][0]["kind"] = "chair"
        self.assertEqual(maps["objects"]["1"][0]["kind"], "lamp")

    def test_rename_rejects_blank_name_and_trims_whitespace(self):
        catalog = SceneCatalog(["Intro"])
        self.assertEqual(catalog.rename(0, "  Opening  "), "Opening")
        with self.assertRaises(ValueError):
            catalog.rename(0, "   ")
        self.assertEqual(list(catalog.names), ["Opening"])

    def test_remove_scene_remaps_every_state_map_without_aliasing(self):
        catalog = SceneCatalog(["Intro", "Forest", "Final"])
        maps = {
            "keys": {"0": {"a": 1}, "1": {"b": 2}, "2": {"c": 3}},
            "poses": {"0": [0], "1": [1], "2": [2]},
            "backgrounds": {"2": "#abcdef"},
        }
        catalog.remove(1, maps)
        self.assertEqual(list(catalog.names), ["Intro", "Final"])
        self.assertEqual(maps["keys"], {"0": {"a": 1}, "1": {"c": 3}})
        self.assertEqual(maps["poses"], {"0": [0], "1": [2]})
        self.assertEqual(maps["backgrounds"], {"1": "#abcdef"})

    def test_remove_last_scene_is_rejected(self):
        catalog = SceneCatalog(["Only"])
        with self.assertRaises(ValueError):
            catalog.remove(0, {})


if __name__ == "__main__":
    unittest.main()
