# Built-in addon pipeline

Use AnimationSession for keyed animation and weighted skinning.
Use MeshSceneSession for sequential scene frames with persistent players.

```python
from rig2d.addon_session import AnimationSession
with AnimationSession(native_mesh=False) as session:
    points = session.frame(rig, skin, clip, time)
    print(session.report())
```

```python
from rig2d.scene_bridge import MeshSceneSession
session = MeshSceneSession(scene, registry)
for index in range(120):
    frame = session.frame(index / 24)
    # consume frame
```

Python is the default. native_mesh=True requests the optional ash_native extension.
Only missing ash_native falls back; incompatible or broken extensions raise.
Physics services expose secondary simulation primitives; AnimationSession.frame does not apply them automatically.
The existing PerformancePlayer owns stateful physics and scene rendering.
Legacy render_mesh_scene remains available for one-shot rendering.

Run verification from the repository root:
```bash
python -m unittest discover -s tests
python -m pip install maturin
python -m pip install ./native_core
python -m unittest discover -s tests -p 'test_native_backend.py'
```
Run the parity and timing probe with `python -m rig2d.addon_verify`.
Use `session.render_frame(character, clip, time, size)` to rasterize addon-deformed textures.
Compare Python and native output before enabling native acceleration in production.


## Lifecycle guarantees

- Built-in service contracts must publish exactly their declared capabilities.
- A capability version has one provider at a time; alternate providers require explicit replacement outside this API.
- Startup failure revokes partially published services and rolls back newly started dependencies.
- Session shutdown uses reverse dependency order.
- Addons are trusted in-process Python code, not sandboxed third-party packages.
- Physics services remain separate from the stateless keyed rendering session; use PerformancePlayer for stateful secondary motion.
- These guarantees require the contract test suite to pass on the actual target environment.
