# Environment Props Pro

Environment Props Pro upgrades the original prop generator into a reusable 2D world-building system inside Rig2D.

## What is generated

The AI planner selects scene-relevant objects from these categories:

- Weapons and tools: swords, shields, pickaxes, axes, hammers and workshop equipment.
- Furniture: tables, chairs, beds, cabinets, shelves and rugs.
- Kitchen: cookware, utensils, dishes, cups, food containers and ovens.
- Architecture: foundations, wall panels, corners, beams, doors, windows, roof sections and stairs.
- Materials and containers: timber, stone, bricks, crates, barrels and storage.
- Decoration and nature: lamps, signs, plants and small set dressing.

Every generated object is a standalone transparent PNG with stable ID, world position, world dimensions, depth, category, tags, interaction type and optional visual states. The environment manifest stores these definitions under its optional props array. Existing layer assets and old manifests remain supported.

## Generation workflow

1. Install the addon in addons/environment-props and restart Studio.
2. Choose **AI: Build a detailed environment pack**.
3. Select an environment.json manifest and describe the location and story activity.
4. Choose scene, building or complete mode.
5. In scene mode, optionally select a category filter. Choose a maximum object count and OpenAI or Gemini.
6. Generated props are saved under props/ and their typed definitions are written into environment.json.

Building mode requests modular building pieces and at least one validated blueprint. Complete mode combines scene dressing with construction planning. Each generated PNG is cached independently. A context/provider/options fingerprint enables safe resume. The environment manifest is only updated after all required assets and blueprints validate. Existing authored props are preserved; props owned by the previous addon run are replaced.

## Prop manifest shape

A prop entry has this structure:

```json
{
  "id": "iron-sword",
  "name": "Iron sword",
  "category": "weapons_tools",
  "asset": "props/iron-sword-a1b2c3d4e5.png",
  "position": [460, 252],
  "size": [128, 34],
  "depth": 1.5,
  "rotation": 0,
  "opacity": 1,
  "tags": ["weapon", "iron"],
  "interaction": "pickup",
  "collision": null,
  "attachment_points": {"right_hand": [0.8, 0.5]},
  "states": {"default": "props/iron-sword-a1b2c3d4e5.png"}
}
```

Position and size are world-space pixel units. Attachment points and collision rectangles are normalized local coordinates. State asset paths are relative to the environment manifest.

## Interaction timeline

Scene manifests may include a prop_events array. Supported actions are:

- move: interpolate to a world-space position.
- rotate and scale: interpolate transforms.
- pickup and attach: assign an attachment target identifier.
- drop and detach: release an attachment; drop also sets world position.
- open, close, activate, deactivate, break and repair: change the named visual state.
- set_state: select a declared state.
- show and hide: control visibility.
- use: record a timed use event without changing the visual state.

Example:

```json
{
  "prop_events": [
    {"start": 0.5, "end": 1.0, "prop_id": "iron-sword", "action": "pickup", "attachment": "hero.right_hand"},
    {"start": 1.2, "end": 1.8, "prop_id": "iron-sword", "action": "move", "position": [520, 240]},
    {"start": 2.0, "end": 2.0, "prop_id": "wooden-door", "action": "open"}
  ]
}
```

Events are sampled deterministically by scene time and rendered by the existing camera pipeline. Attachment targets are semantic identifiers in this release; automatic hand-bone IK and collision physics are not implemented yet.

## Inventory and crafting API

The rig2d.construction module exposes:

- Recipe(id, name, ingredients, output_id, output_quantity=1)
- Inventory(items=None), with add(), count() and atomic craft(recipe).

Crafting checks all ingredients before consuming any. An insufficient-material error leaves inventory unchanged.

## Modular building API

BlueprintPart describes one piece with prop_id, world position/size, depth, dependency IDs and material quantities. Blueprint groups parts with a grid size. ConstructionSession validates dependency order, snaps positions to the grid and consumes the required materials atomically when each part is placed.

The generated blueprints.json contains validated house/building plans. A simple cabin can have foundation parts, wall panels, door/window frames, roof pieces and stairs. A part cannot be placed twice or before its dependencies.

## Rendering

EnvironmentProp sprites are rendered independently by the existing camera-aware environment renderer. Camera translation, zoom, rotation, scale, opacity and depth are applied per object. Old environments with no props continue through the original rendering path.

## Requirements and limitations

- Configure OPENAI_API_KEY or GEMINI_API_KEY in the environment. Keys are never saved in addon files.
- The image provider must return PNG data with genuine transparent alpha. Opaque or fully transparent images are rejected.
- AI-generated visual identity across alternate states is not guaranteed; inspect generated assets before final production.
- Collision rectangles are metadata only; there is no physical collision simulation.
- Attachment points and pickup/drop events are timeline data; hand/prop IK and automatic actor-follow attachment are future work.
- Inventory and construction are deterministic core APIs. A full visual inventory UI, resource harvesting, placement gizmos and animated construction choreography are future enhancements.
- Addons execute as trusted in-process Python and are not sandboxed.

## Automatic story integration

The normal character/world generation workflow now also generates environment props for every story location by default. It uses the scene visual prompts and AI storyboard prop actions as context, then writes each location's props into that environment.json. Use the existing AI world-generation action; no separate manual prop-generation step is required for the default path.

The AI storyboard may return prop_events such as picking up an iron sword, moving a crate, opening a door or setting an object state. The story adapter resolves each prop name against the generated environment's prop IDs and writes validated timed events into each scene manifest. If a requested prop cannot be found, scene planning fails with a clear missing-prop error rather than silently dropping the action.

The CLI also supports:
- --no-props to skip automatic prop generation.
- --max-props-per-environment N to set the generated object limit.
- --prop-mode scene, building or complete to select scene dressing or construction-kit generation.

Scene-mode generation is the default: it adds useful props and creates a blueprint only when the planner judges one relevant. Building mode explicitly requires a validated modular blueprint; complete mode asks for both scene dressing and a building plan.

## Applying a building blueprint in Studio

The addon also contributes **Build house from blueprint**. Select the environment.json, the generated blueprints.json catalog and an inventory.json file, then choose a blueprint. The builder checks the material inventory, places parts in dependency order, snaps them to the blueprint grid, and adds each constructed part as a separate environment prop. Material counts are updated only when the complete manifest/inventory update succeeds.

Inventory file format:

```json
{
  "items": {
    "wood": 80,
    "stone": 40,
    "iron": 12
  }
}
```

The blueprint part references an existing generated prop asset (for example a wall panel or roof segment); construction creates a separately identified placed instance at the snapped position. Insufficient materials or invalid dependencies leave both files unchanged.
