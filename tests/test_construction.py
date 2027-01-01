import unittest

from rig2d.construction import (
    Blueprint, BlueprintPart, ConstructionSession, Inventory, Recipe,
)


class ConstructionTests(unittest.TestCase):
    def test_recipe_consumes_materials_atomically_and_adds_output(self):
        inventory = Inventory({"wood": 5, "iron": 2})
        recipe = Recipe("axe", "Craft axe", {"wood": 3, "iron": 2}, "axe", 1)
        self.assertTrue(inventory.craft(recipe))
        self.assertEqual(inventory.count("wood"), 2)
        self.assertEqual(inventory.count("iron"), 0)
        self.assertEqual(inventory.count("axe"), 1)

    def test_insufficient_recipe_materials_do_not_mutate_inventory(self):
        inventory = Inventory({"wood": 2})
        recipe = Recipe("table", "Craft table", {"wood": 4}, "table")
        with self.assertRaises(ValueError):
            inventory.craft(recipe)
        self.assertEqual(inventory.items, {"wood": 2})

    def test_blueprint_rejects_dependency_cycles(self):
        parts = (
            BlueprintPart("a", "wall", (0, 0), (32, 64), 1, requires=("b",)),
            BlueprintPart("b", "roof", (0, 0), (32, 32), 2, requires=("a",)),
        )
        with self.assertRaises(ValueError):
            Blueprint("house", "House", 16, parts)

    def test_construction_snaps_grid_and_requires_dependencies(self):
        parts = (
            BlueprintPart("foundation", "foundation", (0, 0), (64, 16), 0,
                          materials={"stone": 2}),
            BlueprintPart("wall", "wall", (0, 16), (64, 64), 1,
                          requires=("foundation",), materials={"wood": 3}),
        )
        blueprint = Blueprint("cabin", "Cabin", 16, parts)
        inventory = Inventory({"stone": 2, "wood": 3})
        session = ConstructionSession(blueprint, inventory)
        with self.assertRaises(ValueError):
            session.place("wall", (17, 33))
        self.assertEqual(session.place("foundation", (17, 7)), (16.0, 0.0))
        self.assertEqual(session.place("wall", (17, 33)), (16.0, 32.0))
        self.assertEqual(session.progress, 1.0)
        self.assertTrue(session.complete)
        with self.assertRaises(ValueError):
            session.place("wall", (32, 32))
        self.assertEqual(inventory.count("wood"), 0)


if __name__ == "__main__":
    unittest.main()
