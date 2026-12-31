"""Specialized CPU 2D render engine for cinematic scene playback and export.

The engine coordinates the existing unified scene session and streaming FFmpeg
exporter. It deliberately keeps frame memory bounded and validates render
budgets before starting expensive work.
"""
from collections import deque
from dataclasses import dataclass
from math import isfinite
from threading import RLock
from time import perf_counter


@dataclass(frozen=True)
class RenderProfile:
    quality: int = 4
    safe_deformation: bool = True
    max_pixels: int = 8_294_400
    max_frames: int = 216_000
    max_fps: int = 120
    sample_capacity: int = 120

    def __post_init__(self):
        if type(self.quality) is not int or not 1 <= self.quality <= 4:
            raise ValueError("quality must be an integer from 1 to 4")
        if type(self.safe_deformation) is not bool:
            raise ValueError("safe_deformation must be boolean")
        for name in ("max_pixels", "max_frames", "max_fps", "sample_capacity"):
            value = getattr(self, name)
            if type(value) is not int or value < 1:
                raise ValueError(name + " must be a positive integer")
        if self.max_fps > 120:
            raise ValueError("max_fps cannot exceed 120")


class SpecializedRenderEngine:
    """Validated, sequential renderer with bounded timing telemetry."""

    API_VERSION = 1

    def __init__(self, profile=None):
        self.profile = profile or RenderProfile()
        if not isinstance(self.profile, RenderProfile):
            raise TypeError("profile must be RenderProfile")
        self._lock = RLock()
        self._samples = deque(maxlen=self.profile.sample_capacity)
        self._frames = 0
        self._failures = 0
        self._exports = 0
        self._primitive_frames = 0

    def _validate_viewport(self, viewport):
        if (not isinstance(viewport, (tuple, list)) or len(viewport) != 2
                or any(type(v) is not int or v < 1 for v in viewport)):
            raise ValueError("viewport must contain two positive integers")
        width, height = viewport
        if width * height > self.profile.max_pixels:
            raise ValueError("viewport exceeds configured pixel budget")
        return (width, height)

    def _validate_timing(self, duration, fps):
        if not isfinite(duration) or duration <= 0:
            raise ValueError("duration must be finite and positive")
        if type(fps) is not int or not 1 <= fps <= self.profile.max_fps:
            raise ValueError("fps exceeds configured render limits")
        count = int(duration * fps)
        if count < 1:
            raise ValueError("duration must produce at least one frame")
        if count > self.profile.max_frames:
            raise ValueError("export exceeds configured frame budget")
        return count

    def render_frame(self, session, time, camera, viewport, plan=None,
                     background=(0, 0, 0, 0)):
        """Render one RGBA frame using the unified scene session."""
        from PIL import Image
        size = self._validate_viewport(viewport)
        if not isfinite(time) or time < 0:
            raise ValueError("time must be finite and non-negative")
        if not callable(getattr(session, "frame", None)):
            raise TypeError("session must provide frame()")
        started = perf_counter()
        try:
            with self._lock:
                frame = session.frame(
                    time, camera, size, plan,
                    self.profile.quality, self.profile.safe_deformation,
                    background,
                )
                if not isinstance(frame, Image.Image) or frame.size != size:
                    raise RuntimeError("scene session returned an invalid frame")
                result = frame.convert("RGBA")
                self._frames += 1
                return result
        except Exception:
            with self._lock:
                self._failures += 1
            raise
        finally:
            elapsed = max(0.0, perf_counter() - started)
            with self._lock:
                self._samples.append(elapsed)

    def iter_frames(self, session, duration, fps, camera_at, viewport,
                    plan_at=None, background=(0, 0, 0, 0)):
        """Yield RGB frames sequentially; never accumulates a sequence in RAM."""
        from PIL import Image
        size = self._validate_viewport(viewport)
        count = self._validate_timing(duration, fps)
        if not callable(camera_at) or (plan_at is not None and not callable(plan_at)):
            raise TypeError("camera_at and plan_at must be callables")
        reset = getattr(session, "reset", None)
        if callable(reset):
            reset()
        for index in range(count):
            time = index / fps
            camera = camera_at(time)
            plan = plan_at(time) if plan_at else None
            yield self.render_frame(session, time, camera, size, plan, background).convert("RGB")

    def export_mp4(self, session, output, duration, fps, camera_at, viewport,
                   plan_at=None, dialogue=(), music=None):
        """Stream a validated scene directly to H.264 MP4 via the existing exporter."""
        from .video_export import export_session_mp4
        size = self._validate_viewport(viewport)
        count = self._validate_timing(duration, fps)
        if size[0] % 2 or size[1] % 2:
            raise ValueError("H.264 output requires even viewport dimensions")
        if not callable(camera_at) or (plan_at is not None and not callable(plan_at)):
            raise TypeError("camera_at and plan_at must be callables")
        with self._lock:
            result = export_session_mp4(
                session, output, duration, fps, camera_at, size, plan_at,
                dialogue, music, self.profile.quality,
                self.profile.safe_deformation,
            )
            self._exports += 1
            result["engine"] = "whatif.pro-render"
            result["frames"] = count
            return result

    def render_primitives(self, viewport, commands):
        """Render vector primitives through native Direct2D or Pillow fallback."""
        from .pro_render_backend import render_primitives
        size = self._validate_viewport(viewport)
        started = perf_counter()
        try:
            frame = render_primitives(size[0], size[1], commands)
            with self._lock:
                self._primitive_frames += 1
            return frame
        except Exception:
            with self._lock:
                self._failures += 1
            raise
        finally:
            elapsed = max(0.0, perf_counter() - started)
            with self._lock:
                self._samples.append(elapsed)

    @staticmethod
    def _backend_status():
        from .pro_render_backend import backend_status
        return backend_status()

    def report(self):
        with self._lock:
            samples = tuple(self._samples)
            ordered = sorted(samples)
            p95 = ordered[min(len(ordered) - 1, int((len(ordered) - 1) * .95))] if ordered else 0.0
            return {
                "engine": "whatif.pro-render",
                "api_version": self.API_VERSION,
                "backend": self._backend_status(),
                "frames_rendered": self._frames,
                "primitive_frames_rendered": self._primitive_frames,
                "exports_completed": self._exports,
                "failures": self._failures,
                "sample_count": len(samples),
                "mean_frame_ms": (sum(samples) / len(samples) * 1000) if samples else 0.0,
                "p95_frame_ms": p95 * 1000,
                "profile": {
                    "quality": self.profile.quality,
                    "safe_deformation": self.profile.safe_deformation,
                    "max_pixels": self.profile.max_pixels,
                    "max_frames": self.profile.max_frames,
                    "max_fps": self.profile.max_fps,
                },
            }
