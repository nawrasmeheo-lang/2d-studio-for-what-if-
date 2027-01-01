# What If Studio 2D

Python-first 2D animation and scene production toolkit. No game engine is required. The desktop editor is an evolving prototype; reusable animation, rigging and rendering systems live in `rig2d/`.

## Run the desktop editor

Python 3.10+:
```bash
python -m pip install -r requirements.txt
python main.py
```

See [Desktop Studio Workspace](docs/STUDIO_WORKSPACE.md) for scene management, project safety and keyboard shortcuts.

The desktop AI panel supports selecting OpenAI or Gemini for:
- Story-to-scene planning with validated character actions and facial-expression cues.
- Original concept/background image generation (PNG).
- Narration and dialogue speech generation (MP3 with OpenAI; WAV with Gemini).

## Scene editor controls

The desktop workspace includes a scene-props library with sofa, chair, table, bed, lamp, plant, tree, door and window objects. Props can be selected on the stage or from the object list, dragged, duplicated, deleted, resized, rotated and reordered. You can import PNG/JPG/WebP images as scene objects or use one as a scene background. Background color, furniture, text labels, rectangles, ellipses and imported image references are stored per scene in the `.whatif` project. On save, imported images and the loaded rigged character (including its `textures/` directory) are copied into a sibling `<project>_assets` folder and the project stores relative paths; move that assets folder with the `.whatif` file when transferring a project.

## Configure API keys

