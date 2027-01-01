# Environment Props Pro — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox syntax for tracking.

**Goal:** Upgrade Environment Props into a first-class, story-aware 2D object, interaction, crafting and modular construction system integrated with Rig2D rendering.

**Architecture:** Add typed props to the existing environment model and render them in the existing camera pipeline. Add deterministic prop events, inventory/recipes and staged construction as independent pure-Python modules. Extend the addon generator to produce validated standalone assets and metadata while retaining backward-compatible manifests.

**Tech Stack:** Python, Pillow, existing Rig2D scene/frame pipeline, PySide6 addon UI, unittest/pytest.

**Spec:** docs/superpowers/specs/2027-01-01-environment-props-pro-design.md

## Global Constraints
- Keep the existing Rig2D renderer and addon system; do not add a parallel engine.
- Do not add Godot or third-party runtime dependencies.
- Preserve old environment version-1 manifests and no-prop rendering behavior.
- Reject unsafe asset paths and invalid AI-generated schema before writing.
- Never store API keys in manifests or addon files.
- Treat generated PNG transparency and visual quality as provider-dependent; validate actual alpha.
- Addons remain trusted in-process and are not sandboxed.

## Review Focus
- Existing manifests without props must load and render unchanged — Task 1.
- Invalid or escaping prop asset paths must fail before any file is opened — Task 1.
- Equal-time, overlapping and out-of-order prop events must sample deterministically — Task 2.
- Camera zoom, parallax and off-screen prop coordinates must not crash rendering — Task 3.
- Missing ingredients, duplicate construction placement and dependency cycles must not mutate state — Task 4.
- Partial AI generation failure must not publish an incomplete environment manifest — Task 5.

---

### Task 1: First-class environment prop schema
**Files:** Modify rig2d/environment.py and rig2d/environment_manifest.py; create tests/test_environment_props_model.py.
**Interface:** EnvironmentProp(id, name, category, asset, position, size, depth=1.0, rotation=0.0, opacity=1.0, tags=(), interaction="none", collision=None, attachment_points={}, states={}); Environment(size, layers, anchors={}, props=()).
- [ ] Write tests for valid props, invalid coordinates/dimensions/opacity/interaction, duplicate IDs, legacy manifest loading and traversal rejection.
- [ ] Run focused tests and verify expected failures before implementation.
- [ ] Implement immutable validation and optional manifest parsing; ensure referenced assets stay under the manifest root.
- [ ] Run pytest tests/test_environment.py tests/test_environment_props_model.py.
- [ ] Commit schema and tests.

### Task 2: Deterministic prop interaction timeline
**Files:** Create rig2d/prop_system.py and tests/test_prop_system.py.
**Interfaces:** PropEvent(start, end, prop_id, action, position=None, rotation=None, scale=None, state=None, visible=None, attachment=None); PropPose(prop_id, position, rotation, scale, opacity, visible, state, attachment=None); sample_prop_poses(props, events, time).
- [ ] Test pickup/drop/attach/detach, movement interpolation, state/visibility changes, unknown prop IDs, invalid timing and deterministic repeated sampling.
- [ ] Verify RED.
- [ ] Implement pure deterministic event sampling; later event start wins for discrete state, numeric transforms interpolate over the event interval.
- [ ] Run pytest tests/test_prop_system.py.
- [ ] Commit event model and tests.

### Task 3: Render props in the existing camera pipeline
**Files:** Modify rig2d/environment_camera_render.py and rig2d/frame_pipeline.py; modify tests/test_frame_pipeline.py; create tests/test_environment_prop_render.py.
**Interfaces:** render_camera(..., prop_poses=()) accepts sampled PropPose values; FramePlan adds prop_events=() and samples environment props.
- [ ] Test sprite placement, alpha, depth ordering, rotation/scale, visibility and unchanged output with no props.
- [ ] Verify RED.
- [ ] Implement prop projection using world coordinates, camera zoom and depth; reuse renderer asset cache.
- [ ] Run pytest tests/test_frame_pipeline.py tests/test_environment_prop_render.py.
- [ ] Commit rendering integration and tests.

