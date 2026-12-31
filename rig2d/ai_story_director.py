"""LLM-backed story director with strict validation and deterministic fallback boundary."""
from __future__ import annotations

from scene_engine import plan_scene
from .ai_text import generate_json

_ALLOWED_PLACES = {"throne", "forest", "city", "dark"}
_ALLOWED_ACTIONS = {"idle", "run", "walk", "jump", "attack", "hurt", "sit"}
_ALLOWED_EXPRESSIONS = {"neutral", "happy", "sad", "angry", "surprised", "scared"}


def direct_story_with_ai(story: str, seconds: float = 4.0, *, provider: str | None = None):
    """Turn a story into scene_engine-compatible scenes using OpenAI or Gemini."""
    if not isinstance(story, str) or not story.strip():
        raise ValueError("Story is empty")
    if seconds <= 0:
        raise ValueError("seconds must be positive")
    prompt = f"""You are a professional 2D animation storyboard director.
Convert the story below into a JSON object with one key "scenes", an array of shots.
Each shot must contain: background (one of throne, forest, city, dark), mood
(one of calm, tense, impact, dark), and actors (array with exactly one hero actor).
Each actor: name="hero", action (idle/run/walk/jump/attack/hurt/sit),
expression (neutral/happy/sad/angry/surprised/scared), start=[x,y], end=[x,y]
with normalized coordinates 0..1, and speech=[] or an array of [start,end,level]
where times are within 0..{seconds} and level is 0..1.
Make a distinct shot for each meaningful beat, preserve story order, infer camera-
friendly movement and facial emotion. Output JSON only.
STORY:
{story}"""
    result = generate_json(prompt, provider=provider)
    shots = result.get("scenes")
    if not isinstance(shots, list) or not shots:
        raise ValueError("AI director response must contain a non-empty scenes array")
    scenes = []
    for index, shot in enumerate(shots):
        if not isinstance(shot, dict):
            raise ValueError(f"AI shot {index + 1} must be an object")
        background = shot.get("background")
        mood = shot.get("mood", "calm")
        actors = shot.get("actors")
        if background not in _ALLOWED_PLACES or mood not in {"calm", "tense", "impact", "dark"}:
            raise ValueError(f"AI shot {index + 1} has an unsupported background or mood")
        if not isinstance(actors, list) or not actors:
            raise ValueError(f"AI shot {index + 1} must contain actors")
        safe_actors = []
        for actor in actors:
            if not isinstance(actor, dict):
                raise ValueError("AI actor must be an object")
            action = actor.get("action", "idle")
            expression = actor.get("expression", "neutral")
            if action not in _ALLOWED_ACTIONS or expression not in _ALLOWED_EXPRESSIONS:
                raise ValueError("AI actor contains an unsupported action or expression")
            start, end = actor.get("start", [0.5, 0.8]), actor.get("end", [0.5, 0.8])
            for point in (start, end):
                if (not isinstance(point, list) or len(point) != 2 or
                    any(not isinstance(v, (int, float)) or not 0 <= v <= 1 for v in point)):
                    raise ValueError("AI actor positions must be normalized [x,y] pairs")
            speech = actor.get("speech", [])
            if not isinstance(speech, list):
                raise ValueError("AI actor speech must be an array")
            safe_actors.append({"name": "hero", "action": action, "expression": expression,
                                "start": tuple(start), "end": tuple(end), "speech": speech})
        scenes.append(plan_scene(background, seconds, safe_actors, mood))
    return scenes
