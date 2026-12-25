"""Replay filled multiworld spheres against the uncompiled logical database.

Uses fresh parser data and exported patches, no AP entrances or traversal caches
to decide Dread reachability. Item-name conversion is shared with the client.
"""
from __future__ import annotations
from collections import deque
import hashlib
import json
from BaseClasses import CollectionState
from Fill import FillError
from .dread_logic import DreadLogic
from . import DoorRando, TransportRando


class DatabaseReplay:
    def __init__(self, world):
        self.world = world
        self.logic = DreadLogic(world)
        self.database_sha256 = hashlib.sha256(json.dumps(
            {"header": self.logic.parser.header, "regions": self.logic.parser.regions},
            sort_keys=True).encode()).hexdigest()
        self.logic.set_starting_node(world.logic.starting_node)
        DoorRando.apply_assignments_from_slot_data(self.logic.parser, world.door_patches)
        TransportRando.apply_matching_from_slot_data(self.logic.parser, world.transport_matching)
        self.logic.rebuild_graph()
        from .generation import graph_fingerprint
        if graph_fingerprint(self.logic) != world.generation_fingerprint:
            raise FillError("Exported door/transport patches do not reconstruct the generation graph")
        transports = TransportRando.collect_transports(self.logic.parser)
        if TransportRando.matching_to_elevators(world.transport_matching, transports) != world.elevator_patches:
            raise FillError("Transport export does not match the logical destination assignments")
        self.nodes = {(r, a, n): data for r, reg in self.logic.parser.regions.items()
                      for a, area in reg["areas"].items() for n, data in area["nodes"].items()}
        self.weaknesses = {name: data for block in self.logic.parser.header["dock_weakness_database"]["types"].values()
                           for name, data in block["items"].items()}

    def evaluate(self, req, inv, events, *, temporal=True):
        kind = req["type"]
        if kind in ("trivial", "impossible"):
            return kind == "trivial"
        if kind == "node":
            d = req["data"]
            return (d["region"], d["area"], d["node"]) in events
        if kind == "template":
            return self.evaluate(self.logic.parser.templates[req["data"]]["requirement"], inv, events, temporal=temporal)
        if kind in ("and", "or"):
            combine = all if kind == "and" else any
            return combine(self.evaluate(c, inv, events, temporal=temporal) for c in req["data"]["items"])
        if kind != "resource":
            raise FillError(f"Unknown raw requirement: {req}")
        data = req["data"]
        if data.get("negate") and data["type"] == "items" and temporal:
            return True
        if data["type"] == "events":
            if data.get("negate") and temporal:
                return True
            value = data["name"] in events
        else:
            value = self.logic._resource_ok(data["type"], data["name"], data.get("amount", 1), inv)
        return not value if data.get("negate") else value

    def links(self, nid):
        node = self.nodes[nid]
        for target, req in node.get("connections", {}).items():
            yield (nid[0], nid[1], target), req
        connection = node.get("default_connection")
        if node["node_type"] == "dock" and connection:
            target = (connection.get("region", nid[0]), connection["area"], connection["node"])
            override = node.get("override_default_open_requirement")
            if override is not None:
                yield target, override
            else:
                weakness = self.weaknesses[node["default_dock_weakness"]]
                parts = [weakness["requirement"]]
                lock = node.get("override_default_lock_requirement")
                if lock is None and weakness.get("lock"):
                    lock = weakness["lock"]["requirement"]
                if lock is not None:
                    parts.append(lock)
                yield target, {"type": "and", "data": {"items": parts}}

    def reach(self, state):
        inv = self.logic.inventory_from_state(state)
        events = {"ElunReleaseX"} if self.logic._option_enabled("x_starts_released") else set()
        start = self.logic.starting_node
        while True:
            reached = {start}
            queue = deque([start])
            while queue:
                source = queue.popleft()
                for target, req in self.links(source):
                    if target not in reached and self.evaluate(req, inv, events):
                        reached.add(target)
                        queue.append(target)
            new = {self.nodes[n]["event_name"] for n in reached if self.nodes[n]["node_type"] == "event"}
            new.update(reached)
            if new <= events:
                return reached, events, self.evaluate(self.logic.parser.header["victory_condition"], inv, events)
            events.update(new)


def validate_world(world):
    mw = world.multiworld


    models = {p: DatabaseReplay(w) for p, w in mw.worlds.items()
              if w.game == world.game}
    state = CollectionState(mw)
    remaining = sorted(mw.get_filled_locations(), key=lambda loc: (loc.player, loc.name))
    spheres = []
    while remaining:
        raw = {p: model.reach(state) for p, model in models.items()}
        sphere = []
        for loc in remaining:
            ap_reachable = loc.can_reach(state)
            model = models.get(loc.player)
            if model:
                nodes, events, victory = raw[loc.player]
                expected = victory if loc.name == "Raven Beak" else model.logic.pickup_nodes[loc.name] in nodes
                if ap_reachable != expected:
                    raise FillError(f"Database/AP mismatch in sphere {len(spheres)}: player {loc.player} "
                                    f"{loc.name}; AP={ap_reachable}, database={expected}")
            if ap_reachable:
                sphere.append(loc)
        if not sphere:
            break
        spheres.append([{"player": loc.player, "location": loc.name,
                         "item": loc.item.name, "recipient": loc.item.player} for loc in sphere])
        for loc in sphere:
            state.collect(loc.item, True, loc)
            remaining.remove(loc)
    if not mw.completion_condition[world.player](state):
        raise FillError("Database progression replay cannot complete the selected goal")
    blocked = [loc.name for loc in remaining if loc.player == world.player and loc.address is not None]
    if world.options.accessibility.current_key != "minimal" and blocked:
        raise FillError(f"Database replay left included checks unreachable: {blocked[:8]}")
    return {"generator_version": 2, "seed": mw.seed, "player": world.player,
            "database_sha256": models[world.player].database_sha256,
            "graph_fingerprint": world.generation_fingerprint,
            "starting_items": {p: [item.name for item in mw.precollected_items[p]] for p in mw.player_ids},
            "sphere_count": len(spheres), "spheres": spheres,
            "database_ap_mismatches": 0, "unreachable_included_checks": blocked,
            "excluded_checks": sorted(world.dropped_locations),
            "temporal_event_assumptions": sorted(world.logic.temporal_events),
            "limitation": "Monotonic AP model; not an in-game softlock or cumulative-damage proof."}
