# Universal 2D scene production

The current rendering path is deliberately independent of a game engine.

## Pipeline API

- `load_scene(path)` loads the version-1 JSON scene manifest.
- `EnvironmentRenderer(root)` loads environment layer images.
- `build_scene_session(scene, renderer, actor_players, viewport)` binds character players to scene anchors.
- `UnifiedSceneSession.frame(time, camera, viewport, plan)` produces one RGBA frame.
- `produce_scene(...)` streams the complete scene to MP4 through FFmpeg.

Actor manifest entries support both `motion` events (walk/run/jump/idle) and
`face_events` (neutral/happy/sad/angry/surprised/scared). For example:

```json
{
  "id": "hero",
  "asset": "characters/hero/character.json",
  "anchor": "ground",
  "motion": [{"start": 0, "end": 4, "name": "walk", "travel": 120}],
  "face_events": [{"start": 1.2, "end": 2.8, "expression": "happy", "priority": 1}]
}
```

The scene loader validates these cues, and the production player's frame
renderer selects the matching AI-generated facial overlays at each timestamp.

The production adapter expects `actor_players` to map each scene actor ID to a player exposing `frame(time, size, quality, safe)` and optionally `reset()`.

## Frame effects

`FramePlan` accepts:
- `LightingPlan`: ambient color, point lights and final grade.
- `SoftShadowSurface`: world-space light and occluders, plus depth and feather.
- `EffectLayer`: atmosphere or particle style at a chosen depth.

The compositor sorts surfaces from lower depth (farther) to higher depth (nearer). Equal-depth layers preserve insertion order. Actor and effect frames must match the viewport dimensions.

## Video export

`produce_scene` streams frames to FFmpeg; it does not retain the episode in RAM. H.264 output requires even viewport dimensions and FFmpeg on PATH. Dialogue is a sequence of `(wav_path, start_seconds)`; WAV inputs are passed to the existing audio mixer. The caller supplies character animation players and camera keyframes.

## Current limitations

- Point-light shading is screen-space and does not yet calculate per-pixel occlusion from arbitrary character silhouettes.
- Shadow geometry is supplied as line-segment occluders; automatic silhouette extraction is not implemented.
- Fog and particles are procedural overlays, not volumetric effects.
- This path is not yet the default route in the legacy story-only `generate.py` GUI.
- The full CI suite is being repaired; a green run is required before calling this production-ready.


## Advanced motion envelopes and secondary chains

Each scene motion event can optionally set `fade_in` and `fade_out` in seconds.
The event keeps its existing smooth pulse envelope and applies smoothstep ramps
at both ends, reducing abrupt starts/stops when the director schedules short
actions or overlapping beats. Defaults are 0.12 seconds; set either value to
zero for an immediate edge.

Actors may also declare optional `chain_bindings` in the scene manifest for
secondary follow-through such as long hair, hoodie strings, coat tails or loose
accessories. Each binding specifies a rig `root`, ordered child `bones`,
segment `lengths`, optional `direction`, `frequency` and `damping`.
The scene loader validates the chain against the character hierarchy and the
production adapter passes it to deterministic secondary-rig playback. Chains
must already exist in the character skeleton; this does not invent bones or
separate flattened artwork into new layers.


## Validation and deterministic secondary motion

Scene loading rejects actor motion and facial-expression events that extend
past the scene duration. Secondary chain bindings validate their root and bone
names, hierarchy, segment count and positive physical parameters before
playback. Playback uses a canonical 60 Hz simulation state so seeking and
repeated samples can be reproduced deterministically; use `PerformancePlayer.seek`
to reset and sample a time from the beginning.


Motion performance includes full-body counterposes for jumps, landings and
get-up recovery: the arms and shoulders now react with the legs and torso,
and landing applies a controlled vertical squash. Existing action channels
remain additive and are still sampled deterministically from scene time.
