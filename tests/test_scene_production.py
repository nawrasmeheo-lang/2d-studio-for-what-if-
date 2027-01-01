import tempfile
import unittest
from pathlib import Path
from PIL import Image, ImageDraw
from rig2d.environment import Environment, Layer
from rig2d.environment_render import EnvironmentRenderer
from rig2d.scene_schema import Scene, Actor, CameraKey
from rig2d.scene_production import build_scene_session


class Player:
    def frame(self, t, size, quality=2, safe=True):
        return Image.new("RGBA", size, (255, 0, 0, 255))

    def reset(self):
        pass


class MultiActorPlayer:
    def __init__(self, color):
        part = type("Part", (), {"texture": Image.new("RGBA", (100, 80))})()
        rig = type("Rig", (), {
            "bind": {"root": (1, 0, 50, 0, 1, 60, 0, 0, 1)}
        })()
        self.character = type("Character", (), {
            "parts": (part,), "rig": rig
        })()
        self.color = color
        self.requested_size = None

    def frame(self, t, size, quality=2, safe=True):
        self.requested_size = size
        image = Image.new("RGBA", size, (0, 0, 0, 0))
        draw = ImageDraw.Draw(image)
        draw.rectangle((40, 50, 60, 70), fill=self.color)
        return image

    def reset(self):
        pass


class SceneProductionTests(unittest.TestCase):
    def test_build_scene(self):
        with tempfile.TemporaryDirectory() as d:
            Image.new("RGBA", (20, 20), "white").save(Path(d) / "bg.png")
            env = Environment((20, 20), (Layer("bg.png"),), {"center": (10, 10)})
            scene = Scene(env, 2, (Actor("hero", "hero.json", "center"),),
                          (CameraKey(0, (10, 10), 1),))
            session, camera = build_scene_session(
                scene, EnvironmentRenderer(d), {"hero": Player()}, (20, 20))
            out = session.frame(0, camera(0), (20, 20))
            self.assertEqual(out.getpixel((10, 10)), (255, 0, 0, 255))

    def test_explicit_actor_position_overrides_named_anchor(self):
        env = Environment((320, 180), (), {"center": (160, 90)})
        actor = Actor("hero", "hero.json", "center", position=(150, 100))
        scene = Scene(env, 1, (actor,))
        player = MultiActorPlayer((255, 0, 0, 255))
        with tempfile.TemporaryDirectory() as d:
            session, camera = build_scene_session(
                scene, EnvironmentRenderer(d), {"hero": player}, (320, 180))
            frame = session.frame(0, camera(0), (320, 180), quality=1)
        self.assertEqual(frame.getpixel((150, 100)), (255, 0, 0, 255))
        self.assertNotEqual(frame.getpixel((160, 90)), (255, 0, 0, 255))

    def test_missing_player(self):
        env = Environment((10, 10), (), {"center": (5, 5)})
        scene = Scene(env, 1, (Actor("hero", "hero.json", "center"),))
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaises(KeyError):
                build_scene_session(scene, EnvironmentRenderer(d), {}, (10, 10))

    def test_three_characters_keep_separate_screen_positions(self):
        colors = {
            "red": (255, 0, 0, 255),
            "green": (0, 255, 0, 255),
            "blue": (0, 0, 255, 255),
        }
        anchors = {"left": (60, 100), "center": (160, 100), "right": (260, 100)}
        actors = tuple(
            Actor(name, name + ".json", anchor, scale=0.6, z=index)
            for index, (name, anchor) in enumerate(
                (("red", "left"), ("green", "center"), ("blue", "right")))
        )
        env = Environment((320, 180), (), anchors)
        scene = Scene(env, 1, actors)
        players = {name: MultiActorPlayer(color) for name, color in colors.items()}
        with tempfile.TemporaryDirectory() as d:
            session, camera = build_scene_session(scene, EnvironmentRenderer(d),
                                                  players, (320, 180))
            frame = session.frame(0, camera(0), (320, 180), quality=1)
        actor_positions = {"red": anchors["left"], "green": anchors["center"], "blue": anchors["right"]}
        for name, (x, y) in actor_positions.items():
            color = colors[name]
            self.assertEqual(players[name].requested_size, (100, 80))
            region = frame.crop((x - 5, y - 5, x + 6, y + 6))
            self.assertIn(color, region.getdata(), name + " actor missing at its anchor")
        self.assertNotEqual(frame.getpixel((60, 100)), frame.getpixel((160, 100)))
        self.assertNotEqual(frame.getpixel((160, 100)), frame.getpixel((260, 100)))
