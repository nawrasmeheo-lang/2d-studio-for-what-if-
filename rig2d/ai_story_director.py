"""LLM-backed long-form storyboard director with strict shot validation."""
from __future__ import annotations

import math

from scene_engine import plan_scene
from .ai_text import generate_json

_ALLOWED_PLACES = {"throne", "forest", "city", "dark"}
_ALLOWED_ACTIONS = {"idle", "run", "walk", "jump", "attack", "hurt", "sit", "fall", "get_up", "dodge", "block", "talk", "point", "celebrate", "cry", "sneak", "land", "wave", "look_around"}
_ALLOWED_EXPRESSIONS = {"neutral", "happy", "sad", "angry", "surprised", "scared"}
_ALLOWED_PROP_ACTIONS = {"move", "rotate", "scale", "set_state", "show", "hide", "attach", "detach", "pickup", "drop", "use", "open", "close", "activate", "deactivate", "break", "repair"}
MAX_SHOTS_PER_REQUEST = 20


def direct_story_with_ai(story: str, seconds: float = 4.0, *, provider: str | None = None,
                         target_shots: int | None = None):
    """Turn a story into a continuous sequence of validated shots.

    Long episodes are requested in small batches to avoid one enormous model response.
    The previous batch is summarized into continuity notes for the next request.
    """
    if not isinstance(story, str) or not story.strip():
        raise ValueError("Story is empty")
    if seconds <= 0:
        raise ValueError("seconds must be positive")
    if target_shots is not None and (not isinstance(target_shots, int) or target_shots < 1):
        raise ValueError("target_shots must be a positive integer")
    total = target_shots or 1
    batch_size = min(total, MAX_SHOTS_PER_REQUEST)
    scenes = []
    continuity = "This is the beginning of the story; establish the world and characters."
    for offset in range(0, total, batch_size):
        count = min(batch_size, total - offset)
        first = offset + 1
        last = offset + count
        prompt = f"""You are a professional 2D animation feature-film storyboard director.
Create exactly {count} consecutive shots, numbered conceptually {first} through {last},
for a larger story. Each shot is one distinct visual beat, not a repeated still.
Maintain cause-and-effect, character motivation, escalating stakes, emotional variety,
and continuity. Use establishing shots, reactions, movement, discoveries, conflict,
and transitions as appropriate. Do not resolve the entire story early. Include all
important named characters from the story; scenes may contain 1 to 8 characters.
Keep each character name stable across shots and give each a distinct action, expression,
position, and optional speech lines. Do not put every character in every shot.

Return a JSON object with one key "scenes", an array containing EXACTLY {count} shots.
Each shot must contain background (throne, forest, city, dark), mood
(calm, tense, impact, dark), and actors (array with 1 to 8 distinct named characters).
Each actor: name (stable character name), action (idle/run/walk/jump/attack/hurt/sit/fall/get_up/dodge/block/talk/point/celebrate/cry/sneak/land/wave/look_around),
expression (neutral/happy/sad/angry/surprised/scared), start=[x,y], end=[x,y]
with normalized coordinates 0..1, speech=[] or [start,end,level] arrays,
and dialogue=[] or objects with text, start, and end keys. Dialogue text must be natural spoken lines;\nEach shot may also include prop_events=[] or a list of objects with prop_name, action, start, end, and optional position, rotation, scale, state, attachment. Describe only story-relevant prop actions (pick up a named tool, open a door, place a building part). prop_name must be a clear common object name. position is normalized [x,y] in 0..1. For pickup/attach include attachment such as hero.right_hand; for move/drop include position; for rotate include rotation; for scale include scale; for set_state include state.
start/end must be within 0..{seconds}. Speech levels must be within 0..1.

CONTINUITY FROM PREVIOUS SHOTS:
{continuity}

FULL STORY (do not contradict it):
{story}

Output JSON only. No markdown or commentary."""
        result = generate_json(prompt, provider=provider)
        shots = result.get("scenes")
        if not isinstance(shots, list) or len(shots) != count:
            actual = len(shots) if isinstance(shots, list) else "invalid"
            raise ValueError(f"AI director batch {first}-{last} must contain exactly {count} shots; received {actual}")
        batch_summaries = []
        for local_index, shot in enumerate(shots):
            index = first + local_index
            if not isinstance(shot, dict):
                raise ValueError(f"AI shot {index} must be an object")
            background = shot.get("background")
            mood = shot.get("mood", "calm")
            actors = shot.get("actors")
            if background not in _ALLOWED_PLACES or mood not in {"calm", "tense", "impact", "dark"}:
                raise ValueError(f"AI shot {index} has an unsupported background or mood")
            if not isinstance(actors, list) or not 1 <= len(actors) <= 8:
                raise ValueError(f"AI shot {index} must contain between 1 and 8 actors")
            safe_actors = []
            seen_names = set()
            for actor in actors:
                if not isinstance(actor, dict):
                    raise ValueError(f"AI actor in shot {index} must be an object")
                name = actor.get("name", "hero")
                if not isinstance(name, str) or not name.strip() or len(name) > 48:
                    raise ValueError(f"AI actor in shot {index} needs a stable character name")
                name = name.strip()
                if name.casefold() in seen_names:
                    raise ValueError(f"AI shot {index} contains duplicate character names")
                seen_names.add(name.casefold())
                action = actor.get("action", "idle")
                expression = actor.get("expression", "neutral")
                if action not in _ALLOWED_ACTIONS or expression not in _ALLOWED_EXPRESSIONS:
                    raise ValueError(f"AI actor {name} in shot {index} contains an unsupported action or expression")
                start, end = actor.get("start", [0.5, 0.8]), actor.get("end", [0.5, 0.8])
                for point in (start, end):
                    if (not isinstance(point, list) or len(point) != 2 or
                        any(not isinstance(v, (int, float)) or not 0 <= v <= 1 for v in point)):
                        raise ValueError(f"AI actor {name} positions in shot {index} must be normalized [x,y] pairs")
                speech = actor.get("speech", [])
                if not isinstance(speech, list):
                    raise ValueError(f"AI speech for {name} in shot {index} must be an array")
                for line in speech:
                    if (not isinstance(line, list) or len(line) != 3 or
                        any(not isinstance(v, (int, float)) for v in line) or
                        not 0 <= line[0] <= line[1] <= seconds or not 0 <= line[2] <= 1):
                        raise ValueError(f"AI speech timing for {name} in shot {index} is invalid")
                dialogue = actor.get("dialogue", [])
                if not isinstance(dialogue, list):
                    raise ValueError(f"AI dialogue for {name} in shot {index} must be an array")
                safe_dialogue = []
                for line in dialogue:
                    if (not isinstance(line, dict) or not isinstance(line.get("text"), str)
                        or not line["text"].strip() or len(line["text"]) > 500
                        or not isinstance(line.get("start"), (int, float))
                        or not isinstance(line.get("end"), (int, float))
                        or not 0 <= line["start"] <= line["end"] <= seconds):
                        raise ValueError(f"AI dialogue timing for {name} in shot {index} is invalid")
                    safe_dialogue.append({"text": line["text"].strip(),
                                          "start": float(line["start"]), "end": float(line["end"])})
                safe_actors.append({"name": name, "action": action, "expression": expression,
                                    "start": tuple(start), "end": tuple(end),
                                    "speech": speech, "dialogue": safe_dialogue})
            raw_prop_events = shot.get("prop_events", [])
            if not isinstance(raw_prop_events, list) or len(raw_prop_events) > 24:
                raise ValueError(f"AI prop events in shot {index} must be an array of at most 24 items")
            safe_prop_events = []
            for event in raw_prop_events:
                if not isinstance(event, dict):
                    raise ValueError(f"AI prop event in shot {index} must be an object")
                prop_name, prop_action = event.get("prop_name"), event.get("action")
                start, end = event.get("start"), event.get("end")
                if not isinstance(prop_name, str) or not prop_name.strip() or len(prop_name) > 64:
                    raise ValueError(f"AI prop event in shot {index} needs a prop_name")
                if prop_action not in _ALLOWED_PROP_ACTIONS:
                    raise ValueError(f"AI prop event in shot {index} has an unsupported action")
                if (not isinstance(start, (int, float)) or isinstance(start, bool)
                    or not isinstance(end, (int, float)) or isinstance(end, bool)
                    or not 0 <= start <= end <= seconds):
                    raise ValueError(f"AI prop event timing in shot {index} is invalid")
                safe_event = {"prop_name": prop_name.strip(), "action": prop_action,
                              "start": float(start), "end": float(end)}
                position = event.get("position")
                if position is not None:
                    if (not isinstance(position, list) or len(position) != 2
                        or any(not isinstance(v, (int, float)) or isinstance(v, bool) or not 0 <= v <= 1 for v in position)):
                        raise ValueError(f"AI prop event position in shot {index} must be normalized")
                    safe_event["position"] = [float(position[0]), float(position[1])]
                for field in ("rotation", "scale"):
                    if field in event:
                        value = event[field]
                        if not isinstance(value, (int, float)) or isinstance(value, bool) or not math.isfinite(value) or (field == "scale" and value <= 0):
                            raise ValueError(f"AI prop event {field} in shot {index} is invalid")
                        safe_event[field] = float(value)
                for field in ("state", "attachment"):
                    if field in event:
                        value = event[field]
                        if not isinstance(value, str) or not value.strip():
                            raise ValueError(f"AI prop event {field} in shot {index} is invalid")
                        safe_event[field] = value.strip()
                required = {"move": "position", "drop": "position", "rotate": "rotation",
                            "scale": "scale", "set_state": "state",
                            "pickup": "attachment", "attach": "attachment"}
                if prop_action in required and required[prop_action] not in safe_event:
                    raise ValueError(f"AI prop event {prop_action} in shot {index} is missing {required[prop_action]}")
                safe_prop_events.append(safe_event)
            planned = plan_scene(background, seconds, safe_actors, mood)
            planned["prop_events"] = safe_prop_events
            scenes.append(planned)
            batch_summaries.append(f"shot {index}: {background}, {mood}, " +
                                   ", ".join(a["name"] + ":" + a["action"] + "/" + a["expression"] for a in safe_actors))
        continuity = "Already established; continue after these events without restarting:\\n" + "\\n".join(batch_summaries[-8:])
    return scenes
