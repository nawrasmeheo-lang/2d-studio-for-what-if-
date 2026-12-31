# AI-first character generation

The studio creates original characters from a user brief. It does not depend on
a prebuilt character catalogue.

## First-stage workflow

1. Capture the character identity: description, style, costume, palette, and
   distinctive features.
2. Build a provider-neutral generation request with an identity lock.
3. Ask the image provider for a model sheet, expression sheet, four reference
   views, and separate transparent RGBA body-part layers.
4. Validate the returned file manifest before handing assets to the existing
   rig loader.

## Current implementation

- `rig2d.character_generation.CharacterBrief` stores the creative brief.
- `build_generation_request` creates the structured provider request.
- `write_generation_request` writes `generation_request.json` and
  `generation_prompt.txt` for an image provider adapter.
- `validate_generation_manifest` checks required view/layer entries and
  rejects unsafe relative paths.

This stage prepares and validates generation work; it does not yet call an
image-generation API. A flattened image is retained as a visual reference,
not treated as a rig-ready character. Rigging quality depends on actual
separate layers, joint overlap, and consistent registration across the canvas.
