# AI character package import and automatic rigging

## Import contract

Place `character_manifest.json` in the generated package directory. It must
contain `schema_version: 1`, a `character_id`, an `identity_lock`, and a
`files` object. File keys include `view:front`, `view:three_quarter`,
`view:side`, `view:back`, and `layer:<part-name>` for each of the 14
required body layers. Every layer must be a separate transparent PNG on the
same registered canvas.

Optional `landmarks` are pixel coordinates for hip_center, neck, head_center,
shoulders, elbows, wrists, hips, knees, and ankles. When absent, the importer
uses a proportion-based humanoid template. AI-provided or reviewed landmarks
are preferred for non-standard body proportions.

## Import

```python
from rig2d.character_import import import_character_package

import_character_package(
    "generated/nour",
    "characters/nour/character.json",
    step=6,
)
```

The importer creates a 15-bone hierarchy compatible with the existing
`MotionController` bone names, binds each layer to its pivot bone, checks
canvas registration and alpha coverage, and writes the existing version-1
character format. Load it with `rig2d.character.load_character`.

The proportion template is an initial rig, not guaranteed anatomy detection.
For production-quality movement, use accurate joint landmarks and verify
joint overlap/occlusion. A single flattened image cannot supply hidden limb
pixels or reliable multi-view geometry.
