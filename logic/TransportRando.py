"""Transport (elevator/shuttle) randomizer for Metroid Bread (working-simple)."""
from __future__ import annotations

from collections import defaultdict
from copy import deepcopy
from typing import Any, Dict, List, Optional, Tuple

from worlds.metroid_bread.logic.DoorRando import REGION_TO_SCENARIO

NodeId = Tuple[str, str, str]
SideId = str


_FLIPPER_CUTSCENE_ACTOR = "wagontrain_quarantine_with_cutscene_000"
_FLIPPER_PLAIN_ACTOR = "wagontrain_quarantine_000"


_LOCKED_TRANSPORT_REGIONS = frozenset({"Itorash"})


def _is_shufflable(meta: dict) -> bool:
    region = meta["node_id"][0]
    if region in _LOCKED_TRANSPORT_REGIONS:
        return False
    vanilla = meta.get("vanilla_dest") or ()
    if vanilla and vanilla[0] in _LOCKED_TRANSPORT_REGIONS:
        return False
    return True


def _side_id(node_id: NodeId) -> SideId:
    return f"{node_id[0]}/{node_id[1]}/{node_id[2]}"


def _arrival_spawn(extra: dict, actor: str) -> str:
    """Local platform/spawn to land on when arriving at this transport."""
    start = extra.get("start_point_actor_name")
    if isinstance(start, str) and start.strip():
        return start.strip()

    if isinstance(actor, str) and actor.strip():
        return actor.strip()
    raise ValueError(
        "transport dock missing start_point_actor_name and actor_name; "
        f"extra keys={sorted(extra)}"
    )


def _connection_label(meta: dict) -> str:
    """Human-readable destination label for map icons / room-name overlay."""
    if meta.get("transporter_name"):
        raw = str(meta["transporter_name"])
    else:
        region, area, _node = meta["node_id"]
        raw = f"{region} - {area}"
    return raw.replace(".", "").strip() or "Unknown"


def _iter_transport_docks(parser):
    for region_name, region in parser.regions.items():
        for area_name, area in (region.get("areas") or {}).items():
            area_extra = area.get("extra") or {}
            for node_name, node in (area.get("nodes") or {}).items():
                if node.get("node_type") != "dock":
                    continue
                dock_type = node.get("dock_type")
                if dock_type not in ("elevator", "shuttle"):
                    continue
                extra = node.get("extra") or {}
                actor = extra.get("actor_name")
                if not actor:
                    continue
                scenario = REGION_TO_SCENARIO.get(region_name)
                if not scenario:
                    continue
                conn = node.get("default_connection") or {}
                yield {
                    "side_id": _side_id((region_name, area_name, node_name)),
                    "node_id": (region_name, area_name, node_name),
                    "node": node,
                    "type": dock_type,
                    "scenario": scenario,
                    "actor": actor,

                    "arrival_spawn": _arrival_spawn(extra, actor),
                    "asset_id": area_extra.get("asset_id"),
                    "transporter_name": extra.get("transporter_name"),
                    "vanilla_dest": (
                        conn.get("region", region_name),
                        conn.get("area"),
                        conn.get("node"),
                    ),
                }


def collect_transports(parser) -> Dict[SideId, dict]:
    return {t["side_id"]: t for t in _iter_transport_docks(parser)}


def roll_matching(transports: Dict[SideId, dict], rng, mode: str = "randomized") -> Dict[SideId, SideId]:
    if mode in ("off", "vanilla", None) or mode == 0:
        return {}
    by_type: Dict[str, List[SideId]] = defaultdict(list)
    for sid, meta in transports.items():
        if not _is_shufflable(meta):
            continue
        by_type[meta["type"]].append(sid)
    matching: Dict[SideId, SideId] = {}
    for _typ, sides in by_type.items():

        best: Dict[SideId, SideId] = {}
        best_cross = -1
        for _attempt in range(24):
            order = list(sides)
            order.sort()
            rng.shuffle(order)
            trial: Dict[SideId, SideId] = {}
            cross = 0
            for i in range(0, len(order) - 1, 2):
                a, b = order[i], order[i + 1]
                trial[a] = b
                trial[b] = a
                if transports[a]["scenario"] != transports[b]["scenario"]:
                    cross += 1
            if cross > best_cross:
                best = trial
                best_cross = cross
            if cross == len(order) // 2:
                break
        matching.update(best)
    return matching


