# What If Studio 2D — Reliability audit

Status: in progress. This document records verified findings separately from areas that still need runtime validation.

## Confirmed findings and fixes

| Area | Finding | Change |
|---|---|---|
| CI / Qt | MVP validation could not collect the real desktop UI tests because `libEGL.so.1` was missing. | Install `libegl1` in the MVP validation job. |
| CI coverage | The MVP workflow only ran on `main`, so recovery branches and pull requests could miss the render smoke test. | Run on `fix/**` pushes and pull requests targeting `main`. |
| Rig reference export | The workflow returned a path for `visual_style_reference.txt` without writing the file. | Write the style reference and test all three outputs. |
| Timeline | Deleting a keyframe returned early if the built-in rig had no key at that frame, leaving an actor-only keyframe undeletable. | Delete built-in and actor keys independently; test actor-only deletion. |
| Scene state | Storing a scene with a loaded actor and an empty pose created an empty actor keyframe at the current frame. | Only persist actor pose keys when there is an actual pose payload; add a regression test. |
| Viewport rigging | Rig mode only hit-tested the built-in demo pose, not the bones of a loaded layered character. | Map actor bone pivots into viewport coordinates and allow direct bone rotation; add an interaction test. |

## Remaining audit areas

- Run the full test suite against the latest PR head and inspect every failure, not just the summary.
- Exercise the desktop application in a real display session on Windows; offscreen Qt tests do not prove packaged-app behavior.
- Verify OpenAI and Gemini text, image, and speech calls with valid credentials and provider responses.
- Test character package import, layered rig deformation, expression switching, timeline playback, scene switching, and project save/load with real assets.
- Verify audio mixing, FFmpeg export, native renderer fallback, and packaged Windows export.
- Audit every visible UI action for a real handler, meaningful feedback, and failure recovery.
- Review project-file validation, path handling, large assets, and add-on failure isolation.

## Verification rules

- A green CI run proves only the steps in that workflow on the exact commit tested.
- Provider integrations require credentials and live API tests; unit tests with mocked or missing credentials do not prove provider availability.
- Offscreen Qt tests do not replace manual Windows desktop smoke tests.
- The recovery PR remains draft and must not be merged until the latest head has green required checks and the remaining runtime checks are reviewed.
