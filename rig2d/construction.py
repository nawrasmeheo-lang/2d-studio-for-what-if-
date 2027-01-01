"""Deterministic inventory, crafting and modular construction primitives."""
from dataclasses import dataclass, field
from math import isfinite


def _quantity(value, label):
    if type(value) is not int or value <= 0:
        raise ValueError(label + " must be a positive integer")
    return value


def _materials(value):
    if not isinstance(value, dict):
        raise ValueError("materials must be an object")
    result = {}
    for name, quantity in value.items():
        if not isinstance(name, str) or not name.strip():
            raise ValueError("material names must be non-empty strings")
        result[name] = _quantity(quantity, "material quantity")
    return result


def _point(value, label):
    if not isinstance(value, (tuple, list)) or len(value) != 2:
        raise ValueError("invalid " + label)
    if any(isinstance(v, bool) or not isinstance(v, (int, float)) or not isfinite(v) for v in value):
        raise ValueError("invalid " + label)
    return tuple(float(v) for v in value)


@dataclass(frozen=True)
class Recipe:
    id: str
    name: str
    ingredients: dict
    output_id: str
    output_quantity: int = 1

    def __post_init__(self):
        if not all(isinstance(v, str) and v.strip() for v in (self.id, self.name, self.output_id)):
            raise ValueError("recipe id, name and output are required")
        object.__setattr__(self, "ingredients", _materials(self.ingredients))
        _quantity(self.output_quantity, "output quantity")


class Inventory:
    def __init__(self, items=None):
        self.items = {}
        for name, quantity in (items or {}).items():
            if not isinstance(name, str) or not name.strip():
                raise ValueError("inventory item names must be non-empty")
            if type(quantity) is not int or quantity < 0:
                raise ValueError("inventory quantities must be non-negative integers")
            if quantity:
                self.items[name] = quantity

    def add(self, item, quantity):
        if not isinstance(item, str) or not item.strip():
            raise ValueError("item name required")
        _quantity(quantity, "quantity")
        self.items[item] = self.items.get(item, 0) + quantity

    def count(self, item):
        return self.items.get(item, 0)

    def consume(self, materials):
        required = _materials(materials)
        missing = {name: amount - self.count(name)
                   for name, amount in required.items() if self.count(name) < amount}
        if missing:
            raise ValueError("insufficient materials: " + ", ".join(
                name + " needs " + str(amount) for name, amount in missing.items()))
        for name, amount in required.items():
            remaining = self.items[name] - amount
            if remaining:
                self.items[name] = remaining
            else:
                del self.items[name]

    def craft(self, recipe):
        if not isinstance(recipe, Recipe):
            raise TypeError("Recipe required")
        self.consume(recipe.ingredients)
        self.add(recipe.output_id, recipe.output_quantity)
        return True


@dataclass(frozen=True)
class BlueprintPart:
    id: str
    prop_id: str
    position: tuple
    size: tuple
    depth: float
    requires: tuple = ()
    materials: dict = field(default_factory=dict)

    def __post_init__(self):
        if not all(isinstance(v, str) and v.strip() for v in (self.id, self.prop_id)):
            raise ValueError("blueprint part id and prop_id required")
        object.__setattr__(self, "position", _point(self.position, "part position"))
        size = _point(self.size, "part size")
        if any(v <= 0 for v in size):
            raise ValueError("part size must be positive")
        object.__setattr__(self, "size", size)
        if isinstance(self.depth, bool) or not isinstance(self.depth, (int, float)) or not isfinite(self.depth) or self.depth < 0:
            raise ValueError("invalid part depth")
        if not isinstance(self.requires, (tuple, list)) or not all(isinstance(v, str) and v for v in self.requires):
            raise ValueError("part dependencies must be ids")
        if self.id in self.requires or len(set(self.requires)) != len(self.requires):
            raise ValueError("invalid part dependencies")
        object.__setattr__(self, "requires", tuple(self.requires))
        object.__setattr__(self, "materials", _materials(self.materials))


