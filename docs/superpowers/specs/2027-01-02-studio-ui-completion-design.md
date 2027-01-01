# Studio UI Completion — Design

## Intent
Make the existing PySide6 editor feel like a usable production workspace rather than a fixed demo. Keep the current stage, rig controls, timeline, AI tools, renderer and .whatif format compatible.

## Chosen approach
Extend the current editor in place and extract scene-list operations into a small Qt-independent model. A new frontend framework or a rewrite is rejected because the existing editor already owns the production workflows and project format.

## Scope
- Add real scene management: create, duplicate, rename and delete scenes.
- Preserve all per-scene state when scenes are inserted or removed: rig pose, keyframes, props, backgrounds and actor keyframes.
- Add project-aware window title and unsaved-change indicator.
- Add keyboard shortcuts for save/open, play/pause, keyframe, and delete selected prop.
- Guard destructive project actions against losing unsaved edits.
- Keep existing .whatif projects readable and write scene names in a backward-compatible optional field.

## Non-goals
No rewrite of the renderer, AI pipeline, animation engine, asset generation or project serialization. No claim of visual production readiness; this batch is editor workflow completion.

## Constraints
Use PySide6 already in requirements. Keep scene operations testable without starting Qt. Never store API keys in project files. Existing projects without scene names receive stable default labels.
