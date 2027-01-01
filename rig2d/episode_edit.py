"""Episode edit planning and deterministic pre-export quality checks."""
import json
from pathlib import Path
from math import isfinite


def _safe_asset(root, relative):
    if not isinstance(relative, str) or not relative:
        raise ValueError("asset reference is required")
    root = root.resolve()
    target = (root / relative).resolve()
    if not target.is_relative_to(root):
        raise ValueError("asset path escapes episode root")
    return target


def preflight_episode(manifest_paths):
    """Check scene manifests and referenced files before expensive rendering."""
    errors, warnings, shots = [], [], []
    for path in manifest_paths:
        path = Path(path).resolve()
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
            duration = float(data.get("duration", 0))
            if not isfinite(duration) or duration <= 0:
                raise ValueError("duration must be positive")
            env_path = _safe_asset(path.parent, data.get("environment"))
            if not env_path.is_file():
                raise ValueError("environment manifest is missing")
            env = json.loads(env_path.read_text(encoding="utf-8"))
            for layer in env.get("layers", []):
                if not _safe_asset(env_path.parent, layer.get("asset")).is_file():
                    raise ValueError("missing environment layer: " + str(layer.get("asset")))
            prop_ids = {item.get("id") for item in env.get("props", [])}
            for prop in env.get("props", []):
                if not _safe_asset(env_path.parent, prop.get("asset")).is_file():
                    raise ValueError("missing prop asset: " + str(prop.get("asset")))
            for actor in data.get("actors", []):
                if not _safe_asset(env_path.parent, actor.get("asset")).is_file():
                    raise ValueError("missing actor asset: " + str(actor.get("asset")))
                if actor.get("anchor") not in env.get("anchors", {}):
                    raise ValueError("actor references missing environment anchor")
                for key in ("motion", "face_events", "phonemes", "ik_events"):
                    for event in actor.get(key, []):
                        if not 0 <= float(event["start"]) < float(event["end"]) <= duration:
                            raise ValueError(key + " event outside shot duration")
                for event in actor.get("ik_events", []):
                    if event.get("space", "rig") not in ("rig", "world"):
                        raise ValueError("invalid IK target space")
                    if len(event.get("target", [])) != 2:
                        raise ValueError("IK event target must be 2D")
                for name, spec in actor.get("attachment_points", {}).items():
                    if not isinstance(name, str) or not isinstance(spec, dict) or not spec.get("bone"):
                        raise ValueError("invalid actor attachment point")
                for cue in actor.get("phonemes", []):
                    if cue.get("shape") not in {"SIL","AA","AE","AH","AO","AW","AY","B","CH","D","DH","EH","ER","EY","F","G","HH","IH","IY","JH","K","L","M","N","NG","OW","OY","P","R","S","SH","T","TH","UH","UW","V","W","Y","Z","ZH"}:
                        raise ValueError("unknown phoneme/viseme shape")
            available_attachments = {
                str(actor.get("character_name", actor.get("id", ""))).casefold() + "." + name.casefold()
                for actor in data.get("actors", [])
                for name in actor.get("attachment_points", {})
            }
            for event in data.get("prop_events", []):
                if event.get("prop_id") not in prop_ids:
                    raise ValueError("prop event references missing prop")
                if not 0 <= float(event["start"]) <= float(event["end"]) <= duration:
                    raise ValueError("prop event outside shot duration")
                if (event.get("action") in ("pickup", "attach")
                        and isinstance(event.get("attachment"), str)
                        and event["attachment"].casefold() not in available_attachments):
                    raise ValueError("prop attachment has no matching actor socket: " + event["attachment"])
            camera = data.get("camera", [])
            if any(float(a["time"]) >= float(b["time"]) for a, b in zip(camera, camera[1:])):
                raise ValueError("camera keys must be strictly ordered")
            if any(float(key["time"]) > duration for key in camera):
                raise ValueError("camera key outside shot duration")
            shots.append({"path": path, "data": data, "duration": duration,
                          "environment": env_path, "place": data.get("metadata", {}).get("place", "")})
        except (OSError, ValueError, TypeError, KeyError, json.JSONDecodeError) as exc:
            errors.append({"shot": path.name, "error": str(exc)})
    return {"ok": not errors, "shot_count": len(shots), "errors": errors,
            "warnings": warnings, "shots": shots}


def build_episode_edit(manifest_paths, transition_seconds=0.16):
    """Create a story-aware edit map; cuts never split a dialogue line."""
    if not isfinite(transition_seconds) or not 0 <= transition_seconds <= 1:
        raise ValueError("transition_seconds must be between zero and one")
    preflight = preflight_episode(manifest_paths)
    if not preflight["ok"]:
        raise ValueError("episode preflight failed: " +
                         "; ".join(item["shot"] + ": " + item["error"]
                                   for item in preflight["errors"]))
    timeline, dialogue, offset = [], [], 0.0
    shots = preflight["shots"]
    for index, shot in enumerate(shots):
        data, duration = shot["data"], shot["duration"]
        mood = str(data.get("metadata", {}).get("mood", "calm")).lower()
        shot_type = str(data.get("metadata", {}).get("shot_type", "wide")).lower()
        if index == 0 or mood in ("impact", "action", "tense") or shot_type == "action":
            transition = {"type": "cut", "duration": 0.0}
        elif shot["place"] != shots[index-1]["place"]:
            transition = {"type": "dip_to_black", "duration": min(0.28, transition_seconds*1.5)}
        else:
            transition = {"type": "crossfade", "duration": transition_seconds}
        overlap = min(float(transition["duration"]), max(0.0, duration-0.01),
                      max(0.0, offset-0.01)) if index else 0.0
        episode_in = max(0.0, offset-overlap)
        episode_out = episode_in + duration
        timeline.append({
            "shot": shot["path"].name, "source_in": 0.0, "source_out": duration,
            "episode_in": round(episode_in, 4), "episode_out": round(episode_out, 4),
            "transition_in": transition,
            "pacing": "fast" if mood in ("impact", "action", "tense") else "measured",
        })
        for speaker in data.get("metadata", {}).get("dialogue", []):
            name = speaker.get("character", "")
            for line in speaker.get("lines", []):
                start, end = float(line["start"]), float(line["end"])
                if not 0 <= start < end <= duration:
                    raise ValueError("dialogue line outside shot duration")
                dialogue.append({"character": name, "text": line["text"],
                                 "start": round(episode_in+start, 4),
                                 "end": round(episode_in+end, 4)})
        offset = episode_out
    return {
        "version": 1, "duration": round(offset, 4),
        "shot_count": len(timeline), "timeline": timeline,
        "dialogue_cues": dialogue, "preflight": {
            "ok": preflight["ok"], "warnings": preflight["warnings"],
        },
    }


def write_episode_edit(manifest_paths, output_path, transition_seconds=0.16):
    plan = build_episode_edit(manifest_paths, transition_seconds)
    target = Path(output_path)
    target.parent.mkdir(parents=True, exist_ok=True)
    temporary = target.with_name(target.name + ".tmp")
    temporary.write_text(json.dumps(plan, ensure_ascii=False, indent=2) + "\n",
                         encoding="utf-8")
    temporary.replace(target)
    return plan
