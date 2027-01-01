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
    _validate_render_engine(engine)
    return engine


def _validate_render_engine(engine):
    if not callable(getattr(engine, "render_primitives", None)):
        raise AddonError("render engine must provide render_primitives()")
    if not callable(getattr(engine, "report", None)):
        raise AddonError("render engine must provide report()")


class RenderEngineManager:
    """Single render-engine selection point for the Studio host.

    The Pro Renderer is discovered through the same contribution registry as
    third-party engines. The builtin factory remains the safe fallback when a
    selected addon is missing or its factory cannot be constructed.
    """

    def __init__(self, registry, fallback_factory, selected_id=None):
        if not callable(fallback_factory):
            raise AddonError("fallback render engine factory must be callable")
        self.registry = registry
        self.fallback_factory = fallback_factory
        self.selected_id = selected_id
        self._engine = None
        self._active_id = None
        self._last_error = None

    def available(self):
        """Return stable (id, title, owner) tuples for render engine choices."""
        return tuple(
            (item.id, item.contribution.title, item.owner)
            for item in self.registry.snapshot("render.engine")
        )

    def select(self, contribution_id=None):
        """Select an addon engine, or None for the builtin renderer."""
        if contribution_id is not None and not any(
            item.id == contribution_id for item in self.registry.snapshot("render.engine")
        ):
            raise AddonError(f"unknown render engine: {contribution_id}")
        self.selected_id = contribution_id
        self._engine = None
        self._active_id = None
        self._last_error = None
        return self.current()

    def current(self):
        """Return the selected engine, falling back if addon startup fails."""
        if self._engine is not None:
            return self._engine
        try:
            self._engine = create_engine(
                self.registry, self.selected_id, self.fallback_factory
            )
            self._active_id = self.selected_id
        except Exception as exc:
            self._last_error = str(exc)
            self._engine = self.fallback_factory()
            _validate_render_engine(self._engine)
            self._active_id = None
        return self._engine

    @property
    def active_id(self):
        """The active addon id, or None when using the builtin fallback."""
        self.current()
        return self._active_id

    @property
    def last_error(self):
        self.current()
        return self._last_error

    def render_primitives(self, viewport, commands):
        """Render using the selected engine; recover to builtin on addon errors."""
        engine = self.current()
        try:
            return engine.render_primitives(viewport, commands)
        except Exception as exc:
            if self._active_id is None:
                raise
            self._last_error = str(exc)
            fallback = self.fallback_factory()
            _validate_render_engine(fallback)
            self._engine = fallback
            self._active_id = None
            return fallback.render_primitives(viewport, commands)

    def report(self):
        return self.current().report()


def invoke_action(item, host):
    """Invoke a registered command/tool against the host editor instance."""
    if item.kind not in ("ui.command", "tool"):
        raise AddonError("contribution is not an executable action")
    return item.contribution.factory(host)
