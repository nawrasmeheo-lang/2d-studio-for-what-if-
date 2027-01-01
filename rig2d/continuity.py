"""Cross-shot identity, staging and prop-state continuity checks."""
import json
from pathlib import Path
from math import hypot, isfinite


def validate_story_continuity(manifest_paths, jump_warning=0.42):
    """Validate identity locks and report large normalized actor position jumps."""
    if not 0 <= jump_warning <= 2:
        raise ValueError("jump_warning must be between 0 and 2")
    identities = {}
    previous_positions = {}
    position_jumps = []
    shots = []
    prop_states = {}
    for path in manifest_paths:
        path = Path(path).resolve()
        data = json.loads(path.read_text(encoding="utf-8"))
        duration = float(data.get("duration", 0))
        if not isfinite(duration) or duration <= 0:
            raise ValueError("invalid shot duration in " + str(path))
        scene_env = (path.parent / data["environment"]).resolve()
        env_data = json.loads(scene_env.read_text(encoding="utf-8"))
        width, height = env_data["size"]
        for actor in data.get("actors", []):
            name = str(actor.get("character_name", actor.get("id", ""))).strip()
            asset = actor.get("asset")
            if not name or not isinstance(asset, str) or not asset:
                raise ValueError("actor continuity requires a name and asset")
            prior_asset = identities.get(name)
            if prior_asset is not None and prior_asset != asset:
                raise ValueError("character identity asset changed across shots: " + name)
            identities[name] = asset
            position = actor.get("position")
            if position is not None:
                if (not isinstance(position, list) or len(position) != 2
                        or any(not isinstance(v, (int, float)) or not isfinite(v) for v in position)):
                    raise ValueError("invalid actor position in " + str(path))
                normalized = (position[0]/width, position[1]/height)
                if name in previous_positions:
                    distance = hypot(normalized[0]-previous_positions[name][0],
                                     normalized[1]-previous_positions[name][1])
                    if distance > jump_warning:
                        position_jumps.append({
                            "character": name, "shot": path.name,
                            "normalized_distance": round(distance, 4),
                        })
                previous_positions[name] = normalized
        for event in data.get("prop_events", []):
            prop_id = event.get("prop_id")
            action = event.get("action")
            if not prop_id:
                continue
            if action == "set_state":
                prop_states[prop_id] = event.get("state")
            elif action in ("open", "close", "activate", "deactivate", "break", "repair"):
                prop_states[prop_id] = {
                    "open": "open", "close": "closed", "activate": "active",
                    "deactivate": "inactive", "break": "broken", "repair": "default",
                }[action]
        shots.append(path.name)
    return {
        "valid": True, "shot_count": len(shots),
        "character_count": len(identities),
        "identity_assets": identities,
        "position_jumps": position_jumps,
        "final_prop_states": prop_states,
        "warnings": [f"{item['character']} moves abruptly before {item['shot']}"
                     for item in position_jumps],
    }


def write_continuity_report(manifest_paths, output_path):
    report = validate_story_continuity(manifest_paths)
    target = Path(output_path)
    target.parent.mkdir(parents=True, exist_ok=True)
    temporary = target.with_name(target.name + ".tmp")
    temporary.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n",
                         encoding="utf-8")
    temporary.replace(target)
    return report
