# Story-to-scene adapter

The deterministic story director now feeds the universal scene-manifest renderer.
This bridge splits a UTF-8 story into sentence-sized shots, selects a configured
environment, maps supported locomotion cues into timed MotionEvent entries, and
writes ordinary version-1 scene manifests.

## Generate scene manifests

Place the environment JSON and character JSON/assets in the same asset directory.
The environment JSON must declare a center anchor (or another first anchor), and
the character path must be relative to that directory.

    python plan_story.py story.txt --environment assets/forest/environment.json --character hero/character.json

The generated scene JSON files are written beside the environment manifest. To render every shot and assemble a single episode automatically:

    python produce_story.py story.txt --environment assets/forest/environment.json --character hero/character.json --output output/episode.mp4

For individual shots, use the lower-level scene producer:

    python produce_scene.py assets/forest/story_001.scene.json --output output/shot-001.mp4

## Current boundaries

- This is a deterministic offline director, not a generative language model. It uses
  keyword cues from the existing Arabic/English director.
- Walk, run, jump and idle are connected to the procedural motion controller.
- Detected emotions are emitted as `face_events` and played by the scene
  renderer when the imported character package contains the matching face layers.
- Attack, hurt and sit are retained as requested-action metadata but currently fall
  back to idle until dedicated pose/action systems are integrated.
- The adapter creates one scene manifest per sentence. Automatic shot concatenation,
  dialogue generation/lip-sync, and a complete multi-character screenplay pipeline
  remain future integration work.
- Real character and background artwork must be supplied in the asset directory.
