"""Create a provider-neutral AI character generation request from a brief JSON file."""
import argparse
import json
from pathlib import Path

from rig2d.character_generation import CharacterBrief, write_generation_request


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("brief", help="JSON file containing name and description")
    parser.add_argument("character_id", help="stable character identity key")
    parser.add_argument("output", help="directory for generation_request.json and generation_prompt.txt")
    args = parser.parse_args()
    data = json.loads(Path(args.brief).read_text(encoding="utf-8"))
    for key in ("palette", "distinguishing_features", "avoid", "canvas"):
        if key in data:
            data[key] = tuple(data[key])
    brief = CharacterBrief(**data)
    result = write_generation_request(brief, args.character_id, args.output)
    print(f"Generation request created: {result}")


if __name__ == "__main__":
    main()
