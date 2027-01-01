# Plan — Studio UI completion

## Global constraints
- Branch: feature/studio-ui-completion, based on main.
- Preserve PySide6, the current stage/AI/timeline implementation, and .whatif compatibility.
- No secrets or generated assets in commits.
- Tests first for the scene catalog model; CI is the executable verification environment.

## Task 1 — Scene catalog model (TDD)
1. Add tests for initial names, add, duplicate, rename, delete, and remapping scene-indexed state.
2. Implement a Qt-independent SceneCatalog and scene-state remapping helpers.
3. Run the focused tests through GitHub Actions after integration.

## Task 2 — Integrate scene management in the desktop editor
1. Add New, Duplicate, Rename and Delete scene actions.
2. Preserve per-scene state maps while changing the scene catalog.
3. Persist optional scene_names in .whatif files and load legacy files with default names.
4. Add unsaved-state tracking, project title updates, safe open/new behavior, and keyboard shortcuts.

## Task 3 — Documentation and verification
1. Document scene controls and shortcuts.
2. Compile all Python modules and run the full pytest suite in CI.
3. Inspect the workflow results for the exact PR head before reporting status.

## Acceptance
- Scene CRUD operations preserve the state associated with each scene.
- Existing .whatif files load without migration.
- New project files persist scene names.
- Editor shortcuts and dirty-state behavior are wired to real actions.
- Python compilation and test workflow pass, or any failures are reported precisely.