### Task 4: Materials, recipes and modular construction
**Files:** Create rig2d/construction.py and tests/test_construction.py.
**Interfaces:** Recipe(id, name, ingredients, output_id, output_quantity=1); Inventory(items=None) with add(item, quantity), count(item), craft(recipe); BlueprintPart(id, prop_id, position, size, depth, requires=(), materials={}); Blueprint(id, name, grid_size, parts, materials={}); ConstructionSession(blueprint, inventory) with place(part_id, position), progress, complete.
- [ ] Test atomic recipe consumption, insufficient materials, dependency ordering/cycles, grid snapping, duplicate placement and completed blueprint.
- [ ] Verify RED.
- [ ] Implement immutable recipe/blueprint validation and deterministic construction progression.
- [ ] Run pytest tests/test_construction.py.
- [ ] Commit construction primitives and tests.

### Task 5: AI generator and addon workflow
**Files:** Modify rig2d/environment_props.py, addons/environment-props/plugin.py, addons/environment-props/addon.json, tests/test_environment_props.py and docs/ENVIRONMENT_PROPS_ADDON.md.
**Interface:** Extend generate_environment_props(..., mode="scene", categories=None, include_blueprints=True). Persist standalone prop assets and typed metadata under optional props in environment manifest. Generate blueprints.json when requested.
- [ ] Add tests for categories, metadata, modular house kit output, cache invalidation and atomic manifest update on provider failure.
- [ ] Verify RED.
- [ ] Implement strict response validation, stable per-prop cache keys, standalone transparent sprites, blueprint output and UI controls.
- [ ] Run focused environment prop tests.
- [ ] Commit generator and addon integration.

### Task 6: Documentation and integration verification
**Files:** Modify README.md and docs/ENVIRONMENT_PROPS_ADDON.md; create docs/ENVIRONMENT_PROPS_PRO.md.
- [ ] Document manifest schema, event actions, blueprint and recipe formats, limitations and setup.
- [ ] Run the complete Python suite: pytest.
- [ ] Inspect workflow runs and logs for the exact head commit; report unavailable or failed jobs.
- [ ] Review changed files against the spec and report deferred limitations.
- [ ] Commit documentation and final integration fixes.

## Completion criteria
- Old environment manifests remain supported.
- Prop assets render independently with camera/depth behavior.
- Timed prop events are deterministic and test-covered.
- Inventory, recipes and construction validate dependencies and atomic material use.
- AI output is schema-validated, resumable and safely written.
- The addon exposes scene dressing and modular building generation.
- Full test and CI evidence is reported without overstating live AI visual quality.

### Task 7: Automatic story-to-prop generation and action binding

**Files:**
- Modify: rig2d/ai_story_director.py
- Modify: rig2d/story_plan.py
- Modify: rig2d/character_world.py
- Modify: rig2d/story_adapter.py
- Modify: produce_story.py
- Create: tests/test_story_adapter_props.py

- [x] Extend AI storyboard output with validated named prop actions.
- [x] Preserve prop actions in story plan checkpoints.
- [x] Generate each location's prop pack automatically during world generation.
- [x] Require story-mentioned prop names and action-required visual states in generated packs.
- [x] Resolve named prop actions into environment prop IDs and scene-manifest events.
- [x] Retiming now scales prop event times together with other shot events.
- [ ] Execute focused and full test suites when a runnable CI environment is available.

### Task 8: Depth correctness and world resume safety

- [x] Interleave prop sprites with environment layers by depth.
- [x] Clip partially off-screen props safely.
- [x] Preserve authored props and non-background layers when refreshing environment backgrounds.
- [x] Add tests for depth ordering, offscreen clipping and world resume preservation.
- [ ] Verify all changes in CI against the final PR head.

### Task 9: Materialize house blueprints in the environment

**Files:**
- Modify: rig2d/construction.py
- Modify: addons/environment-props/plugin.py
- Create: tests/test_blueprint_application.py

- [x] Parse generated blueprint catalog entries into validated Blueprint objects.
- [x] Apply parts in dependency order and snap placements to the construction grid.
- [x] Create independent placed environment props from the generated source assets.
- [x] Persist material consumption and environment changes with staged file replacement and rollback.
- [x] Expose Build house from blueprint in the addon tools.
- [ ] Verify the complete path in CI and in a real Studio session.
