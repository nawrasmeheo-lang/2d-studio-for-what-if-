"""End-to-end offline story planning, shot rendering and MP4 assembly."""
import argparse
import json
import shutil
import subprocess
import tempfile
from pathlib import Path

from plan_story import plan_story
from produce_scene import produce_manifest


def _concat_quote(path: Path) -> str:
    # FFmpeg concat-demuxer single-quote escaping.
    value = path.resolve().as_posix().replace("'", "'\\''")
    return "file '" + value + "'"


def produce_story(story_path, environment, character, output, fps=24,
                  viewport=(1280, 720), quality=2, seconds_per_scene=4.0,
                  ai_provider=None, narration=None):
    story_path = Path(story_path).resolve()
    output = Path(output).resolve()
    output.parent.mkdir(parents=True, exist_ok=True)
    env_path = Path(environment).resolve()
    manifests = plan_story(
        story_path.read_text(encoding="utf-8"),
        {"default": env_path},
        character,
        seconds_per_scene=seconds_per_scene,
        ai_provider=ai_provider,
    )
    shot_paths = []
    for index, manifest in enumerate(manifests, start=1):
        shot = output.parent / (output.stem + f".shot-{index:03d}.mp4")
        produce_manifest(manifest, shot, viewport, fps, quality)
        shot_paths.append(shot)
    if len(shot_paths) == 1:
        shot_paths[0].replace(output)
    else:
        ffmpeg = shutil.which("ffmpeg")
        if not ffmpeg:
            raise RuntimeError("FFmpeg is required to assemble multiple shots")
        with tempfile.NamedTemporaryFile("w", encoding="utf-8", suffix=".txt",
                                         dir=output.parent, delete=False) as handle:
            list_path = Path(handle.name)
            handle.write("\n".join(_concat_quote(path) for path in shot_paths) + "\n")
        try:
            subprocess.run(
                [ffmpeg, "-y", "-f", "concat", "-safe", "0", "-i", str(list_path),
                 "-c", "copy", str(output)],
                check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
            )
        finally:
            list_path.unlink(missing_ok=True)
            for path in shot_paths:
                path.unlink(missing_ok=True)
    if narration:
        narration_path = Path(narration).resolve()
        if not narration_path.is_file():
            raise FileNotFoundError(f"narration audio not found: {narration_path}")
        ffmpeg = shutil.which("ffmpeg")
        if not ffmpeg:
            raise RuntimeError("FFmpeg is required to mix narration into the episode")
        muxed = output.with_name(output.stem + ".with-audio" + output.suffix)
        subprocess.run(
            [ffmpeg, "-y", "-i", str(output), "-i", str(narration_path),
             "-map", "0:v:0", "-map", "1:a:0", "-c:v", "copy",
             "-c:a", "aac", "-shortest", str(muxed)],
            check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
        )
        muxed.replace(output)
    return {"output": str(output), "shots": len(manifests),
            "duration_seconds": len(manifests) * float(seconds_per_scene),
            "narration": str(Path(narration).resolve()) if narration else None}


def main():
    parser = argparse.ArgumentParser(description="Generate an MP4 episode from a text story")
    parser.add_argument("story", help="UTF-8 story text file")
    parser.add_argument("--environment", required=True, help="Environment JSON manifest")
    parser.add_argument("--character", required=True, help="Character JSON path relative to the environment directory")
    parser.add_argument("--output", default="output/episode.mp4")
    parser.add_argument("--fps", type=int, default=24)
    parser.add_argument("--width", type=int, default=1280)
    parser.add_argument("--height", type=int, default=720)
    parser.add_argument("--quality", type=int, default=2)
    parser.add_argument("--seconds-per-scene", type=float, default=4.0)
    parser.add_argument("--ai-provider", choices=("openai", "gemini"), help="Use AI story direction")
    parser.add_argument("--narration", help="Optional narration audio file to mux into the episode")
    args = parser.parse_args()
    result = produce_story(args.story, args.environment, args.character,
                           args.output, args.fps, (args.width, args.height),
                           args.quality, args.seconds_per_scene, args.ai_provider, args.narration)
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
