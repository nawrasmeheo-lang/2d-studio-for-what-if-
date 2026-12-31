"""Addon entry point for the What If specialized 2D render engine."""
from rig2d.specialized_renderer import RenderProfile, SpecializedRenderEngine


class ProRenderAddon:
    def start(self, context):
        self.context = context
        context.services["publish"](
            "render.engine.create",
            self.create_engine,
        )

    @staticmethod
    def create_engine(profile=None):
        if profile is not None and not isinstance(profile, RenderProfile):
            raise TypeError("profile must be RenderProfile")
        return SpecializedRenderEngine(profile)

    def stop(self):
        self.context = None


def create_addon():
    return ProRenderAddon()
