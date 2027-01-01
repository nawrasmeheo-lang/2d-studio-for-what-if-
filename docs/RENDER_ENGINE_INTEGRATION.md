# Render engine integration

What If Studio routes renderer selection through `rig2d.render_manager.RenderEngineManager`.
The manager reads `render.engine` contributions from the addon registry, so the
first-party `pro-render` addon and third-party render addons use the same contract.

## Host wiring

Create the manager after addon activation, passing the existing built-in renderer
factory as the fallback:

```python
from rig2d.render_manager import RenderEngineManager

render_manager = RenderEngineManager(
    addon_contributions,
    fallback_factory=BuiltInRenderEngine,
    selected_id="pro-render.engine",
)
```

Use `render_manager.available()` to populate the renderer selector,
`select(engine_id)` when the user changes it, and
`render_primitives(viewport, commands)` / `report()` for rendering.
Pass `None` to `select()` to choose the built-in renderer.

If a selected addon is missing, fails to construct, or raises while rendering,
the manager switches to the built-in renderer. Addons execute in-process and
are not sandboxed; install only code you trust.

Run the focused tests with:

```bash
python -m unittest tests.test_render_manager
```
