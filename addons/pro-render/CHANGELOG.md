# Pro Render changelog

## 0.1.0 — First preview

- Add a Rust native extension using PyO3.
- Create a Direct3D 11 device and a Direct2D device context from the same DXGI device.
- Render filled rectangles, ellipses, and antialiased horizontal lines to RGBA frames.
- Preserve straight-alpha RGBA output for Python/Pillow interoperability.
- Fall back to the existing Pillow CPU renderer if the native extension or D3D11 device is unavailable.
- Add input limits and validation for dimensions, geometry, colors, and command counts.
- Add Windows CI to format-check, compile, package, and smoke-test the extension.

### Known limitations in 0.1.0

- The native primitive API is available through `SpecializedRenderEngine.render_primitives`.
- The existing scene-session `render_frame` and MP4 export pipeline remain Python/CPU based.
- Text shaping, image compositing, gradients, paths, and complete scene-graph integration are not part of this preview.
- Hardware output must be verified on a Windows machine with a compatible Direct3D 11 driver.
