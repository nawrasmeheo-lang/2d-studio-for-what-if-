# Story-to-scene adapter

The third production stage connects the story plan and generated world package
to the existing Rig2D scene renderer. It retains the story's shot order,
per-shot duration, character actions, facial cues, dialogue timing metadata,
and locked character identity records.

## Direct a generated world package

```bash
python -m rig2d.world_director output/world/world_manifest.json
```

The bridge creates portable root-relative environment manifests, then writes
one version-1 scene manifest per planned shot. The generated actor motion
events include the full procedural action vocabulary: idle, walk, run, jump,
attack, hurt, fall, get_up, dodge, block, sit, talk, point, celebrate, cry,
sneak, land, wave, and look_around.

The same imported character asset and identity fingerprint are retained for
every occurrence of a character. Camera keys are derived from shot type and
mood, with a modest push-in and a focus offset based on the lead actor's
planned screen position.

## Render a directed shot

```bash
python produce_scene.py output/world/story_001.scene.json --output output/shot-001.mp4
```

The scene renderer uses the existing layered character renderer, 15-bone rig,
procedural motion controller, foot contact/IK, secondary spring system, face
events, camera interpolation, and FFmpeg exporter.

## Current boundaries

- The action library provides procedural performance poses and timing, not
  frame-by-frame hand-authored animation. Complex impacts and acrobatics still
  need visual review and refinement.
- Story dialogue and speech-activity timings remain metadata at this stage;
  this bridge does not claim phoneme-level lip-sync.
- Generated environments currently use the background layers supplied by the
  world package. This stage does not invent extra parallax artwork.
- The generated scene manifests are ready for rendering, but this command does
  not automatically assemble all shots into a feature-length final MP4.
- Visual identity locks are carried forward and validated by the existing
  identity resolver; they do not guarantee that independently generated body
  part images are perfectly aligned.
