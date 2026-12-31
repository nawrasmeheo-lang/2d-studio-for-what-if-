"""Import an AI-generated layered character package into a Rig2D character."""
import argparse
import json
from pathlib import Path

from rig2d.character_import import import_character_package


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("package", help="directory containing character_manifest.json and PNG files")
    parser.add_argument("output", help="destination character.json")
    parser.add_argument("--step", type=int, default=6, help="mesh grid spacing in pixels")
    parser.add_argument("--landmarks", help="optional JSON file containing joint coordinates")
    args = parser.parse_args()
    landmarks = None
    if args.landmarks:
        landmarks = json.loads(Path(args.landmarks).read_text(encoding="utf-8"))
    result = import_character_package(args.package, args.output, args.step, landmarks)
    print(f"Rig2D character created: {result}")


if __name__ == "__main__":
    main()
