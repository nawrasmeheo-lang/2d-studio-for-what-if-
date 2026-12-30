# Rig2D automatic character format

The character loader uses native Python/Pillow code. No external game engine is required.

## Manifest

```json
{
  "version": 1,
  "bones": [
    {"name":"root","rest":{"x":32,"y":32}},
    {"name":"arm","parent":"root","rest":{"x":24,"y":0,"rotation":0}}
  ],
  "parts": [
    {"name":"body","texture":"body.png","step":6,"threshold":8,"max_weights":4,"z":0}
  ]
}
```

Coordinates are in source texture pixels. Bone rotations are radians. Pose transforms are absolute local transforms, not deltas. Each texture must share the same character-space coordinate system.

```python
from rig2d.character import load_character
from rig2d.core import Transform
character = load_character("character.json")
image = character.render({"root": Transform(32,32)}, (128,128), quality=2)
image.save("preview.png")
```

## Current limits

- Grid meshing approximates alpha contours; it does not trace exact silhouettes.
- Distance-based weights are geometric, not semantic. Separate overlapping parts for best results.
- The legacy scene renderer does not yet invoke this character loader.
- Real character art and visual regression tests are still required.
- Texture paths must stay inside the manifest directory.
- Full integration tests: `python -m unittest discover -s tests`.
