"""Host-side helpers for resolving addon engines and invoking actions."""
from .addons import AddonError


def _validate_render_engine(engine):
    if not callable(getattr(engine, "render_primitives", None)):
        raise AddonError("render engine must provide render_primitives()")
    if not callable(getattr(engine, "report", None)):
        raise AddonError("render engine must provide report()")


def create_engine(registry, contribution_id, fallback):
    """Create a render engine by contribution id, or use the builtin fallback."""
    matches = [
        item for item in registry.snapshot("render.engine")
        if item.id == contribution_id
    ] if contribution_id else []
    engine = matches[0].contribution.factory() if matches else fallback()
    _validate_render_engine(engine)
    return engine


class RenderEngineManager:
    """Unified selection point for built-in, Pro, and third-party renderers."""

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
        """Return stable (id, title, owner) tuples for available addon engines."""
        return tuple(
            (item.id, item.contribution.title, item.owner)
            for item in self.registry.snapshot("render.engine")
        )

    def select(self, contribution_id=None):
        """Select an addon engine, or None for the built-in renderer."""
        if contribution_id is not None and not any(
            item.id == contribution_id
            for item in self.registry.snapshot("render.engine")
        ):
            raise AddonError(f"unknown render engine: {contribution_id}")
        self.selected_id = contribution_id
        self._engine = None
        self._active_id = None
        self._last_error = None
        return self.current()

    def current(self):
        """Return selected engine; failed addon creation falls back to built-in."""
        if self._engine is not None:
            return self._engine
        matches = [
            item for item in self.registry.snapshot("render.engine")
            if item.id == self.selected_id
        ] if self.selected_id else []
        if not matches:
            if self.selected_id:
                self._last_error = f"render engine is no longer available: {self.selected_id}"
            self._engine = self.fallback_factory()
            _validate_render_engine(self._engine)
            self._active_id = None
            return self._engine
        try:
            self._engine = matches[0].contribution.factory()
            _validate_render_engine(self._engine)
            self._active_id = self.selected_id
        except Exception as exc:
            self._last_error = str(exc)
            self._engine = self.fallback_factory()
            _validate_render_engine(self._engine)
            self._active_id = None
        return self._engine

    @property
    def active_id(self):
        self.current()
        return self._active_id

    @property
    def last_error(self):
        self.current()
        return self._last_error

    def render_primitives(self, viewport, commands):
        """Render with selected engine and recover to built-in on addon failure."""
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

    def export_scene(self, session, output, duration, fps, camera_at, viewport,
                     plan_at=None, dialogue=(), music=None, quality=2, safe=True,
                     effects=(), music_volume=.16, duck_music=True):
        """Export a scene through the selected addon, falling back on failure.

        Third-party render engines may implement export_mp4 with the same
        signature as SpecializedRenderEngine. Engines without that optional
        method use the host's standard streaming exporter.
        """
        from .video_export import export_session_mp4

        engine = self.current()

        def export(target):
            method = getattr(target, "export_mp4", None)
            if callable(method):
                return method(session, output, duration, fps, camera_at, viewport,
                              plan_at, dialogue, music)
            return export_session_mp4(
                session, output, duration, fps, camera_at, viewport, plan_at,
                dialogue, music, quality, safe, effects, music_volume, duck_music,
            )

        try:
            return export(engine)
        except Exception as exc:
            if self._active_id is None:
                raise
            self._last_error = str(exc)
            fallback = self.fallback_factory()
            _validate_render_engine(fallback)
            self._engine = fallback
            self._active_id = None
            return export(fallback)

    def report(self):
        return self.current().report()


def invoke_action(item, host):
    """Invoke a registered command/tool against the host editor instance."""
    if item.kind not in ("ui.command", "tool"):
        raise AddonError("contribution is not an executable action")
    return item.contribution.factory(host)
