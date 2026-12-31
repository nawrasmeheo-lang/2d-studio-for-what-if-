"""Render a short Pro Render demo and stream every frame directly to FFmpeg."""
import argparse
import shutil
import subprocess
import sys
from pathlib import Path

from rig2d.specialized_renderer import SpecializedRenderEngine


def frame_commands(width, height, index, fps):
    t = index / fps
    x = int((width - 100) * ((t * 0.65) % 1.0))
    y = int(height * 0.40 + 35 * __import__("math").sin(t * 3.0))
    return [
        {"type": "rect", "x": 0, "y": 0, "width": width, "height": height,
         "color": (22, 29, 48, 255)},
        {"type": "rect", "x": 0, "y": int(height * 0.78), "width": width,
         "height": int(height * 0.22), "color": (35, 83, 67, 255)},
        {"type": "rect", "x": 70, "y": 65, "width": 150, "height": 95,
         "color": (50, 77, 116, 255)},
        {"type": "ellipse", "x": x, "y": y, "width": 72, "height": 72,
         "color": (255, 177, 75, 255)},
        {"type": "line", "x": 30, "y": int(height * 0.78), "width": width - 60,
         "height": 3, "color": (220, 230, 240, 255)},
    ]


def main():
    parser = argparse.ArgumentParser(description="Render a Pro Render test MP4 through FFmpeg.")
    parser.add_argument("--output", default="output/pro-render-test.mp4")
    parser.add_argument("--duration", type=float, default=5.0)
    parser.add_argument("--fps", type=int, default=24)
    parser.add_argument("--width", type=int, default=640)
    parser.add_argument("--height", type=int, default=360)
    args = parser.parse_args()

    if args.duration <= 0 or not 1 <= args.fps <= 60:
        parser.error("duration must be positive and fps must be between 1 and 60")
    if args.width < 64 or args.height < 64 or args.width % 2 or args.height % 2:
        parser.error("width and height must be even integers of at least 64")
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        print("ERROR: FFmpeg was not found on PATH.", file=sys.stderr)
        return 2

    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    total = int(args.duration * args.fps)
    engine = SpecializedRenderEngine()
    command = [
        ffmpeg, "-y", "-hide_banner", "-loglevel", "error",
        "-f", "rawvideo", "-pixel_format", "rgb24",
        "-video_size", f"{args.width}x{args.height}",
        "-framerate", str(args.fps), "-i", "-",
        "-an", "-c:v", "libx264", "-preset", "veryfast",
        "-crf", "18", "-pix_fmt", "yuv420p",
        "-movflags", "+faststart", str(output),
    ]
    process = subprocess.Popen(command, stdin=subprocess.PIPE, stderr=subprocess.PIPE)
    try:
        for index in range(total):
            image = engine.render_primitives(
                (args.width, args.height),
                frame_commands(args.width, args.height, index, args.fps),
            )
            process.stdin.write(image.convert("RGB").tobytes())
        process.stdin.close()
        error = process.stderr.read().decode("utf-8", errors="replace")
        code = process.wait()
    except BaseException:
        if process.poll() is None:
            process.kill()
        process.wait()
        raise

    if code != 0:
        print("FFmpeg failed: " + error, file=sys.stderr)
        return code
    if not output.is_file() or output.stat().st_size == 0:
        print("ERROR: FFmpeg did not create a valid output file.", file=sys.stderr)
        return 3

    print(f"SUCCESS: {output.resolve()}")
    print(f"Frames: {total} | FPS: {args.fps} | Duration: {total / args.fps:.2f}s")
    print(f"File size: {output.stat().st_size} bytes")
    print(f"Renderer backend: {engine.report()['backend']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
