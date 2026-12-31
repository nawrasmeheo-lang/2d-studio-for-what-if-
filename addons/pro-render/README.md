# Pro Render native backend

Pro Render keeps the existing Python scene/export contract and adds an optional
Rust native backend.

## First native milestone

The Rust extension in `native/` probes the Windows hardware path by creating:

- a Direct3D 11 device with BGRA support (feature levels 11.0, 10.1 or 10.0);
- a Direct2D factory.

The Direct3D 11 API is the maximum graphics API requirement. Direct3D 12 and
Vulkan are not required. On systems where the native extension is absent or
hardware initialization fails, the addon reports and retains the Python CPU
fallback.

This milestone is backend initialization only. It does **not** yet route scene
pixels through Direct2D; native drawing, swap-chain/surface ownership, and
frame transfer are subsequent implementation steps.

## Build

On Windows with the Rust MSVC toolchain and Windows SDK installed:

```powershell
cd addons/pro-render/native
cargo check
cargo test
```

The Python extension uses the stable Python 3.10 ABI. Packaging/installing the
extension into the application environment is intentionally separate from the
normal Python-only installation.
