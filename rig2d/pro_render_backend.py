"""Optional native backend discovery for the Pro Render addon.

The Python renderer remains the safe fallback until the native frame-surface
implementation is installed and explicitly selected.
"""

try:
    from _pro_render_native import backend_info as _native_backend_info
    from _pro_render_native import probe_hardware as _native_probe_hardware
except ImportError:
    _native_backend_info = None
    _native_probe_hardware = None


def backend_status():
    """Return truthful backend availability without requiring native binaries."""
    if _native_backend_info is None or _native_probe_hardware is None:
        return {
            "backend": "cpu-fallback",
            "api": "Pillow/CPU",
            "hardware_available": False,
            "native_module_loaded": False,
            "render_path": "python-cpu",
            "detail": "Native Rust extension is not installed; using the existing CPU renderer.",
        }

    backend, api = _native_backend_info()
    available, detail = _native_probe_hardware()
    return {
        "backend": backend if available else "cpu-fallback",
        "api": api if available else "Pillow/CPU",
        "hardware_available": bool(available),
        "native_module_loaded": True,
        "render_path": "python-cpu",
        "detail": detail,
    }
