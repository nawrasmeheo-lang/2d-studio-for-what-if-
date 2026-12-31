"""Create a provider-neutral AI character generation request from a brief JSON file."""
import argparse
import json
from pathlib import Path

from rig2d.character_generation import CharacterBrief, write_generation_request, build_character_prompt
from rig2d.ai_images import generate_image


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("brief", help="JSON file containing name and description")
    parser.add_argument("character_id", help="stable character identity key")
    parser.add_argument("output", help="directory for generation_request.json and generation_prompt.txt")
    parser.add_argument("--generate-concept", action="store_true", help="Generate a concept-sheet PNG using the selected image provider")
    parser.add_argument("--provider", choices=("openai", "gemini"), default=None)
    args = parser.parse_args()
    data = json.loads(Path(args.brief).read_text(encoding="utf-8"))
    for key in ("palette", "distinguishing_features", "avoid", "canvas"):
        if key in data:
            data[key] = tuple(data[key])
    brief = CharacterBrief(**data)
    result = write_generation_request(brief, args.character_id, args.output)
    print(f"Generation request created: {result}")
    if args.generate_concept:
        image_path = Path(args.output) / "references" / "model_sheet.png"
        generate_image(build_character_prompt(brief) + "\\nRender OUTPUT A as a single clean character model-sheet reference image.", image_path, provider=args.provider)
        print(f"Concept reference created: {image_path}")


if __name__ == "__main__":
    main()
