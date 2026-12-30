# WHAT IF automatic animation prototype
Install Python 3.11, FFmpeg on PATH, then pip install -r requirements.txt.
Desktop: python generate.py --gui
CLI: python generate.py --story story.txt --output output/episode.mp4
Tests: python test_audio.py and python test_scene.py
GitHub Actions builds Windows EXE after tests pass. Download from the successful Actions run.
The prototype uses deterministic keyword matching, primitive figures and procedural placeholder backgrounds. It does not generate speech, detailed art, or understand arbitrary narratives reliably. FFmpeg must be installed separately for the current EXE. Dialogue timing is demonstrated in demo_episode.py. Generated output is silent unless audio is supplied to the montage API.
