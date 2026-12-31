# What If Studio 2D

Lightweight, Python-first automatic 2D animation and scene production toolkit. No game engine is required. The desktop editor remains a prototype; the reusable animation and rendering systems live in `rig2d/`.

## Core systems

- Hierarchical 2D character rigs, mesh skinning, automatic mesh generation and inverse kinematics.
- Procedural locomotion, foot contact, secondary motion and pose playback.
- Data-driven environment manifests, parallax layers and camera keyframes.
- Depth-sorted scene composition, ambient and point lighting, color grading, hard/soft shadows.
- Deterministic fog and weather particles.
- Addon registry, lifecycle and capability services.
- Streaming MP4 export through FFmpeg with optional dialogue/music mixing.

## Run the desktop prototype

Python 3.10+:
```bash
python -m pip install -r requirements.txt
python main.py
```

## Generate and rig original AI characters

Create a brief JSON and run `python make_character_request.py brief.json hero generated/hero`
to produce a provider-neutral prompt and output manifest. After your image
provider exports the requested separate transparent layers and
`character_manifest.json`, run
`python import_character.py generated/hero characters/hero/character.json`.
The importer builds a 15-bone rig, binds the body and face layers, checks
joint coverage and layer depth, and writes a loadable Rig2D character.
Expression-specific eye/brow/mouth layers can be selected with
`character.render(..., expression="happy")` or timed with
`ExpressionEvent` cues. See [AI character rigging](docs/ai_character_rigging.md).

The generation request is provider-neutral: the image-provider adapter that
actually submits prompts and retrieves layer files is a separate integration.

## Turn a story into scene manifests

The offline story director splits Arabic/English text into sentence-sized shots, maps walk/run/jump cues into procedural motion, and turns detected emotions into timed facial-expression tracks:

```bash
python plan_story.py story.txt --environment assets/forest/environment.json --character hero/character.json
```

This writes one version-1 scene manifest per sentence beside the selected environment manifest. To render the shots and assemble one MP4 episode automatically, use `produce_story.py` with the same arguments and `--output output/episode.mp4`. See [story-to-scene adapter](docs/story_to_scene.md) for limitations and details.


## Configure AI providers (OpenAI + Gemini)

The optional text provider client supports both OpenAI and Google Gemini. Set `OPENAI_API_KEY` and/or `GEMINI_API_KEY` in your local environment, then call `rig2d.ai_text.generate_text(..., provider="openai")` or `provider="gemini"`. See [provider setup](docs/ai_providers.md) and `.env.example`. Never commit real API keys. The current story pipeline still uses its offline director until this client is explicitly wired into the planning command.

## Produce a scene manifest

Install FFmpeg and provide a version-1 scene JSON, environment manifest/assets and character manifests:
```bash
python produce_scene.py path/to/scene.json --output output/episode.mp4 --fps 24 --width 640 --height 360
```

The scene manifest references an environment JSON. The environment JSON references background image layers. Each scene actor references a Rig2D character manifest and an environment anchor. See [unified scene production](docs/unified_scene_production.md) for the API and current constraints.

## Tests

```bash
python -m pip install -r requirements.txt pytest
python -m pytest -q
```

GitHub Actions runs tests only. Automatic EXE packaging is intentionally paused; no executable build is part of the current workflow.

## Current status

The renderer and production adapter are under active integration. The full suite must pass and a representative scene must be rendered and visually inspected before this project can be called production-ready. Lighting and shadowing are currently 2D approximations, not physically accurate global illumination.
