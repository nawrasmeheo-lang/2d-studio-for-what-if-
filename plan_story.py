"""Turn a plain-text story into renderable scene-manifest files."""
import argparse
import json
from pathlib import Path
from rig2d.story_adapter import plan_story

def main():
    parser = argparse.ArgumentParser(description="Plan a story as automatic 2D scene manifests")
    parser.add_argument("story", help="UTF-8 text file containing the story")
    parser.add_argument("--environment", required=True, help="Environment JSON manifest")
    parser.add_argument("--character", required=True, help="Character JSON path relative to the environment directory")
    parser.add_argument("--seconds-per-scene", type=float, default=4.0)
    parser.add_argument("--character-id", default="hero")
    parser.add_argument("--ai-provider", choices=("openai", "gemini"), help="Use an AI model to interpret the story")
    args = parser.parse_args()
    outputs = plan_story(
        Path(args.story).read_text(encoding="utf-8"),
        {"default": args.environment},
        args.character,
        seconds_per_scene=args.seconds_per_scene,
        character_id=args.character_id,
        ai_provider=args.ai_provider,
    )
    print(json.dumps({"scene_manifests": [str(path) for path in outputs]}, ensure_ascii=False, indent=2))

if __name__ == "__main__":
    main()
