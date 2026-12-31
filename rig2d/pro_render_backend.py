"""Optional Rust Direct2D/Direct3D 11 renderer and safe Pillow fallback."""

try:
    from _pro_render_native import backend_info as _native_backend_info
    from _pro_render_native import probe_hardware as _native_probe_hardware
    from _pro_render_native import render_rgba as _native_render_rgba
except ImportError:
    _native_backend_info = None
    _native_probe_hardware = None
    _native_render_rgba = None
_native_error = None


def backend_status():
    """Report native capability separately from the active scene-frame path."""
    if _native_backend_info is None or _native_probe_hardware is None:
        return {
            "backend": "cpu-fallback",
            "api": "Pillow/CPU",
            "hardware_available": False,
            "native_module_loaded": False,
            "native_primitives_available": False,
            "scene_frame_path": "python-cpu",
            "detail": "Rust extension is not installed; Python CPU rendering remains active.",
        }

    backend, api = _native_backend_info()
    available, detail = _native_probe_hardware()
    return {
        "backend": backend if available else "cpu-fallback",
        "api": api if available else "Pillow/CPU",
        "hardware_available": bool(available),
        "native_module_loaded": True,
        "native_primitives_available": bool(available and _native_render_rgba),
        "scene_frame_path": "python-cpu",
        "detail": _native_error or detail,
    }


def render_primitives(width, height, commands):
    """Render vector primitives to a Pillow RGBA image.

    Commands are dictionaries with type (rect, ellipse, line), x, y, width,
    height and an RGBA color tuple. Native Direct2D is used when available;
    otherwise the same contract is rendered with Pillow.
    """
    from PIL import Image, ImageDraw

    if type(width) is not int or type(height) is not int or not (
        1 <= width <= 8192 and 1 <= height <= 8192 and width * height <= 33_554_432
    ):
        raise ValueError("frame dimensions exceed renderer limits")
    commands = tuple(commands)
    if len(commands) > 10_000:
        raise ValueError("too many drawing commands")

    kind_ids = {"rect": 0, "ellipse": 1, "line": 2}
    native_commands = []
    normalized = []
    for command in commands:
        if not isinstance(command, dict):
            raise TypeError("each drawing command must be a dictionary")
        kind = command.get("type")
        if kind not in kind_ids:
            raise ValueError("primitive type must be rect, ellipse or line")
        x, y = float(command.get("x", 0)), float(command.get("y", 0))
        w, h = float(command.get("width", 0)), float(command.get("height", 0))
        color = command.get("color", (255, 255, 255, 255))
        if (len(color) != 4 or any(type(c) is not int or not 0 <= c <= 255 for c in color)
                or not all(map(__import__("math").isfinite, (x, y, w, h)))
                or w < 0 or h < 0):
            raise ValueError("invalid primitive geometry or RGBA color")
        normalized.append((kind, x, y, w, h, tuple(color)))
        native_commands.append((kind_ids[kind], x, y, w, h, *color))

    global _native_error
    if _native_render_rgba is not None:
        try:
            pixels, _backend = _native_render_rgba(width, height, native_commands)
            _native_error = None
            return Image.frombytes("RGBA", (width, height), bytes(pixels))
        except RuntimeError as error:
            _native_error = str(error)

    image = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    draw = ImageDraw.Draw(image)
    for kind, x, y, w, h, color in normalized:
        bounds = (x, y, x + w, y + h)
        if kind == "rect":
            draw.rectangle(bounds, fill=color)
        elif kind == "ellipse":
            draw.ellipse(bounds, fill=color)
        else:
            draw.line((x, y, x + w, y + h), fill=color, width=max(1, round(h)))
    return image
