"""Host-side helpers for resolving addon engines and invoking actions."""
from .addons import AddonError


def create_engine(registry, contribution_id, fallback):
    """Create a render engine by contribution id, or use the builtin fallback."""
    if not contribution_id:
        engine = fallback()
    else:
        matches = [
            item for item in registry.snapshot("render.engine")
            if item.id == contribution_id
        ]
        if not matches:
            engine = fallback()
        else:
            engine = matches[0].contribution.factory()
    if not callable(getattr(engine, "render_primitives", None)):
        raise AddonError("render engine must provide render_primitives()")
    if not callable(getattr(engine, "report", None)):
        raise AddonError("render engine must provide report()")
    return engine


def invoke_action(item, host):
    """Invoke a registered command/tool against the host editor instance."""
    if item.kind not in ("ui.command", "tool"):
        raise AddonError("contribution is not an executable action")
    return item.contribution.factory(host)
