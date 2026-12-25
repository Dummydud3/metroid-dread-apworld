"""Door-lock randomizer for Metroid Bread."""
from __future__ import annotations

from collections import defaultdict
from typing import Any, Dict, Iterable, List, Optional, Set, Tuple

from worlds.metroid_bread.logic import door_rando_db as _door_db

NodeId = Tuple[str, str, str]

REGION_TO_SCENARIO: Dict[str, str] = {
    "Artaria": "s010_cave",
    "Cataris": "s020_magma",
    "Dairon": "s030_baselab",
    "Burenia": "s040_aqua",
    "Ghavoran": "s050_forest",
    "Elun": "s060_quarantine",
    "Ferenia": "s070_basesanc",
    "Hanubia": "s080_shipyard",
    "Itorash": "s090_skybase",
}

BASIC_DOOR_TYPES = _door_db.BASIC_ODR_DOOR_TYPES


ODR_CANNOT_ADD_DOOR_TYPES = _door_db.ODR_CANNOT_ADD_DOOR_TYPES


SHIELDED_DOOR_TYPES = frozenset({
    "wide_beam",
    "plasma_beam",
    "wave_beam",
    "missile",
    "super_missile",
    "ice_missile",
    "storm_missile",
    "diffusion_beam",
    "bomb",
    "cross_bomb",
    "power_bomb",
})

SHIELD_IDS_PER_SCENARIO = 100
SHIELD_BUDGET_MARGIN = 10

WEAKNESS_DOOR_TYPE: Dict[str, str] = {
    "Access Open": "frame",
    "Access Permanently Closed": "closed",
    "Power Beam Door": "power_beam",
    "Charge Beam Door": "charge_beam",
    "Wide Beam Door": "wide_beam",
    "Plasma Beam Door": "plasma_beam",
    "Wave Beam Door": "wave_beam",
    "Missile Door": "missile",
    "Super Missile Door": "super_missile",
    "Sensor Lock Door": "phantom_cloak",
    "Grapple Beam Door": "grapple_beam",
    "Phase Shift Door": "phase_shift",
    "Ice Missile Door": "ice_missile",
    "Diffusion Beam Door": "diffusion_beam",
    "Storm Missile Door": "storm_missile",
    "Bomb Door": "bomb",
    "Cross Bomb Door": "cross_bomb",
    "Power Bomb Door": "power_bomb",
}

ALL_DOOR_WEAKNESS_NAMES = frozenset(WEAKNESS_DOOR_TYPE)


DEFAULT_DOORS_TO_CHANGE = _door_db.header_change_from()


DEFAULT_CHANGE_DOORS_TO = _door_db.basic_change_to_weaknesses()


PhysicalKey = Tuple[str, str]


def _iter_door_docks(parser):

    for region, data in parser.regions.items():
        for area, area_data in data["areas"].items():
            for name, node in area_data["nodes"].items():
                if node.get("node_type") == "dock":
                    yield (region, area, name), node


def physical_key_for_node(region, node):
    extra = node.get("extra") or {}
    actor = extra.get("actor_name")
    if not actor or not _door_db.is_odr_patchable_door_actor(actor, extra.get("actor_def")):
        return None
    scenario = REGION_TO_SCENARIO.get(region)
    return (scenario, actor) if scenario else None


def collect_physical_doors(parser):
    groups = defaultdict(list)
    for nid, node in _iter_door_docks(parser):
        key = physical_key_for_node(nid[0], node)
        if key:
            groups[key].append((nid, node))
    return dict(groups)


def incompatible_weaknesses_for_key(groups, key):
    return set().union(*(set(n.get("incompatible_dock_weaknesses") or ()) for _, n in groups[key]))


def start_frontier_keys(logic, start_inventory):
    reached = logic.get_reachable_nodes(start_inventory)
    result = set()
    for key, sides in collect_physical_doors(logic.parser).items():
        if not any(nid in reached for nid, _ in sides):
            continue

        if any(logic.evaluate_requirement(logic.parser._dock_open_requirement(node), start_inventory)
               for _, node in sides):
            result.add(key)
    return result


def _shield_refs(node):
    extra = node.get("extra") or {}
    return {extra.get(field) for field in ("left_shield_entity", "right_shield_entity")} - {None, "", "{EMPTY}"}


def _vanilla_shield_counts(parser):
    shields = defaultdict(set)
    for nid, node in _iter_door_docks(parser):
        scenario = REGION_TO_SCENARIO.get(nid[0])
        shields[scenario].update(_shield_refs(node))
    return {scenario: len(refs) for scenario, refs in shields.items()}


