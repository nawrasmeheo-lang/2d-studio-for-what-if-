# Plan — Extensible Studio Platform (two batches)

## Global constraints
- Work on feature/extensible-studio-platform, based on the inspected main SHA.
- Preserve current PySide6 app and renderer; no Godot.
- Exactly two implementation batches.
- Use the existing trusted in-process addon runtime; do not claim sandboxing.
- Write tests before implementation for each new behavior.
- Keep commits scoped to the two batches and their tests/docs.

## Batch 1 — Contribution API and lifecycle
1. Add tests for panel/command/tool/engine contribution validation, duplicate IDs, snapshots, and owner revocation.
2. Implement typed contribution records and owner-aware registry.
3. Extend Runtime publisher/context to publish contributions only for declared manifest capabilities; revoke on disable/failure.
4. Add tests for activation, rollback, and cleanup.
5. Document the contribution API.

Expected: focused addon test suite passes; existing runtime behavior remains unchanged.

## Batch 2 — Desktop integration and selectable engines
1. Add tests for editor-side contribution mounting/engine resolution using lightweight fake contributions.
2. Implement a Qt-independent contribution adapter for panel/command/tool discovery.
3. Integrate the adapter in Editor: mount panels and actions safely; keep built-in UI intact.
4. Resolve the renderer through engine contributions, preserving SpecializedRenderEngine as fallback.
5. Add a sample addon and user-facing addon author guide.
6. Run focused tests, compile checks, and CI; inspect actual workflow results.

Expected: sample addon contributes visible UI/action and a selectable engine provider; built-in editor starts without addons.

## Verification
- Focused addon tests for each batch.
- Full Python suite and MVP validation after Batch 2.
- Known baseline failure on current main: real FFmpeg subtitle-mux integration test fails with ffmpeg exit 183. Do not attribute this to addon work; report separately and do not claim full suite green unless fixed and re-run.
