"""Managed built-in animation session; reusable across frames."""
from .addon_bootstrap import create_runtime
from .addon_metrics import Metrics

class AnimationSession:
    def __init__(self, native_mesh=False):
        self.runtime = create_runtime(native_mesh=native_mesh)
        self.closed = False
        self.metrics = Metrics()
        try:
            self.runtime.enable("skin")
            self.runtime.enable("animation")
            self.runtime.enable("physics")
        except Exception:
            self.close()
            raise

    def _call(self, service, *args):
        if self.closed:
            raise RuntimeError("session closed")
        return self.metrics.call(self.runtime.registry, service, *args)

    def report(self):
        return self.metrics.report()

    def sample(self, clip, time):
        return self._call("animation.sample", clip, time)

    def deform(self, rig, skin, pose=None):
        return self._call("skin.deform", rig, skin, pose)

    def render_character(self, character, pose, size, quality=2, safe=True):
        from .addon_scene_render import render_character
        return render_character(self, character, pose, size, quality, safe)

    def render_frame(self, character, clip, time, size, quality=2, safe=True):
        return self.render_character(character, self.sample(clip,time), size, quality, safe)

    def frame(self, rig, skin, clip, time):
        return self.deform(rig, skin, self.sample(clip, time))

    def close(self):
        if not self.closed:
            try:
                active = [name for name, entry in self.runtime.entries.items() if entry.state == "active"]
                for name in reversed(self.runtime.order(active)):
                    if self.runtime.entries[name].state == "active":
                        self.runtime.disable(name)
            finally:
                self.closed = True

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.close()
