# What If Studio 2D

Python-first 2D animation and scene production toolkit. No game engine is required. The desktop editor is an evolving prototype; reusable animation, rigging and rendering systems live in `rig2d/`.

## Run the desktop editor

Python 3.10+:
```bash
python -m pip install -r requirements.txt
python main.py
```

The desktop AI panel supports selecting OpenAI or Gemini for:
- Story-to-scene planning with validated character actions and facial-expression cues.
- Original concept/background image generation (PNG).
- Narration and dialogue speech generation (MP3 with OpenAI; WAV with Gemini).

## Scene editor controls

The desktop workspace includes a scene-props library with sofa, chair, table, bed, lamp, plant, tree, door and window objects. Props can be selected on the stage or from the object list, dragged, duplicated, deleted, resized, rotated and reordered. You can import PNG/JPG/WebP images as scene objects or use one as a scene background. Background color, furniture, text labels, rectangles, ellipses and imported image references are stored per scene in the `.whatif` project. On save, imported images are copied into a sibling `<project>_assets` folder and the project stores relative paths; move that assets folder with the `.whatif` file when transferring a project.

## Configure API keys

Set `OPENAI_API_KEY` and/or `GEMINI_API_KEY` (Google's `GOOGLE_API_KEY` is also accepted). Optional model and voice settings are listed in `.env.example`. Keys are read from environment variables and must never be committed. Select the provider in the desktop AI panel or pass `--ai-provider openai|gemini` to the story CLI.

## Story production

```bash
python plan_story.py story.txt --environment assets/forest/environment.json --character hero/character.json --ai-provider openai
python produce_story.py story.txt --environment assets/forest/environment.json --character hero/character.json --ai-provider gemini --output output/episode.mp4
```

Install FFmpeg for MP4 assembly. The AI story director creates shot manifests; the renderer then uses the selected environment and character assets. AI planning does not itself create missing environment manifests or rigged character packages.

## AI character creation and rigging

Create a character brief and run:
```bash
python make_character_request.py brief.json hero generated/hero
python make_character_request.py brief.json hero generated/hero --generate-concept --provider openai
python import_character.py generated/hero characters/hero/character.json
```

The concept image is reference material only. A rig-ready character still requires separate transparent body-part PNGs, aligned reference views, and valid joint landmarks in the character package manifest. The importer validates and builds the 15-bone rig. Neither image provider is guaranteed to return a complete multi-file rig package from a single image-generation request.

## Direct asset commands

```bash
python generate_ai_image.py "Original 2D animation forest background, no characters" --provider gemini --output assets/forest.png
```

See [AI provider integration](docs/ai_providers.md), [AI character rigging](docs/ai_character_rigging.md), and [story-to-scene adapter](docs/story_to_scene.md).

## Tests and current limitations

```bash
python -m pip install -r requirements.txt pytest
python -m pytest -q
```

The full suite and a representative rendered scene must pass visual inspection before calling the application production-ready. Audio generation creates narration files but does not yet automatically align them to dialogue events or mix them into the final episode. Automatic EXE packaging remains paused.


## Offline animation and local bone controls

The desktop editor's basic rigging and animation tools run locally and do not call an AI provider: select **Rig** and drag a joint, or use the **LOCAL BONE RIG** controls to choose a joint and edit its X/Y position and rotation. Add keyframes on the timeline, scrub/interpolate the pose, play the scene, and save/open `.whatif` projects while offline. Install the Python dependencies before going offline. AI story planning, image generation, and speech generation still require internet access and valid provider credentials. The current built-in viewport rig is a simple six-part mannequin; textured character assets use the separate `rig2d` character pipeline and are not yet fully editable as layered artwork inside this viewport.