def roll_assignments(logic, rng, *, doors_to_change, change_doors_to,
                     mode="individual_doors", start_counts=None):
    if mode in ("vanilla", "off", None, 0):
        return {}
    if mode not in ("door_types", "individual_doors", 1, 2):
        raise ValueError(f"Unknown door randomization mode: {mode}")
    groups = collect_physical_doors(logic.parser)
    protected = start_frontier_keys(logic, logic.inventory_from_counts(start_counts or {}))
    sources = DEFAULT_DOORS_TO_CHANGE.intersection(doors_to_change)
    targets = sorted(DEFAULT_CHANGE_DOORS_TO.intersection(change_doors_to))
    if not sources or not targets:
        return {}
    used = defaultdict(int, _vanilla_shield_counts(logic.parser))
    limit = SHIELD_IDS_PER_SCENARIO - SHIELD_BUDGET_MARGIN
    by_type = mode in ("door_types", 2)
    replacements = {source: rng.choice(targets) for source in sorted(sources)} if by_type else {}
    assignments = {}


    for key, sides in sorted(groups.items()):
        if key in protected:
            continue

        if any(n.get("exclude_from_dock_rando") or n.get("override_default_open_requirement") is not None
               or n.get("override_default_lock_requirement") is not None for _, n in sides):
            continue
        original_types = {n["default_dock_weakness"] for _, n in sides
                          if n.get("dock_type") == "door" and n["default_dock_weakness"] in sources}
        if not original_types:
            continue
        candidates = targets
        if by_type:
            mapped = {replacements[source] for source in original_types}
            if len(mapped) != 1:
                continue
            candidates = sorted(mapped)
        bans = incompatible_weaknesses_for_key(groups, key)
        original_shields = set().union(*(_shield_refs(node) for _, node in sides))
        remaining = used[key[0]] - len(original_shields)
        choices = [w for w in candidates if w not in bans and
                   (WEAKNESS_DOOR_TYPE[w] not in SHIELDED_DOOR_TYPES or remaining + 2 <= limit)]
        if not choices:
            continue
        chosen = choices[0] if by_type else rng.choice(choices)
        assignments[key] = chosen
        used[key[0]] = remaining + (2 if WEAKNESS_DOOR_TYPE[chosen] in SHIELDED_DOOR_TYPES else 0)
    return assignments


def apply_assignments(parser, assignments, *, allowed_types=BASIC_DOOR_TYPES):
    groups = collect_physical_doors(parser)
    for key, weakness in assignments.items():
        if key not in groups:
            raise ValueError(f"Door assignment has no verified physical actor: {key}")
        if WEAKNESS_DOOR_TYPE.get(weakness) not in allowed_types:
            raise ValueError(f"Unsupported assigned weakness: {weakness}")
        if any(n.get("override_default_open_requirement") is not None or
               n.get("override_default_lock_requirement") is not None for _, n in groups[key]):
            raise ValueError(f"Cannot randomize a bespoke door requirement: {key}")
        for _, node in groups[key]:
            node["default_dock_weakness"] = weakness


def assignments_to_door_patches(assignments):
    patches = []
    for (scenario, actor), weakness in sorted(assignments.items()):
        if not _door_db.is_odr_patchable_door_actor(actor):
            raise ValueError(f"Cannot export unverified actor: {scenario}/{actor}")
        door_type = WEAKNESS_DOOR_TYPE.get(weakness)
        if door_type not in BASIC_DOOR_TYPES:
            raise ValueError(f"Cannot export unsupported weakness: {weakness}")
        patches.append({"actor": {"scenario": scenario, "actor": actor}, "door_type": door_type})
    return patches


DOOR_TYPE_TO_WEAKNESS = {v: k for k, v in WEAKNESS_DOOR_TYPE.items()}


def assignments_from_slot_data(entries: Any) -> Dict[PhysicalKey, str]:
    """Deserialize door_assignments from patch_extras / slot_data."""
    out: Dict[PhysicalKey, str] = {}
    if not entries:
        return out
    if isinstance(entries, dict):

        for key, weakness in entries.items():
            if isinstance(key, str) and "/" in key and isinstance(weakness, str):
                scenario, actor = key.split("/", 1)
                out[(scenario, actor)] = weakness
        return out
    if isinstance(entries, list):
        for entry in entries:
            if not isinstance(entry, dict):
                continue
            scenario = entry.get("scenario")
            actor = entry.get("actor")
            weakness = entry.get("weakness")
            if not weakness and entry.get("door_type"):
                weakness = DOOR_TYPE_TO_WEAKNESS.get(str(entry["door_type"]))
            if scenario and actor and weakness:
                out[(str(scenario), str(actor))] = str(weakness)
    return out


def apply_assignments_from_slot_data(parser, entries: Any) -> int:
    """Apply serialized door assignments onto a fresh parser. Returns count."""
    assignments = assignments_from_slot_data(entries)
    if not assignments:

        if isinstance(entries, list):
            patched = []
            for entry in entries:
                if not isinstance(entry, dict):
                    continue
                actor = entry.get("actor")
                if isinstance(actor, dict) and entry.get("door_type"):
                    patched.append(
                        {
                            "scenario": actor.get("scenario"),
                            "actor": actor.get("actor"),
                            "door_type": entry.get("door_type"),
                        }
                    )
            assignments = assignments_from_slot_data(patched)
    if not assignments:
        return 0
    apply_assignments(parser, assignments, allowed_types=_door_db.patchable_door_types())
    return len(assignments)
