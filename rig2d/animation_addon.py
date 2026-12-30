"""Fourth batch: pluggable keyed animation sampling."""
from .animation import Clip

class AnimationAddon:
    def start(self, context):
        context.services["publish"]("animation.sample", self.sample)

    def sample(self, clip, time):
        if not isinstance(clip, Clip):
            raise TypeError("expected Clip")
        return clip.sample(time)

    def stop(self):
        pass
