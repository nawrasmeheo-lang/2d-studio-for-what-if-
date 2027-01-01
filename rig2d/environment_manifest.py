"""Load portable environment manifests with safe relative asset references."""
import json
from pathlib import Path

from .environment import Environment, EnvironmentProp, Layer


def _safe_asset(root, value):
    if not isinstance(value, str) or not value:
        raise ValueError("asset path required")
    target = (root / value).resolve()
    if not target.is_relative_to(root):
        raise ValueError("asset escapes root")
    return value


def load_environment(path):
    path = Path(path).resolve()
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict) or data.get("version") != 1:
        raise ValueError("unsupported environment version")
    root = path.parent.resolve()
    layers = []
    for item in data["layers"]:
        asset = _safe_asset(root, item["asset"])
        layers.append(Layer(asset, item.get("depth", 1.),
                            tuple(item.get("offset", (0, 0))), item.get("opacity", 1.)))
    props = []
    for item in data.get("props", []):
        asset = _safe_asset(root, item["asset"])
        states = {name: _safe_asset(root, state_asset)
                  for name, state_asset in item.get("states", {}).items()}
        props.append(EnvironmentProp(
            id=item["id"], name=item["name"], category=item["category"], asset=asset,
            position=tuple(item["position"]), size=tuple(item["size"]),
            depth=item.get("depth", 1.0), rotation=item.get("rotation", 0.0),
            opacity=item.get("opacity", 1.0), tags=tuple(item.get("tags", ())),
            interaction=item.get("interaction", "none"), collision=item.get("collision"),
            attachment_points=item.get("attachment_points", {}), states=states,
        ))
    return Environment(tuple(data["size"]), tuple(layers),
                       {name: tuple(point) for name, point in data.get("anchors", {}).items()},
                       tuple(props))