Set `OPENAI_API_KEY` and/or `GEMINI_API_KEY` (Google's `GOOGLE_API_KEY` is also accepted). Optional model and voice settings are listed in `.env.example`. Keys are read from environment variables and must never be committed. Select the provider in the desktop AI panel or pass `--ai-provider openai|gemini` to the story CLI.

## Story-only planning (first production stage)

The first planning stage accepts **only story text**. It does not ask for an
environment manifest, character JSON, image assets, or a character roster.
It creates a validated `what-if-story-plan` JSON file containing scene beats,
locations, mood, character roster, per-character actions and expressions,
dialogue timing, estimated runtime, and a visual prompt for each shot.

Run it with the existing offline director:
```bash
python -m rig2d.story_plan story.txt --output output/story-plan.json
```

Or use the configured AI provider:
```bash
python -m rig2d.story_plan story.txt --ai-provider gemini --output output/story-plan.json
```

A matching existing plan is reused on restart. The checkpoint records the
story fingerprint and planning settings; changing the story or settings causes
a fresh plan. This stage deliberately stops before rendering: character and
environment asset generation and the bridge from this plan to final MP4 are
subsequent production stages.

## Story production

```bash
python plan_story.py story.txt --environment assets/forest/environment.json --character hero/character.json --ai-provider openai
python produce_story.py story.txt --environment assets/forest/environment.json --character hero/character.json --ai-provider gemini --output output/episode.mp4
```

Install FFmpeg for MP4 assembly. The AI story director creates shot manifests; the renderer then uses the selected environment and character assets. AI planning does not itself create missing environment manifests or rigged character packages.

## Automatic character and environment generation (second production stage)

After saving a story plan, run the combined character/world stage:

```bash
python generate_character_world.py output/story-plan.json output/world --provider openai
```

The desktop AI panel has the matching **AI: Generate characters + environments**
action. It reads the saved story plan, asks the selected text model to design
one consistent brief for each named character, generates four reference views
and fourteen separate transparent body-part PNGs per character, validates and
imports each package into the existing 15-bone Rig2D format, and creates a
locked character roster. It also generates one no-character background and
environment manifest for each location in the plan.

The operation resumes from valid PNG files and cached character briefs after
interruption. OpenAI image generation is asked for transparent PNG layers via
its transparent-background option. Gemini is asked for transparent output in
the prompt; if the provider returns an opaque layer, the stage stops on that
file rather than silently importing a rectangular character. Image models may
still misalign parts or landmarks, so inspect the generated rig and its quality
report before using it in a final film. The four views are reference images;
they are not used as animation layers.

This stage creates asset packages, but it does not yet guarantee a production
quality character identity across separately generated body-part images, nor
does it automatically compose all generated environment manifests into the
final episode export. The generated roster and environment paths are saved in
`world_manifest.json` for the next integration stage.

## Automatic directing and advanced 2D motion (third production stage)

After character/world generation, run the new world-package bridge:

```bash
python -m rig2d.world_director output/world/world_manifest.json
```

Or use **AI: Direct + animate from world package** in the desktop AI panel.
The bridge reads the saved story plan, generated environments, and locked
character roster; it writes portable scene manifests beside the world package
and keeps character identity fingerprints in each scene. The resulting scenes
can be rendered individually with `produce_scene.py`.

The timed lip-sync layer in `rig2d.lip_sync` blends overlapping viseme cues with smooth coarticulation and returns to a neutral mouth shape during silence. It includes AI/E/O/U, FV, MBP, L, WQ and TH shape families, optional jaw/roundness channels, intensity control and strict cue validation. Supply time-aligned `VisemeCue(start, end, label)` values from the speech alignment stage, then apply `lip_sync_pose(pose, time, cues)` after body and expression sampling. This layer consumes alignment; it does not pretend that grapheme labels are phoneme-level forced alignment.

The facial acting module adds deterministic expression, gaze and blink layers. It supports neutral, happy, sad, angry, surprised, fear, disgust, talk and smirk presets, with intensity blending, clamped eye targets, scheduled smooth blinks and subtle idle mouth motion. Facial channels are optional (`left_eye`, `right_eye`, `left_brow`, `right_brow`, `mouth`, `jaw`), so existing 15-bone characters remain compatible; add those bones to a rig to use the layer. Apply it after body-pose sampling with `rig2d.facial_pose(pose, time, expression=..., gaze=..., blink_times=...)`.

The procedural controller now supports idle, walk, run, jump, attack, hurt,
fall, get-up, dodge, block, sit, talk, point, celebrate, cry, sneak, land,
wave, and look-around events. It uses the existing 15-bone rig, timed event
weights, smooth action envelopes, foot-contact handling, and secondary spring
motion. Story-directed actor start positions are preserved as explicit world
coordinates instead of being snapped to the nearest environment anchor. Camera
keyframes pan from the opening group position toward its planned end position,
while applying shot-type and mood-based zoom. The renderer consumes these
positions directly when laying out each character.

This stage creates scene manifests; it does not by itself render a final
feature-length MP4. Review the generated character layers and motion in actual
renders before production use. Procedural action silhouettes are a first
pass, not hand-authored animation or guaranteed physically correct movement.

### Rig2D reference contract for AI character creation

The character generator now embeds a fixed structural reference contract in
every character request and generated body-part prompt. It defines the exact
15-bone hierarchy, the 14 PNG layer names, each layer's `bind_bone`, the
anatomical start/end landmark pair, left/right convention, shared canvas,
transparent-layer requirements, and overlap rules.

In the desktop AI panel, use **AI: Export Rig2D character reference** to save
`rig_reference_prompt.txt` and `rig_schema.json`. The automatic character
generation action uses the same contract internally, so the exported files
are a readable copy of the exact rig vocabulary supplied to the generator.
This is a structural prompt/schema reference, not a guarantee that an image
model will infer pixel-perfect joint coordinates; generated layers and pivots
still need validation and visual calibration.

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

The full suite and a representative rendered scene must pass visual inspection before calling the application production-ready. Dialogue synthesis, approximate per-character viseme playback, procedural music and timed action effects are now wired into the story export path; acoustic phoneme alignment and visual mouth calibration still need production QA. Automatic EXE packaging remains paused.


## Offline animation and local bone controls

The desktop editor's rigging and animation tools run locally and do not call an AI provider. Use **Load layered character (.json)** in the Local Bone Rig panel to load a character produced by `import_character.py`; the viewport renders its separate textured layers and exposes its full hierarchical bone list. Adjust a bone's X/Y offset and rotation, add keyframes, scrub/interpolate the character pose, and save/open `.whatif` projects. Character JSON, textures and actor keyframes are packaged with the project. The built-in six-part mannequin remains available when no layered character is loaded. Install Python dependencies before going offline. AI story planning, image generation and speech generation still require internet access and valid provider credentials. The layered-character viewport integration is the first delivery in the final four-batch completion plan; full visual QA and export validation remain outstanding.


## Long-form episode production

The desktop export panel defaults to a **30-minute target runtime**. The planner allocates that runtime evenly across its generated shots while preserving the timing ratios of motion, facial-expression events, and camera keyframes. To avoid silently stretching a short outline into very long static shots, each planned shot is limited to 12 seconds; a 30-minute export therefore needs at least 150 meaningful story beats. Add more detailed story beats or use a shorter target if the planner reports that the outline is too short.

CLI example:
```bash
python produce_story.py story.txt --environment assets/environment.json --character characters/hero/character.json --target-duration-minutes 30 --ai-provider openai --output output/episode.mp4
```


### AI storyboard expansion for a 30-minute film

When a target runtime is selected, the long-form director calculates the minimum number of distinct story shots (one shot per maximum 12 seconds) and asks the selected AI provider to create them in batches of at most 20. Each batch receives continuity notes from the preceding batch. The planner validates the exact shot count, permitted locations/actions/expressions, normalized character positions, and speech timing before scene manifests are written. A 30-minute target therefore requests at least 150 individually planned beats rather than stretching a handful of scenes. The current storyboard actor schema is still single-hero; multi-character dialogue blocking is a remaining production feature.


### Multi-character film scenes

The AI storyboard director can now place 1–8 named characters in a single shot. Each character has an independent action, facial expression, normalized screen position, and timed speech-level events. Scene manifests include a separate character asset, motion track, and face track for each actor. In the desktop AI export panel, select a character roster JSON file mapping the names used by the story director to asset paths relative to the selected environment folder. Example:

```json
{
  "Ari": "characters/ari/character.json",
  "Mira": "characters/mira/character.json",
  "Dragon": "characters/dragon/character.json"
}
```

Keep the default Character asset field set to a valid hero asset for compatibility with the current exporter. Every additional AI-generated character name must have a matching entry in the roster. Dialogue text and timing are preserved per character in each scene manifest, alongside speech-activity timing. Per-character voice casting and dialogue synthesis are integrated into the story exporter; see the dialogue audio section below.


### Locked character identity (visual + voice)

For recurring characters, keep one imported character package and reuse it in every scene. The story adapter fingerprints every file beside the character JSON (including textures); a locked roster entry rejects package changes instead of silently allowing a redesigned face, outfit, or proportions. Create the initial lock with:

```python
from pathlib import Path
from rig2d.character_identity import create_identity_lock
import json

root = Path("assets")
lock = create_identity_lock(
    "Ari", "characters/ari/character.json", root,
    provider="openai", voice_id="alloy",
)
Path("ari.identity.json").write_text(json.dumps(lock, indent=2), encoding="utf-8")
```

Use the resulting entry as the roster value (repeat for every character):

```json
{
  "Ari": {
    "asset": "characters/ari/character.json",
    "visual_fingerprint": "SHA256_FROM_THE_LOCK_CREATION_STEP",
    "voice": {
      "provider": "openai",
      "voice_id": "alloy",
      "stability": 0.8,
      "similarity": 0.9
    }
  }
}
```

The same locked visual fingerprint and voice casting are embedded in every generated scene manifest. If the character files change, planning stops until the owner deliberately creates a new lock. Legacy roster entries containing only an asset path remain supported but do not detect later visual changes. Voice profiles currently pin the intended provider and voice ID as production metadata; automatic per-character TTS generation, audio mixing, and lip-sync are not yet wired into the final MP4 exporter. A fixed voice ID helps consistency but cannot guarantee identical delivery across every generated line.


## Multilingual character dialogue and lip cues

The long-form exporter reads each actor's timed dialogue lines and its locked
`character_identities[character].voice` profile, synthesizes one audio clip per
line, normalizes clips to PCM WAV, and mixes them at their shot-relative start
times into the final MP4. OpenAI and Gemini TTS are both supported. Set a
character's `voice.provider` to `openai` or `gemini` and `voice.voice_id`
to the provider's voice name. Optional `language` and `style` fields are
preserved in the identity profile. In `--tts-provider both` mode, each
character's locked provider wins; otherwise `AI_TTS_PROVIDER`, then
`AI_PROVIDER`, then OpenAI is used.

Example voice profile:

```json
{
  "asset": "characters/ari/character.json",
  "voice": {
    "provider": "openai",
    "voice_id": "alloy",
    "language": "Arabic",
    "style": "natural cinematic"
  }
}
```

The exporter also analyzes each generated WAV's amplitude envelope and adds
`talking` face events to that actor's timeline. For the mouth to visibly change,
the character package should include the optional `mouth_talking` face layer;
without it, the character keeps its base mouth artwork. This is audio-activity
lip cueing, not phoneme/viseme-level lip synchronization, so exact syllable
shapes and consonant closures are not yet modeled. The OpenAI TTS adapter uses
delivery instructions; Gemini currently uses its selected prebuilt voice without
the same per-line style-instruction control.

CLI:

```bash
python produce_story.py story.txt --environment assets/environment.json \
  --character characters/hero/character.json --characters roster.json \
  --ai-provider openai --tts-provider both --target-duration-minutes 30
```

TTS requires the relevant provider key in the process environment and FFmpeg
on PATH. Generated line WAV/MP3 intermediates are stored in the episode's
`<output-stem>.dialogue/` folder; do not commit generated audio or API keys.

## Pro Render native vector preview

The optional Pro Render addon includes a Rust extension that creates a Direct3D 11 device and a Direct2D device context on the same DXGI device. On Windows it can render rectangles, ellipses and lines to RGBA frames; Pillow remains the automatic CPU fallback. Direct3D 12 is not required. Build and API details are in [the Pro Render guide](addons/pro-render/README.md). In this first preview, the native primitive API is available separately; the existing scene-session and MP4 export path remains Python-based.


### Importing a visual character rig sheet

Use **AI: Import character rig sheet image** in the desktop AI panel and choose a
PNG, JPEG or WEBP sheet. A vision model extracts the main character's appearance,
costume, palette and distinctive traits. The existing character pipeline then
rebuilds the design as separate transparent body-part images, a native Rig2D
skeleton, identity data and a character JSON asset. The original sheet and its
analysis are retained in the package. This is a reconstruction workflow, not
automatic pixel-perfect slicing of the flattened reference sheet; joint pivots
use the rig proportion template until calibrated and reviewed.

 
Animation now supports per-event fade-in/fade-out envelopes and optional
per-actor secondary chains (hair, cloth and accessories) through scene
manifests. These chains require matching bones in the imported character rig.
See `docs/unified_scene_production.md` for the manifest contract.


## Dialogue audio and cinematic mix

- Dialogue synthesis uses each character's locked TTS provider and voice profile. The generated WAV duration is measured before timing is written back to the scene manifest.
- Dialogue, expression cues and viseme cue timestamps share the absolute scene timeline, including the shot offset.
- MP4 export accepts timed sound effects as `(path, start_seconds)` or `(path, start_seconds, volume)` entries.
- Optional looping music has a configurable gain and is automatically ducked under dialogue using FFmpeg sidechain compression.
- This mixer combines dialogue, effects and music into the existing MP4 export path; sound-effect source assets must currently be supplied as audio files.
- The text-to-viseme aligner currently estimates mouth-shape timing from text and measured speech duration. Full 43-shape visual phoneme deformation still requires runtime renderer integration and visual validation.


## Automatic dialogue, lip sync, music and sound effects

The story exporter now keeps dialogue audio on the episode-wide timeline while
keeping facial and viseme cues local to each individual shot. During playback,
the character renderer samples the active cue and draws a procedural mouth pose
attached to the head bone. The current Arabic/English grapheme-to-viseme
alignment is an approximation based on the generated WAV duration; it is not
forced-aligned acoustic phoneme recognition, and mouth landmarks should be
checked for each generated character.

The episode exporter also creates a continuous offline music bed based on the
first scene's mood and synthesizes timed footsteps, jumps, landings, impacts,
and whooshes from actor motion events. Dialogue, effects and music are mixed
into the final MP4; music is automatically ducked under dialogue. These are
procedural first-pass sounds, not AI-composed music or recorded Foley. Replace
the generated WAV files with licensed or authored assets when higher fidelity
is needed.

New module tests cover audio file generation, event timing and rendered mouth
pose changes. A full live TTS run still requires configured provider credentials.


### Automatic episode subtitles (fourth production stage)

The long-form story exporter now writes an SRT subtitle file beside the MP4. It combines dialogue from each shot on the full episode timeline, preserves speaker labels, sorts cues by start time, and validates that every cue stays within its source shot. The SRT is retained as a sidecar file and is also muxed into the MP4 as a selectable `mov_text` subtitle track; it is not burned into the picture.


### Long-form render resume

Episode production now resumes at shot boundaries. Each completed shot is rendered to a temporary file, atomically promoted, and accompanied by a signature of its scene manifest and render settings. On the next run, a cached shot is reused only when the signature matches and FFprobe confirms a readable duration close to the manifest duration. If FFprobe is unavailable, the shot is safely rendered again. Use `--no-resume` to force a clean render. Episode assembly and audio muxing are still rerun so the final MP4 is rebuilt from the verified shot set.


When a shot is stretched to fit a long-form target runtime, dialogue cue start/end times are scaled alongside motion, face, viseme and camera events. This keeps synthesized speech placement and SRT subtitle timing aligned with the retimed picture.


Dialogue audio resume: each synthesized line is cached with a SHA-256 signature over its text, provider, voice and delivery instructions. On restart, a valid normalized WAV is reused only when the signature matches and the WAV can be read; otherwise that line is regenerated. This avoids repeating paid TTS requests for unchanged dialogue while allowing changed text or voice settings to invalidate the cache.



### AI asset quality, retries and resumable cache

Character views, rig layers and environment backgrounds now use the shared
`rig2d.asset_pipeline` validator. A generated PNG is staged and decoded
before it replaces the destination; failed or malformed provider output is
retried up to three times. Transparent character layers must contain visible
pixels and a real transparent background. Resume only reuses an asset when its
prompt fingerprint, provider, configured image model, requested size and
transparency contract match. Each successful asset gets a local
`.asset.json` sidecar with its SHA-256 and technical checks.

The world generator writes `asset_quality_report.json` with dimensions,
byte sizes, fingerprints and validation results for generated PNGs. This is
technical QA only: it cannot prove that an image depicts the requested object,
that a character remains visually identical across views, or that joint pivots
are anatomically correct. Review the generated character sheets and scene
composites before release. Provider keys remain in environment variables and
are never copied into asset metadata.

## Extending the Studio with addons

What If Studio supports trusted local Python addons that can contribute editor panels, commands, tools, and selectable render engines. See [Addon Development](docs/ADDON_DEVELOPMENT.md) for the manifest, API contract, lifecycle, and sample addons. Addons are in-process trusted code, not sandboxed; install only code you trust.


## Environment Props addon

The `addons/environment-props` extension can populate an existing `environment.json` with story-relevant swords, tools, furniture, kitchenware, building details, decoration and plants. It generates each prop as an independent transparent PNG layer with normalized placement and depth, and caches successful outputs for resumable reruns. See [Environment Props addon documentation](docs/ENVIRONMENT_PROPS_ADDON.md).


## Environment Props Pro

The Environment Props Pro addon creates standalone, story-aware objects and modular building kits. Props are first-class environment data with world position, size, depth, interaction metadata, optional visual states and attachment points. Timed prop events render through the existing camera pipeline. The new construction module provides inventory, atomic recipes, grid-snapped blueprints and dependency-aware staged placement. See [Environment Props Pro](docs/ENVIRONMENT_PROPS_PRO.md).

The story-to-world workflow automatically generates these props for each environment by default, and the AI storyboard can author timed prop actions that are resolved into scene manifests. Use `generate_character_world.py --no-props` to opt out, `--max-props-per-environment` to tune the object budget, or `--prop-mode building` for a required modular building blueprint.


## Cinematic story production upgrade

The two-batch cinematic upgrade adds deterministic actor IK, hand/socket attachments that carry held props through the unified scene compositor, reusable secondary-motion profiles, story-aware camera blocking, cross-shot identity continuity reports, and an episode preflight/edit plan. The story adapter now emits three-key camera tracks and automatically creates hand-reach IK tracks for pickup/attach actions that name a character hand.

See [Cinematic 2D Production Upgrade](docs/CINEMATIC_PRODUCTION.md) for APIs, generated reports, compatibility notes, and current verification boundaries.

## One-command automatic film production (production orchestrator)

The complete pipeline can now be launched from one story file. This command
connects the existing planning, character/world generation, world directing,
scene rendering, dialogue/audio, edit assembly and subtitle stages:

```bash
python run_story_studio.py story.txt --provider gemini --output output/episode.mp4
```

Use `--provider openai` to select OpenAI instead. The orchestrator:
1. Creates or reuses a validated story-plan checkpoint.
2. Generates the named character packages, locked roster, environments and
   environment props using the selected provider.
3. Converts the generated world package into portable, identity-locked scene
   manifests.
4. Passes those exact manifests and generated assets to the existing episode
   exporter, which renders shots, assembles the MP4, mixes audio and writes
   subtitles.

The production checkpoint is saved beside the output under
`<output-name>.production/production_checkpoint.json`. Completed stages are
reused when their artifacts still exist; failed stages record their error and
can be retried without discarding earlier completed work. Character/image
generation also keeps its own resumable asset cache. Use `--no-resume` to
start a fresh orchestration checkpoint. The exporter still validates individual
shot cache signatures before reusing rendered shots.

Optional controls include `--target-duration-minutes`, `--fps`, `--width`,
`--height`, `--quality`, `--seconds-per-scene`, `--no-props` and
`--prop-mode scene|building|complete`. Long-form output requires enough AI
story beats and valid provider credentials.

This is an end-to-end software pipeline, not a claim that every generated
character layer or motion is visually production-perfect. Image-model output,
character identity, scene composition, motion and final audio/video still need
visual and listening QA. Provider credentials must be configured locally as
described above; no API keys are stored in the repository. Hydrogen API is not
assumed or claimed as integrated by this orchestrator.
