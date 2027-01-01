"""Addon entry point for the What If specialized 2D render engine."""
from rig2d.addon_contributions import Contribution
from rig2d.specialized_renderer import RenderProfile, SpecializedRenderEngine


class ProRenderAddon:
    def start(self, context):
        # Preserve the original service contract for existing integrations.
        context.services["publish"]("render.engine.create", self.create_engine)
        context.services["contribute"](Contribution(
            "render.engine",
            "pro-render.engine",
            "Pro Render",
            self.create_engine,
            metadata={"api_version": SpecializedRenderEngine.API_VERSION},
        ))

    @staticmethod
    def create_engine(profile=None):
        if profile is not None and not isinstance(profile, RenderProfile):
            raise TypeError("profile must be RenderProfile")
        return SpecializedRenderEngine(profile)

    def stop(self):
        pass


def create_addon():
    return ProRenderAddon()
