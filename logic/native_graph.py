"""Database-to-AP graph compiler shared with the offline tracker.

AP models obtainable resources, not current room/save state. Like dread_ap,
negative event predicates represent a pre-event route. They are recorded as
temporal assumptions: this is not a proof against arbitrary in-game softlocks.
"""
from __future__ import annotations
from collections import defaultdict

TRIVIAL = {"type": "trivial"}


def normalize_requirement(parser, req, *, temporal=None, stack=()):
    if not isinstance(req, dict) or "type" not in req:
        raise ValueError(f"Malformed database requirement: {req!r}")
    kind = req["type"]
    if kind in ("trivial", "impossible"):
        return req
    if kind == "node":
        data = req["data"]
        parser.regions[data["region"]]["areas"][data["area"]]["nodes"][data["node"]]
        return req
    if kind == "template":
        name = req["data"]
        if name in stack or name not in parser.templates:
            raise ValueError(f"Missing or circular template: {(*stack, name)}")
        return normalize_requirement(parser, parser.templates[name]["requirement"],
                                     temporal=temporal, stack=(*stack, name))
    if kind in ("and", "or"):
        return {"type": kind, "data": {"items": [
            normalize_requirement(parser, child, temporal=temporal, stack=stack)
            for child in req["data"]["items"]]}}
    if kind != "resource":
        raise ValueError(f"Unsupported requirement type: {kind}")
    data = req["data"]
    resource_type, name = data["type"], data["name"]
    if resource_type not in ("items", "events", "tricks", "damage", "misc"):
        raise ValueError(f"Unsupported resource type: {resource_type}")
    if name not in parser.resources.get(resource_type, {}):
        raise ValueError(f"Unknown {resource_type} resource: {name}")
    if data.get("negate") and resource_type == "events":
        if temporal is not None:
            temporal.add(name)
        return TRIVIAL
    if data.get("negate") and resource_type == "items":
        if temporal is not None:
            temporal.add("items:" + name)
        return TRIVIAL
    return req


def event_dependencies(req):
    if req["type"] == "resource":
        data = req["data"]
        return {data["name"]} if data["type"] == "events" else set()
    if req["type"] in ("and", "or"):
        return set().union(*(event_dependencies(c) for c in req["data"]["items"]))
    return set()


def node_dependencies(req):
    if req["type"] == "node":
        data = req["data"]
        return {(data["region"], data["area"], data["node"])}
    if req["type"] in ("and", "or"):
        return set().union(*(node_dependencies(c) for c in req["data"]["items"]))
    return set()


def visited_token(node):
    return "Visited:" + "/".join(node)


def event_nodes(parser):
    result = defaultdict(list)
    for region, data in parser.regions.items():
        for area, area_data in data["areas"].items():
            for name, node in area_data["nodes"].items():
                if node["node_type"] == "event":
                    result[node["event_name"]].append((region, area, name))
    return dict(result)


def node_region_name(node):
    return "Node:" + "/".join(node)


def event_region_name(event):
    return "Event:" + event


def compile_rule(world, req):
    """Compile an edge; event dependencies are AP regions, not guessed items."""
    kind = req["type"]
    if kind == "trivial":
        return lambda state: True
    if kind == "impossible":
        return lambda state: False
    if kind == "node":
        region = world.node_regions[next(iter(node_dependencies(req)))]
        return lambda state: region.can_reach(state)
    if kind in ("and", "or"):
        parts = tuple(compile_rule(world, c) for c in req["data"]["items"])
        combine = all if kind == "and" else any
        return lambda state: combine(part(state) for part in parts)
    data = req["data"]
    if data["type"] == "events":
        region = world.event_regions[data["name"]]
        return lambda state: region.can_reach(state)
    predicate = world.logic._compile_req(req)
    return lambda state: predicate(world.logic.inventory_from_state(state))


def register_rule_dependencies(world, entrance, req):
    for event in event_dependencies(req):
        world.multiworld.register_indirect_condition(world.event_regions[event], entrance)
    for node in node_dependencies(req):
        world.multiworld.register_indirect_condition(world.node_regions[node], entrance)
