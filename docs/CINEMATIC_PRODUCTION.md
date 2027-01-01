# Cinematic 2D Production Upgrade

This upgrade adds a deterministic acting and episode-direction layer on top of the existing Rig2D animation and scene pipeline. It is designed for story-driven animated episodes, not gameplay.

## Batch 1 — Character performance

- `rig2d.actor_ik` solves validated two-bone chains against world-space targets, supports animated target tracks, priority ordering, blending, and safe projection of unreachable targets.
- `bone_attachment` resolves held-object attachment points from the solved bone transform.
- `rig2d.acting_performance.sample_performance` composes existing MotionController tracks, expression events, phoneme/viseme cues, IK and named attachment points into one deterministic sample.
- `rig2d.secondary_profiles` supplies reusable spring-chain presets for hair, cloth, accessories, tails and scarves.

Example:

```python
from rig2d.actor_ik import IKTargetEvent
from rig2d.acting_performance import sample_performance

performance = sample_performance(
    rig, motion_controller, time_seconds,
    motion_events=actor.motion,
    face_events=actor.face_events,
    phonemes=actor.phonemes,
    ik_events=(IKTargetEvent(
        0.4, 1.2, "right_upper_arm", "right_lower_arm", "right_hand",
        (420, 260), bend=1,
    ),),
    attachment_points={"held_sword": ("right_hand", (8, 0))},
)
```

The scene manifest carries IK events and named attachment points. `produce_scene.py` passes them into `PerformancePlayer`; the unified scene session converts rig-space sockets into world coordinates and the environment prop compositor moves attached props to those sockets on every sampled frame. Story pickup/attach actions naming `Character.right_hand` or `Character.left_hand` automatically create a reach IK track toward the prop.

## Batch 2 — Cinematic direction and episode finishing

- `rig2d.cinematic_director.plan_camera_keys` derives three camera keys from actor staging, shot framing, mood and camera direction. Close shots favor the actor with dialogue; group shots retain the group.
- `rig2d.continuity.validate_story_continuity` checks that named characters retain the same asset and reports large normalized staging jumps; it also records final prop states.
- `rig2d.episode_edit.preflight_episode` checks scene/environment/actor/prop asset paths and event/camera timing before rendering.
- `rig2d.episode_edit.build_episode_edit` creates an episode timeline, transition timing, pacing labels and dialogue cues.
- `produce_story.py` applies hard cuts, FFmpeg crossfades and dip-to-black transitions, and offsets dialogue, effects, music and subtitles against the overlapping edit timeline.

The story adapter now automatically writes these sidecars beside generated scene manifests:

- `continuity_report.json`
- `episode_edit_plan.json`
- `production_quality_report.json`

The world-to-scene adapter also carries generated prop assets and visual state assets into portable environment manifests.

## Compatibility and limits

- Existing version-1 scene manifests remain readable.
- All sampling is deterministic and supports random-access time evaluation.
- Camera and edit plans are machine-readable and feed the existing camera/FFmpeg pipeline; suggested crossfades and dip-to-black transitions are planning metadata, not yet a frame-blended FFmpeg transition renderer.
- IK and attachment solving are integrated into the built-in `PerformancePlayer` and unified scene prop compositor. Custom actor players can expose the same `set_ik_world_transform` and `attachment_positions` interface.
- Identity checks verify asset-path continuity; they do not guarantee that an image model generated visually identical artwork.
- Automated preflight checks structure and file references, not subjective visual quality. Live provider generation and frame-by-frame visual review are still required for visual QA.

## Generated sidecars

The story adapter writes a continuity report, edit plan and quality report next to its scene manifests. The edit plan is applied by the FFmpeg episode assembler. Crossfade and dip-to-black overlaps reduce the final runtime and the dialogue, effects, music and subtitle timelines are offset against the same edit map.


## Full cinematic orchestration and shot review

`produce_story.py` now performs a technical review for every rendered shot before episode assembly.
Each shot receives:
- `<output>.shot-reviews/<shot>.preview.jpg`: a midpoint preview frame (when FFmpeg is available).
- `<output>.shot-reviews/<shot>.review.json`: duration, dimensions, status, and review issues.

The review states are:
- `pass`: readable video, valid video stream, expected viewport and duration, and preview generated.
- `review`: the video is readable but duration/viewport differs or a preview could not be generated.
- `fail`: missing/empty or structurally invalid rendered output.

Only `pass` shots proceed to episode assembly. A `review` or `fail` result raises a shot-review gate error before editing, audio muxing, or subtitle embedding. For a human-reviewed exception, set `approved` to `true` in that shot’s `.review.json` report, then rerun; the approval is preserved only while the rendered MP4 SHA-256 remains unchanged; replacing the shot invalidates the approval. Fix the affected render/tooling issue and rerun; the existing shot cache avoids re-rendering unchanged valid shots. This is technical QA, not semantic visual evaluation of acting, composition, or story continuity.
