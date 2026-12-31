# AI character package import and automatic rigging

## Import contract

Place `character_manifest.json` in the generated package directory. It must
contain `schema_version: 1`, a `character_id`, an `identity_lock`, and a
`files` object. File keys include `view:front`, `view:three_quarter`,
`view:side`, `view:back`, and `layer:<part-name>` for each of the 14
required body layers. Every layer must be a separate transparent PNG on the
same registered canvas. The four reference-view files must also exist.

Optional `layer:eyes`, `layer:eyebrows`, `layer:mouth`, and
`layer:hair_front` files are imported as overlays attached to the head bone.
They are prepared as separate parts so a later facial-animation pass can
switch expressions without redrawing the whole head.

The `landmarks` object contains pixel coordinates for hip_center, neck,
head_center, shoulders, elbows, wrists, hips, knees, and ankles. The
generation request asks the image model to return all 14 points on the
shared front-view canvas. When landmarks are absent, the importer uses a
proportion-based humanoid template. AI-provided or reviewed landmarks are
preferred for non-standard body proportions.

## Import

```bash
python import_character.py generated/nour characters/nour/character.json --step 6
```

To supply refined joint positions, pass a JSON file with landmark names mapped
to `[x, y]` pixel coordinates:

```bash
python import_character.py generated/nour characters/nour/character.json --landmarks nour_joints.json
```

The importer creates a 15-bone hierarchy compatible with the existing
`MotionController` bone names, binds each layer rigidly to its anatomical
pivot, checks canvas registration and alpha coverage, copies textures beside
the rig file, and writes the existing version-1 character format. Load it with
`rig2d.character.load_character`.

The proportion template is an initial rig, not guaranteed anatomy detection.
For production-quality movement, use accurate joint landmarks and verify
joint overlap/occlusion. A single flattened image cannot supply hidden limb
pixels or reliable multi-view geometry. Each layer's PNG should already be
registered to the common canvas and contain enough hidden overlap at joints.
