# Environment Props Pro — Design

**Date:** 2027-01-01

## Intent
Turn Environment Props from a one-shot image decorator into a reusable, story-aware 2D world-building system. A scene should contain identifiable props with spatial data, depth, states, interaction rules and optional construction metadata.

## Goals
- Generate coherent object packs selected from the scene, not generic clutter.
- Cover tools and weapons, furniture, kitchenware, architecture/building modules, decoration, vegetation and small objects.
- Preserve each object as an independently addressable transparent asset with world position, dimensions and depth.
- Render props through the existing camera/depth pipeline and animate them deterministically from timed scene events.
- Model pickup/drop, use, open/close, activate/deactivate, break/repair, hide/show and attach/detach.
- Generate modular building blueprints with parts, dependencies, materials and staged construction.
- Provide deterministic inventory/crafting/construction primitives.
- Keep credentials in environment variables; retain resumable generation and safe asset paths.

## Non-goals
- A 3D engine, physics simulation, multiplayer or game runtime.
- Automatic hand-bone IK or guaranteed contact animation in this increment.
- Production-perfect visual quality without provider-backed visual QA.
- New third-party runtime dependencies or Godot.

## Approaches
1. Keep full-canvas prop layers only: simple, but object movement and reuse remain awkward.
2. Add an independent game engine: duplicates camera/render/scene systems and conflicts with the existing architecture.
3. Extend the existing environment and frame pipeline with typed props and deterministic events; keep generation as an addon. Selected because it reuses Rig2D camera, depth compositor, manifests and addon lifecycle.

## Design

### Data model
Add immutable EnvironmentProp definitions to rig2d/environment.py: stable id, display name, category, asset, world-space position, world-space size, depth, rotation, opacity, tags, interaction capability, optional collision rectangle, attachment points and named visual states. Extend Environment with a backwards-compatible props=() field. Parse optional props in version-1 manifests; old manifests remain valid. Resolve every prop asset under the environment root and reject traversal.

### Playback and rendering
Add PropEvent and deterministic sampling in rig2d/prop_system.py. Events support move, rotate, scale, visibility, state, attach and detach. Sampling is stable for arbitrary monotonic frame times and rejects invalid references/timings. Extend FramePlan with prop events and pass sampled prop poses to camera rendering. Render independent prop sprites with camera translation, zoom, depth ordering and alpha. No physics claim: collision metadata is descriptive/queryable.

### Building and crafting
Add validated Blueprint, BlueprintPart, Recipe, Inventory and ConstructionSession primitives. Construction stages require declared parts/dependencies and material quantities; invalid or duplicate placement is rejected. Snapping is grid-based and deterministic. Recipes consume materials atomically only when all ingredients are available.

### AI generation
Expand the planner schema with interaction class, states, tags, collision/attachment metadata and optional construction blueprints. Generate isolated transparent prop PNGs, not full-canvas composites; persist spatial metadata in the environment manifest. Keep per-asset caching and a context/provider fingerprint. Preserve authored props and layers. Validate model output strictly before writing manifests. Generate modular building sets and a blueprint describing order and materials.

### Addon UX
Keep the contribution-based extension. Provide generation modes for scene dressing and modular building kits, category filters, maximum object count and a concise result summary. Keep image generation off the UI thread. Never expose API keys.

## Constraints and compatibility
- Python and Pillow only for core prop rendering and data models.
- Existing environment and scene manifest version 1 remain readable; new fields are optional.
- Existing render output without props must remain behaviorally equivalent at the pixel level.
- Props use environment world coordinates and depth ordering; transparent sprites are required.
- Addons remain trusted in-process Python and are not sandboxed.

## Quality bar
Unit tests cover schema validation, safe paths, event sampling, camera rendering and depth ordering, recipes, construction dependencies and deterministic resume. CI must be inspected before claims. Live AI output requires separate visual verification.

## Automatic story integration

The AI storyboard can emit named prop actions. World generation includes those required prop names and requested visual states in each location's prop-generation context. The generated environment must contain the required props/states or generation fails explicitly. The story adapter resolves named actions to prop IDs and emits timed scene-manifest events. Shot retiming scales prop event start/end times with all other timed data.
