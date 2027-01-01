# Desktop Studio Workspace

The desktop editor keeps the existing stage, rig, timeline, AI tools and export pipeline. The right inspector is grouped into **Scene & Rig**, **AI & Export**, and **Add-ons** tabs so the scene tools are not buried beneath the AI workflow. The workspace toolbar now supports scene management:

- **New** adds an empty scene.
- **Duplicate** copies the selected scene, including keyframes, actor pose keys, props, background color and background image.
- **Rename** changes the selected scene label.
- **Delete** removes the selected scene and shifts all per-scene data together. A project always keeps at least one scene.

Scene labels are saved in the optional `scene_names` field in the `.whatif` project. Older projects without that field continue to load and receive default labels.

## Project safety

The window title and workspace indicator show when there are unsaved changes. Save (`Ctrl+S`) writes to the current project after the first save; Save As (`Ctrl+Shift+S`) chooses another path. Opening another project (`Ctrl+O`) or closing the editor asks whether to save, discard, or cancel when changes are pending.

## Keyboard shortcuts

| Shortcut | Action |
|---|---|
| `Ctrl+S` | Save project |
| `Ctrl+Shift+S` | Save project as |
| `Ctrl+O` | Open project |
| `K` | Add keyframe |
| `Space` | Play / pause |
| `Delete` | Delete selected scene object |

Scene changes preserve their own rig pose, keyframes, objects and backgrounds. Duplicated scene state is deep-copied so later edits do not affect the source scene. When a layered character is loaded, the timeline track selector follows that rig's bone list and displays keyframe markers from the actor's bone tracks as well as the built-in rig tracks.
