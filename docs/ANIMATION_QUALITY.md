# Animation Quality

The 2D animation stack uses shared easing curves so character clips and camera
keyframes can be tuned with the same deterministic timing vocabulary.

## Supported curves

- `linear`: constant normalized progress.
- `smoothstep` (default): smooth acceleration and deceleration.
- `smootherstep`: flatter endpoint velocity and acceleration.
- `ease_in`: deliberate acceleration from rest.
- `ease_out`: controlled deceleration into a pose or camera mark.
- `ease_in_out`: symmetric acceleration and deceleration.

Use `Clip(..., easing="smootherstep")` for keyed rig motion and
`sample_camera(keys, time, default, easing="ease_in_out")` for camera moves.
Existing calls remain compatible and retain the previous smoothstep behavior.

Progress is clamped to [0, 1], endpoints are exact, and unknown curve names or
non-finite progress values raise `ValueError`. The easing layer is deterministic
and has no runtime dependency on a game engine or graphics package.

## Automated quality checks

`tests/test_easing.py` verifies curve endpoints, symmetry, monotonicity,
clamping, invalid input handling, and integration with both character clips and
camera keyframes. The complete project suite is run by the Animation engine
GitHub Actions workflow.

These checks validate timing mathematics and deterministic sampling. They do
not replace visual review of rendered acting, foot contact, character identity,
or shot composition.
