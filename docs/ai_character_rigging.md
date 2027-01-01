# AI character generation and automatic rigging

## 1. Create a generation request

Create a brief JSON file (the name and description are required):

```json
{
  "name": "Nour",
  "description": "A young desert cartographer with a crescent birthmark below the left eye.",
  "visual_style": "cinematic hand-painted 2D animation",
  "age_range": "young adult",
  "body_type": "slim, athletic",
  "costume": "indigo travel coat, sand scarf, copper compass",
  "palette": ["indigo", "sand", "copper"],
  "distinguishing_features": ["crescent birthmark below left eye", "short curly hair"],
  "avoid": ["photorealism", "extra fingers", "text or watermark"],
  "canvas": [2048, 2048]
}
```

Generate the provider-neutral prompt and machine-readable request:

```bash
python make_character_request.py nour_brief.json nour_main generated/nour
```

The request keeps a stable character ID and asks the image provider for a
consistent four-view model sheet, expression sheet, separate transparent body
layers, facial overlays, and joint landmark coordinates. The prompt explicitly
states that a flattened sheet is not a rig-ready asset.

**Automated provider path:** after saving a story plan, the combined
character/world workflow can create character briefs and submit the view and
transparent-layer prompts to the selected OpenAI or Gemini image provider:

```bash
python generate_character_world.py output/story-plan.json output/world --provider openai
```

The workflow writes `character_manifest.json`, imports each completed package
through the same importer documented below, and saves a locked character
roster. It also creates a background image and environment manifest per story
location. The workflow resumes from valid generated PNGs after interruption.
The image provider may still fail to produce true transparency or anatomically
aligned layers; failed transparent-layer validation stops that character
instead of silently accepting a flattened image. Inspect the resulting
`quality_report` and rendered poses before production.

## 2. Package manifest

Place `character_manifest.json` in the generated package directory. It must
contain `schema_version: 1`, a `character_id`, an `identity_lock`, and a
`files` object. File keys include `view:front`, `view:three_quarter`,
`view:side`, `view:back`, and `layer:<part-name>` for each of the 14
required body layers. Every layer must be a separate transparent PNG on the
same registered canvas. The four reference-view files must also exist.

Optional `layer:eyes`, `layer:eyebrows`, `layer:mouth`, and
`layer:hair_front` files are imported as head-bound overlays. For automatic
facial expression switching, provide expression-specific transparent layers:
`eyes_neutral`, `eyebrows_neutral`, `mouth_neutral`, and the equivalent
three layers for happy, sad, angry, surprised and scared. Each must be
registered to the same canvas. The importer tags these layers with their
expression and facial feature, and the renderer selects the correct overlay.

## 3. Skeleton, depth and quality report

The importer creates a 15-bone hierarchy using the 14 supplied anatomical
landmarks plus a root. Each PNG layer is bound to the corresponding anatomical
bone pivot. Default depth ordering places legs and the far-side arm behind the
torso, then the head, near-side arm and facial overlays. If the generated
character uses a different overlap arrangement, add a `z_order` object to
the manifest mapping layer names to integer depths.

Every imported character JSON includes `quality_report`:
- segment lengths identify collapsed or implausibly short limbs;
- joint checks sample alpha coverage around both layers meeting at each
  shoulder, elbow, wrist, hip, knee and ankle;
- warnings flag likely visible seams when one of the connected layers has no
  pixels near the pivot.

These checks are advisory for stylised anatomy. They cannot guarantee that
the hidden overlap is anatomically correct; inspect an actual rendered motion
preview before production. If a character is non-human, edit the landmarks or
use custom depth ordering rather than forcing a standard humanoid template.

## 4. Import and animate

```bash
python import_character.py generated/nour characters/nour/character.json --step 6
```

To supply reviewed joint positions, pass a JSON file mapping every landmark
name to `[x, y]` pixel coordinates:

```bash
python import_character.py generated/nour characters/nour/character.json --landmarks nour_joints.json
```

The importer verifies safe relative paths, matching layer dimensions, image
integrity, non-empty alpha, bone names and pivots, copies textures beside the
rig file, and writes the existing version-1 character format. Load it with
`rig2d.character.load_character`.

Expression layers can be rendered directly with
`character.render(pose, size, expression="happy")`. For a timed sequence,
pass `ExpressionEvent(start, end, expression)` items to
`character.render_motion(..., face_events=events)`. The same events can be
placed in an actor's scene-manifest `face_events` array; the scene loader,
`PerformancePlayer`, and MP4 production pipeline pass them through to the
renderer. Overlapping cues resolve deterministically by priority, then latest
start time.

The proportion template is only a fallback. Production-quality movement
depends on correctly generated separate layers, hidden joint overlap, accurate
landmarks and visual review. A flattened image cannot provide these by itself.


## Rig2D AI reference contract

The generation prompt includes the canonical bone hierarchy and the exact
layer-to-bone bindings used by `character_import.py`. The machine-readable
schema is available through `rig_reference_schema()`, and the reusable prompt
through `build_rig_reference_prompt()`.

The desktop AI panel's **AI: Export Rig2D character reference** action writes
both `rig_reference_prompt.txt` and `rig_schema.json`. The automatic world
generator also writes those files inside each character package and appends
the same structural contract to its model-view and per-part generation
prompts. Each generated layer prompt names its required bone and anatomical
landmark endpoints explicitly.

This gives the image model a consistent naming and attachment contract, but
does not make the image model a deterministic rig editor. Pixel landmark
coordinates, overlap quality, and silhouette alignment must still be checked
by the importer quality report and rendered pose review.


## Canonical visual appearance

The same reference also includes a canonical visual art-direction guide based on the supplied stickman hero: matte-black round head, expressive white eyes, white/light-grey hoodie, loose black cargo trousers, chunky white sneakers, clean premium 2D action-animation outlines and restrained cool-blue shading. Character-specific briefs may override outfit and palette while keeping the shared stickman visual language. The AI panel exports this as `visual_style_reference.txt`, and each generated character package receives the same file.


## Import a flattened visual rig sheet

The desktop AI panel provides **AI: Import character rig sheet image**. It accepts
PNG, JPEG and WEBP references. The vision adapter extracts character-specific
visual traits without imposing the default stickman art style. The existing
layer generator then rebuilds separated RGBA parts and the native Rig2D character
asset. The source sheet and analysis JSON are retained. A flattened composite
sheet cannot reliably yield exact independent layer pixels or joint coordinates,
so the importer regenerates parts and uses template pivots pending calibration.
