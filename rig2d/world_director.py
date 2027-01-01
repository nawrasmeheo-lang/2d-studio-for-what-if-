"""Turn a generated world package into identity-locked animated scene manifests."""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from .story_plan import load_story_plan
from .story_adapter import plan_story


def direct_world_package(world_manifest_path: str | Path) -> dict:
    """Build scene manifests directly from stage-1 story plan + stage-2 world assets."""
    manifest_path = Path(world_manifest_path).expanduser().resolve()
    data = json.loads(manifest_path.read_text(encoding="utf-8"))
    if not isinstance(data, dict) or not isinstance(data.get("output_dir"), str):
        raise ValueError("invalid world_manifest.json")
    root = Path(data["output_dir"]).expanduser().resolve()
    if manifest_path.parent != root:
        raise ValueError("world manifest must remain in its generated output directory")
    plan_path = Path(data.get("story_plan", "")).expanduser().resolve()
    plan = load_story_plan(plan_path)

    roster_path = Path(data.get("character_roster", "")).expanduser().resolve()
    roster = json.loads(roster_path.read_text(encoding="utf-8"))
    if not isinstance(roster, dict) or not roster:
        raise ValueError("character roster is empty or invalid")
    expected = {item["name"] for item in plan["characters"]}
    if not expected.issubset(roster):
        raise ValueError("world roster is missing story characters: " +
                         ", ".join(sorted(expected-set(roster))))
    character_assets = {}
    for name in expected:
        entry = roster[name]
        asset = entry.get("asset") if isinstance(entry, dict) else entry
        if not isinstance(asset, str) or not asset:
            raise ValueError(f"character roster entry for {name} has no asset")
        target = (root / asset).resolve()
        if not target.is_relative_to(root) or not target.is_file():
            raise ValueError(f"character asset for {name} is missing or outside world package")
        character_assets[name] = entry
    default_character = character_assets[sorted(character_assets)[0]]
    default_asset = (default_character.get("asset")
                     if isinstance(default_character, dict) else default_character)

    environments = data.get("environments")
    if not isinstance(environments, dict) or not environments:
        raise ValueError("world package contains no environments")
    environment_manifests = {}
    for location, relative in environments.items():
        source = (root / relative).resolve()
        if not source.is_relative_to(root) or not source.is_file():
            raise ValueError(f"environment manifest for {location} is missing or unsafe")
        source_data = json.loads(source.read_text(encoding="utf-8"))
        if source_data.get("version") != 1:
            raise ValueError(f"unsupported environment manifest for {location}")
        layers = []
        for layer in source_data.get("layers", []):
            asset = (source.parent / layer["asset"]).resolve()
            if not asset.is_relative_to(root) or not asset.is_file():
                raise ValueError(f"environment layer for {location} is missing or unsafe")
            layers.append({**layer, "asset": asset.relative_to(root).as_posix()})
        if not layers:
            raise ValueError(f"environment {location} has no layers")
        props = []
        for prop in source_data.get("props", []):
            asset = (source.parent / prop["asset"]).resolve()
            if not asset.is_relative_to(root) or not asset.is_file():
                raise ValueError(f"prop asset for {location} is missing or unsafe")
            portable_prop = {**prop, "asset": asset.relative_to(root).as_posix()}
            states = prop.get("states", {})
            if isinstance(states, dict):
                portable_states = {}
                for state, relative_asset in states.items():
                    state_path = (source.parent / relative_asset).resolve()
                    if not state_path.is_relative_to(root) or not state_path.is_file():
                        raise ValueError(f"prop state asset for {location} is missing or unsafe")
                    portable_states[state] = state_path.relative_to(root).as_posix()
                portable_prop["states"] = portable_states
            props.append(portable_prop)
        portable = {
            "version": 1,
            "size": source_data["size"],
            "layers": layers,
            "props": props,
            "anchors": source_data.get("anchors", {}),
        }
        target = root / f"scene_environment_{location}.json"
        target.write_text(json.dumps(portable, ensure_ascii=False, indent=2) + "\n",
                          encoding="utf-8")
        environment_manifests[location] = target

    outputs = plan_story(
        plan["story"], environment_manifests, default_asset,
        output_dir=root, seconds_per_scene=4.0,
        character_assets=character_assets, planned_scenes=plan["scenes"],
    )
    result = {
        "world_manifest": str(manifest_path),
        "story_plan": str(plan_path),
        "scene_count": len(outputs),
        "scene_manifests": [str(path) for path in outputs],
        "character_identity_locks_preserved": True,
        "motion_actions": sorted({actor["action"] for scene in plan["scenes"]
                                  for actor in scene["characters"]}),
        "note": "Scene manifests are ready for produce_scene.py; MP4 rendering remains a separate export step.",
    }
    (root / "directed_scene_manifest.json").write_text(
        json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return result


def main():
    parser = argparse.ArgumentParser(description="Direct and animate a generated world package")
    parser.add_argument("world_manifest", help="world_manifest.json from character/world generation")
    args = parser.parse_args()
    print(json.dumps(direct_world_package(args.world_manifest),
                     ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
