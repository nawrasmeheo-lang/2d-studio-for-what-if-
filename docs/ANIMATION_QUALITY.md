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

## Character performance and foot contact

MotionEvent uses a hold envelope rather than a sine pulse: the requested
action eases in, remains readable through its active interval, and eases out.
fade_in and fade_out are independent seconds-based controls. A zero fade
makes that edge immediate.

MotionController.sample_with_contacts(...) adds a contact-aware locomotion
path and returns (pose, contact_state). Supply ground_y in rig/world units.
For chronological playback, pass the returned contact state into the next
frame to preserve each planted foot anchor. If no state is supplied, sampling
remains deterministic for that time but starts a fresh contact solution. The
sampler uses FootLock hysteresis and corrects the root from planted-foot
anchors; it is an approximate 2D constraint, not a full leg IK solver. It
works best with a top-level root bone and left_foot / right_foot bones.

## Pose-sequence quality report

`rig2d.animation_quality.analyze_pose_sequence(rig, frames, fps=24, ...)`
provides deterministic structural QA over sampled poses. Each frame contains a
finite, strictly increasing `time`, a rig-local `pose` mapping, and optional
`contacts` mapping from foot-bone names to `FootLock` values. The report measures
maximum planted-foot speed in world units per second and maximum per-bone scale
drift. Configurable thresholds emit `foot_slide` and `bone_length_drift` issues;
`ok` is false when either threshold is exceeded. Invalid samples, unknown bones,
malformed contact states, and non-finite settings fail fast with `ValueError`.
This report is intended for CI and pre-render checks; it cannot judge silhouette,
acting appeal, texture quality, or semantic correctness.

## Secondary motion and camera

Secondary chains retain fixed segment lengths and subdivide larger time steps
to avoid unstable spring integration. Camera keyframes share the same easing
library as body clips; select ease_in_out for deliberate cinematic reframing
or smootherstep for soft starts and stops. Keep smoothstep for compatibility.

Automated contact and spring tests cover deterministic sampling, contact
hysteresis, ground validation, finite large-step behavior, and fixed chain
lengths. These structural checks do not replace rendered review at the target
frame rate for foot sliding, silhouette readability, secondary motion, and
camera composition.