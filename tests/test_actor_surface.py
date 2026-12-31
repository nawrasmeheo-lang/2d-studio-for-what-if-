import unittest
from PIL import Image
from rig2d.actor_surface import ActorPlacement, actor_surface
from rig2d.camera2d import CameraState


class Player:
    def frame(self, t, size, quality=2, safe=True):
        im = Image.new("RGBA", size)
        im.putpixel((2, 2), (255, 0, 0, 255))
        return im


class NativeCanvasPlayer:
    class Character:
        class Part:
            texture = Image.new("RGBA", (100, 200))
        parts = (Part(),)

        class Rig:
            bind = {"root": (1, 0, 50, 0, 1, 140, 0, 0, 1)}
        rig = Rig()

    character = Character()

    def __init__(self):
        self.requested_size = None

    def frame(self, t, size, quality=2, safe=True):
        self.requested_size = size
        im = Image.new("RGBA", size)
        im.putpixel((50, 140), (255, 0, 0, 255))
        im.putpixel((50, 20), (0, 255, 0, 255))
        return im


class ActorSurfaceTests(unittest.TestCase):
    def test_anchor(self):
        p = ActorPlacement((5, 5), (2, 2))
        s = actor_surface(Player(), 0, CameraState((5, 5)), (10, 10), p)
        self.assertEqual(s.image.getpixel((5, 5)), (255, 0, 0, 255))

    def test_camera_translation(self):
        p = ActorPlacement((5, 5), (2, 2))
        s = actor_surface(Player(), 0, CameraState((3, 5)), (10, 10), p)
        self.assertEqual(s.image.getpixel((7, 5)), (255, 0, 0, 255))

    def test_invalid_scale(self):
        with self.assertRaises(ValueError):
            ActorPlacement((0, 0), (0, 0), scale=0)

    def test_native_canvas_is_rendered_and_root_is_placed_at_world_anchor(self):
        player = NativeCanvasPlayer()
        self.assertEqual(player.Character.parts[0].texture.size, (100, 200))
        placement = ActorPlacement((160, 100), (50, 140))
        surface = actor_surface(player, 0, CameraState((160, 100)),
                                (320, 180), placement, quality=1)
        self.assertEqual(player.requested_size, (100, 200))
        self.assertEqual(surface.image.getpixel((160, 100)), (255, 0, 0, 255))
        self.assertEqual(surface.image.getpixel((160, -20)) if False else
                         surface.image.getpixel((160, 0)), (0, 0, 0, 0))