@dataclass(frozen=True)
class Blueprint:
    id: str
    name: str
    grid_size: float
    parts: tuple
    materials: dict = field(default_factory=dict)

    def __post_init__(self):
        if not all(isinstance(v, str) and v.strip() for v in (self.id, self.name)):
            raise ValueError("blueprint id and name required")
        if isinstance(self.grid_size, bool) or not isinstance(self.grid_size, (int, float)) or not isfinite(self.grid_size) or self.grid_size <= 0:
            raise ValueError("invalid blueprint grid size")
        if not isinstance(self.parts, (tuple, list)) or not self.parts or not all(isinstance(p, BlueprintPart) for p in self.parts):
            raise ValueError("blueprint requires parts")
        ids = [part.id for part in self.parts]
        if len(ids) != len(set(ids)):
            raise ValueError("duplicate blueprint part id")
        known = set(ids)
        for part in self.parts:
            if not set(part.requires).issubset(known):
                raise ValueError("unknown blueprint dependency")
        by_id = {part.id: part for part in self.parts}
        visiting, visited = set(), set()

        def visit(part_id):
            if part_id in visiting:
                raise ValueError("blueprint dependency cycle")
            if part_id in visited:
                return
            visiting.add(part_id)
            for dependency in by_id[part_id].requires:
                visit(dependency)
            visiting.remove(part_id)
            visited.add(part_id)

        for part_id in ids:
            visit(part_id)
        object.__setattr__(self, "parts", tuple(self.parts))
        object.__setattr__(self, "materials", _materials(self.materials))


class ConstructionSession:
    def __init__(self, blueprint, inventory):
        if not isinstance(blueprint, Blueprint):
            raise TypeError("Blueprint required")
        if not isinstance(inventory, Inventory):
            raise TypeError("Inventory required")
        self.blueprint = blueprint
        self.inventory = inventory
        self.placements = {}

    def place(self, part_id, position):
        parts = {part.id: part for part in self.blueprint.parts}
        if part_id not in parts:
            raise ValueError("unknown blueprint part: " + str(part_id))
        if part_id in self.placements:
            raise ValueError("blueprint part already placed: " + part_id)
        part = parts[part_id]
        missing = set(part.requires) - set(self.placements)
        if missing:
            raise ValueError("construction dependencies not placed: " + ", ".join(sorted(missing)))
        point = _point(position, "construction position")
        grid = float(self.blueprint.grid_size)
        snapped = tuple(float(round(value / grid) * grid) for value in point)
        # Consume only after all structural validation has succeeded.
        self.inventory.consume(part.materials)
        self.placements[part_id] = snapped
        return snapped

    @property
    def progress(self):
        return len(self.placements) / len(self.blueprint.parts)

    @property
    def complete(self):
        return len(self.placements) == len(self.blueprint.parts)


def blueprint_from_dict(data):
    """Validate and construct a Blueprint from the public blueprints.json shape."""
    if not isinstance(data, dict):
        raise ValueError("blueprint data must be an object")
    parts = data.get("parts")
    if not isinstance(parts, list):
        raise ValueError("blueprint parts must be a list")
    return Blueprint(
        id=data["id"], name=data["name"], grid_size=data.get("grid_size", 16),
        parts=tuple(BlueprintPart(
            id=part["id"], prop_id=part["prop_id"], position=part["position"],
            size=part["size"], depth=part.get("depth", 1.0),
            requires=tuple(part.get("requires", [])), materials=part.get("materials", {}),
        ) for part in parts),
        materials=data.get("materials", {}),
    )


def _ordered_blueprint_parts(blueprint):
    by_id = {part.id: part for part in blueprint.parts}
    ordered, visited = [], set()

    def visit(part_id):
        if part_id in visited:
            return
        part = by_id[part_id]
        for dependency in part.requires:
            visit(dependency)
        visited.add(part_id)
        ordered.append(part)

    for part in blueprint.parts:
        visit(part.id)
    return ordered


