"""Generate character rigs and environment backgrounds from a saved story plan."""
import argparse
import json

from rig2d.character_world import generate_character_world


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("story_plan", help="JSON plan created by rig2d.story_plan")
    parser.add_argument("output", help="directory for generated character and environment packages")
    parser.add_argument("--provider", choices=("openai", "gemini"), default="openai")
    parser.add_argument("--no-resume", action="store_true")
    args = parser.parse_args()
    result = generate_character_world(
        args.story_plan, args.output, provider=args.provider,
        resume=not args.no_resume,
    )
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
