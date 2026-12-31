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
They are separate parts; expression switching is a later animation feature.

## Skeleton and depth

The importer creates a 15-bone hierarchy using the 14 supplied anatomical
landmarks plus a root. Each PNG layer is bound to the corresponding anatomical
bone pivot. Default depth ordering places legs and the far-side arm behind the
torso, then the head, near-side arm and facial overlays. If the generated
character uses a different overlap arrangement, add a `z_order` object to
the manifest mapping layer names to integer depths.

## Automatic rig quality report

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

## Import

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

The proportion template is only a fallback. Production-quality movement
depends on correctly generated separate layers, hidden joint overlap, accurate
landmarks and visual review. A flattened image cannot provide these by itself.
