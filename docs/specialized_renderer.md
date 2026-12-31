# What If Pro Render (first addon)

A specialized 2D cinematic rendering addon for What If Studio. It uses the
existing unified scene session, depth compositor, lighting/effects pipeline,
character playback and streaming FFmpeg exporter. It is not a game engine and
does not replace the editor.

## Install / activate

The addon is discovered from the repository's `addons/` directory. Load it
with the trusted addon discovery/runtime API:

```python
from rig2d.addon_discovery import install
from rig2d.addon_runtime import Runtime

runtime = Runtime()
install(runtime, "addons")
runtime.enable("pro-render")
create_engine = runtime.registry.resolve("render.engine.create").handler
engine = create_engine()
```

## API

- `engine.render_frame(session, time, camera, viewport, plan=None)` renders one
  RGBA frame from a `UnifiedSceneSession`.
- `engine.iter_frames(session, duration, fps, camera_at, viewport, plan_at=None)`
  yields RGB frames sequentially without accumulating a full film in memory.
- `engine.export_mp4(...)` streams a validated scene to H.264 MP4 through the
  existing FFmpeg exporter, including optional dialogue/music tracks.
- `engine.report()` returns bounded frame timing, failure, and export metrics.

## Render limits

The default profile targets up to 4K UHD (8,294,400 pixels), 120 fps, and
216,000 frames per export (30 minutes at 120 fps). Frame iteration is sequential
and memory-bounded. H.264 export requires even viewport dimensions and FFmpeg
on PATH. The current backend is Pillow/CPU; optional native mesh acceleration
remains separate and is not required.

## Verification

Run `python -m pytest -q tests/test_specialized_renderer.py tests/test_video_export.py tests/test_addon_discovery.py tests/test_addon_runtime.py`.