def apply_blueprint_to_environment(environment_manifest_path, blueprint, inventory_path):
    """Materialize a complete blueprint as environment props and persist material use.

    Environment and inventory JSON are staged first. If publishing the inventory fails
    after the environment update, the original environment bytes are restored.
    """
    import json
    import os
    import re
    import tempfile
    from pathlib import Path

    from .environment_manifest import load_environment

    if not isinstance(blueprint, Blueprint):
        raise TypeError("Blueprint required")
    environment_path = Path(environment_manifest_path).expanduser().resolve()
    inventory_file = Path(inventory_path).expanduser().resolve()
    if environment_path == inventory_file:
        raise ValueError("environment and inventory must be different files")
    environment = load_environment(environment_path)
    environment_data = json.loads(environment_path.read_text(encoding="utf-8"))
    if not inventory_file.is_file():
        raise FileNotFoundError(inventory_file)
    inventory_data = json.loads(inventory_file.read_text(encoding="utf-8"))
    if not isinstance(inventory_data, dict) or not isinstance(inventory_data.get("items"), dict):
        raise ValueError("inventory file must contain an items object")

    source_props = {prop.id: prop for prop in environment.props}
    manifest_props = environment_data.get("props", [])
    manifest_by_id = {item.get("id"): item for item in manifest_props if isinstance(item, dict)}
    missing = sorted({part.prop_id for part in blueprint.parts} - set(source_props))
    if missing:
        raise ValueError("blueprint references missing environment props: " + ", ".join(missing))
    working_inventory = Inventory(inventory_data["items"])
    session = ConstructionSession(blueprint, working_inventory)
    existing_ids = set(manifest_by_id)
    built_props = []
    for part in _ordered_blueprint_parts(blueprint):
        snapped = session.place(part.id, part.position)
        source = manifest_by_id[part.prop_id]
        slug = lambda value: re.sub(r"[^a-zA-Z0-9_-]+", "-", value).strip("-_").lower()
        prop_id = slug(blueprint.id + "-" + part.id)
        if not prop_id or prop_id in existing_ids:
            raise ValueError("constructed prop id already exists: " + prop_id)
        existing_ids.add(prop_id)
        built = dict(source)
        built.update({
            "id": prop_id,
            "name": blueprint.name + " " + part.id.replace("_", " ").replace("-", " "),
            "position": list(snapped),
            "size": list(part.size),
            "depth": part.depth,
            "interaction": "buildable",
            "blueprint_id": blueprint.id,
            "construction_part_id": part.id,
        })
        built_props.append(built)

    updated_environment = dict(environment_data)
    updated_environment["props"] = list(manifest_props) + built_props
    updated_inventory = dict(inventory_data)
    updated_inventory["items"] = dict(working_inventory.items)

    def stage_json(target, payload):
        target.parent.mkdir(parents=True, exist_ok=True)
        descriptor, temporary = tempfile.mkstemp(
            prefix=target.name + ".", suffix=".partial", dir=target.parent
        )
        with os.fdopen(descriptor, "w", encoding="utf-8") as handle:
            json.dump(payload, handle, ensure_ascii=False, indent=2)
            handle.write("\n")
            handle.flush()
            os.fsync(handle.fileno())
        return Path(temporary)

    original_environment = environment_path.read_bytes()
    env_temp = stage_json(environment_path, updated_environment)
    inventory_temp = stage_json(inventory_file, updated_inventory)
    try:
        os.replace(env_temp, environment_path)
        try:
            os.replace(inventory_temp, inventory_file)
        except Exception:
            descriptor, restore_path = tempfile.mkstemp(
                prefix=environment_path.name + ".restore.", suffix=".partial",
                dir=environment_path.parent,
            )
            with os.fdopen(descriptor, "wb") as handle:
                handle.write(original_environment)
                handle.flush()
                os.fsync(handle.fileno())
            os.replace(restore_path, environment_path)
            raise
    finally:
        env_temp.unlink(missing_ok=True)
        inventory_temp.unlink(missing_ok=True)

    return {
        "blueprint_id": blueprint.id,
        "complete": session.complete,
        "progress": session.progress,
        "placements": {part_id: list(position) for part_id, position in session.placements.items()},
        "built_props": built_props,
        "remaining_inventory": dict(working_inventory.items),
    }