def apply_matching(parser, transports: Dict[SideId, dict], matching: Dict[SideId, SideId]) -> None:
    """Rewrite default_connection targets for shuffled transports."""
    if not matching:
        return
    for src_id, dest_id in matching.items():
        src = transports.get(src_id)
        dest = transports.get(dest_id)
        if not src or not dest:
            continue
        dr, da, dn = dest["node_id"]
        src["node"]["default_connection"] = {
            "region": dr,
            "area": da,
            "node": dn,
        }


def apply_matching_from_slot_data(parser, matching: Optional[Dict[SideId, SideId]]) -> int:
    """Apply a serialized transport_matching dict onto a fresh parser graph."""
    if not matching:
        return 0
    transports = collect_transports(parser)
    apply_matching(parser, transports, matching)
    return sum(1 for sid in matching if sid in transports)


def _elevator_entry(src: dict, dest: dict) -> dict:
    dest_actor = dest.get("arrival_spawn") or dest.get("actor")
    if not dest_actor or not dest.get("scenario"):
        raise ValueError(
            f"elevator entry missing destination fields: src={src.get('side_id')} "
            f"dest={dest.get('side_id')} scenario={dest.get('scenario')} actor={dest_actor}"
        )
    return {
        "teleporter": {"scenario": src["scenario"], "actor": src["actor"]},
        "destination": {
            "scenario": dest["scenario"],
            "actor": dest_actor,
        },
        "connection_name": _connection_label(dest),
        "source_camera": src.get("asset_id"),
    }


def matching_to_elevators(
    matching: Dict[SideId, SideId],
    transports: Dict[SideId, dict],
) -> List[dict]:
    elevators = []
    seen = set()
    for src_id, dest_id in matching.items():
        if src_id in seen:
            continue
        seen.add(src_id)
        seen.add(dest_id)
        src = transports[src_id]
        dest = transports[dest_id]
        elevators.append(_elevator_entry(src, dest))
        elevators.append(_elevator_entry(dest, src))


    flipper = [
        e for e in elevators
        if e["teleporter"]["actor"] == _FLIPPER_CUTSCENE_ACTOR
    ]
    for entry in flipper:
        twin = deepcopy(entry)
        twin["teleporter"] = dict(twin["teleporter"])
        twin["teleporter"]["actor"] = _FLIPPER_PLAIN_ACTOR
        elevators.append(twin)

    return elevators


def roll_connected_matching(
    logic,
    rng,
    mode: str = "randomized",
    attempts: int = 40,
) -> Tuple[Dict[SideId, SideId], Dict[SideId, dict]]:
    """Roll a transport matching that does not regress full-loadout reachability."""
    transports = collect_transports(logic.parser)
    if mode in ("off", "vanilla", None) or mode == 0 or not transports:
        return {}, transports

    from .item_pool import planned_item_counts
    full_counts = planned_item_counts(logic.world.options)
    def refresh() -> None:

        logic.rebuild_graph()

    baseline_inv = logic.inventory_from_counts(full_counts)
    baseline = logic.get_reachable_nodes(baseline_inv)
    baseline_pickups = {
        name for name, node in logic.pickup_nodes.items() if node in baseline
    }

    for _ in range(attempts):
        matching = roll_matching(transports, rng, mode="randomized")

        backups = {}
        for sid, meta in transports.items():
            backups[sid] = dict(meta["node"].get("default_connection") or {})
        apply_matching(logic.parser, transports, matching)
        ok = False
        try:
            inv = logic.inventory_from_counts(full_counts)
            refresh()
            reach = logic.get_reachable_nodes(inv)
            pickups = {name for name, node in logic.pickup_nodes.items() if node in reach}
            ok = baseline_pickups <= pickups
        finally:
            if not ok:
                for sid, conn in backups.items():
                    transports[sid]["node"]["default_connection"] = conn
                refresh()
        if ok:
            return matching, transports

    return {}, transports
