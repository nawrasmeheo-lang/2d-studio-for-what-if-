# Pro Render — first native renderer preview

Pro Render adds an optional Rust vector-rendering backend to What If Studio 2D. The addon preserves the existing Python scene/export API and never requires Direct3D 12, Vulkan, or a game engine.

## Rendering backend

On Windows, the native extension creates a Direct3D 11 device and a Direct2D device context from that same DXGI device. It renders to a WIC-backed premultiplied-BGRA surface and returns straight RGBA pixels to Python.

Supported native primitives in this first preview:
- filled rectangles;
- filled ellipses;
- antialiased lines;
- transparent RGBA output.

The native API is bounded to 8192 pixels per dimension, 33,554,432 pixels per frame, and 10,000 drawing commands per frame. Invalid geometry, non-finite coordinates, unsupported primitive kinds, and oversized frames are rejected before rendering.

If the extension is not installed or Direct3D 11 initialization fails, the same primitive API uses Pillow on CPU. The normal scene-session `render_frame` and MP4 export still use the existing Python scene pipeline in this preview; they are not yet GPU-accelerated. The default scene quality is set to level 4/4. H.264 export uses CRF 12, the `slow` preset, High profile, and `yuv420p` for broad playback compatibility. This prioritizes image fidelity over encoding speed and creates larger files; it does not yet mean the full scene renderer is GPU-accelerated. The `render_primitives` API is the native vector-rendering entry point.

## Requirements

- Windows with a Direct3D 11 runtime and a compatible graphics driver for the native path. The device creation request is capped at D3D feature level 11.0 and can accept feature levels 10.1 and 10.0. Direct3D 12 is not required.
- Python 3.10 or newer and the project's regular Python dependencies.
- Rust stable with the MSVC toolchain and Windows SDK only when building the native extension from source.

## Build the native extension

From the repository root in a Windows PowerShell terminal:

```powershell
python -m pip install maturin
maturin build --manifest-path addons/pro-render/native/Cargo.toml --release --out dist
python -m pip install (Get-ChildItem dist\*.whl | Select-Object -First 1).FullName
```

The Python-only app remains usable without compiling Rust.

## Python API

```python
from rig2d.specialized_renderer import SpecializedRenderEngine

engine = SpecializedRenderEngine()
frame = engine.render_primitives(
    (1280, 720),
    [
        {"type": "rect", "x": 80, "y": 60, "width": 320, "height": 180, "color": (25, 45, 80, 255)},
        {"type": "ellipse", "x": 460, "y": 80, "width": 180, "height": 180, "color": (240, 150, 70, 220)},
        {"type": "line", "x": 80, "y": 300, "width": 500, "height": 4, "color": (255, 255, 255, 255)},
    ],
)
frame.save("pro-render-preview.png")
print(engine.report()["backend"])
```

Primitive command types are `rect`, `ellipse`, and `line`. Geometry uses pixel coordinates. Colors are 8-bit straight RGBA tuples. For a line, height sets its stroke width and width sets its horizontal delta.

## Verification

The Windows GitHub Actions workflow checks formatting, compiles the Rust extension, builds a Python wheel, installs it, and runs a native pixel-output smoke test when a D3D11 device is available. The general Python test suite checks the matching Pillow fallback and public API.

This is the first native renderer preview, not a claim that the complete scene graph, text shaping, image compositing, or final MP4 pipeline has moved to Direct2D. Those integrations require separate end-to-end and visual tests.
