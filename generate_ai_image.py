"""Generate one original concept/background image with OpenAI or Gemini."""
import argparse
from rig2d.ai_images import generate_image


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("prompt", help="Detailed image prompt")
    parser.add_argument("--provider", choices=("openai", "gemini"), default=None)
    parser.add_argument("--output", default="output/ai_asset.png")
    parser.add_argument("--size", default="1024x1024")
    args = parser.parse_args()
    print(generate_image(args.prompt, args.output, provider=args.provider, size=args.size))


if __name__ == "__main__":
    main()
