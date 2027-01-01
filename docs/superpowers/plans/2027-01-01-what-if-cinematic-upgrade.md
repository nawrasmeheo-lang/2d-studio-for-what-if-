# What If cinematic production upgrade — two-batch implementation plan

## Intent
Upgrade the existing 2D studio toward story-driven animated episodes comparable in production grammar to What If Limbo: stable characters, readable acting, believable prop interaction, deliberate camera language, continuity between shots, and an automated edit/quality gate. Keep the existing Python/Pillow/FFmpeg pipeline and scene-manifest compatibility. Do not introduce a game engine.

## Existing foundation
The repository already has hierarchical rigs, a two-bone IK primitive, motion and expression timelines, phoneme/viseme alignment, secondary motion chains, environment props, prop events, camera keyframes, dialogue audio, subtitles, and MP4 export. The work must compose and extend these capabilities instead of duplicating them.

## Approaches
1. Replace the animation and render stack wholesale — rejected because it would break existing manifests and reimplement working systems.
2. Add independent, typed timeline and production-planning layers that adapt the existing rig, scene, camera, and export primitives — selected because it preserves compatibility and allows deterministic tests.
3. Depend on an external game/animation engine — rejected because the user explicitly wants a 2D film studio, not a game project.

## Batch 1 — Character performance and interaction
- Add validated two-bone IK target events with deterministic interpolation, priority, blending, and safe unreachable-target handling.
- Add an actor performance composer that combines motion, expression, phoneme/viseme, and IK tracks into one deterministic sample.
- Add prop attachment resolution against named actor bone targets so held props can follow the actor's hand over time, while preserving current semantic attachment metadata and falling back safely when a target is unavailable.
- Add secondary-motion profile presets for hair, cloth, accessories, and tails using the existing spring/chain simulation.
- Add focused tests for solver geometry, timeline overlap, deterministic seeking, attachment behavior, and invalid data.

## Batch 2 — Cinematic direction and episode finishing
- Add a deterministic cinematic director that chooses framing, subject focus, camera center, zoom, and camera moves from shot beats, dialogue, and action intensity.
- Add a continuity ledger for actor world positions, facing, wardrobe/identity references, and prop states across adjacent shots; never silently change identity assets.
- Add an episode edit planner for shot rhythm, transition placement, dialogue-safe cuts, music/effect cues, and subtitles.
- Add a pre-export quality report for missing assets, invalid/overlapping timelines, off-screen subjects, missing dialogue/viseme coverage, discontinuous placements, and unsafe paths.
- Connect these planners to story-to-scene production with backward-compatible opt-in/defaulted manifest fields and add integration tests.

## Constraints and non-goals
- Existing v1 scene/environment/story manifests remain readable.
- Deterministic random-access frame sampling; no stateful dependence on render order.
- No game engine, no proprietary paid runtime dependency, no hardcoded or exposed API secrets.
- No claim of visually verified AI output without live provider runs and rendered frame review.
- Preserve existing branch and PR; do not merge without explicit user approval.

## Acceptance
- All new units and integration tests pass.
- Existing Python suite and animation workflow pass.
- Python compilation passes.
- PR #3 remains open and unmerged; its description records delivered batches and any environment-specific verification gaps.
