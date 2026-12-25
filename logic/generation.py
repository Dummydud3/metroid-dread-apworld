"""Pre-fill world construction. No post-fill topology repair or option rewriting."""
from __future__ import annotations

from copy import deepcopy
import hashlib
import json

from Fill import FillError
from . import DoorRando, StartKit, TransportRando
from .native_graph import normalize_requirement
from .starting_locations import get_default, get_by_option_key, load_starting_locations


from .item_pool import starting_counts


def reaches_database_goal(world, counts):
    logic = world.logic
    inv = set(logic.inventory_from_counts(counts))
    reachable = logic.get_reachable_nodes(frozenset(inv))
    inv.update(item for node, item in logic._event_items.items() if node in reachable)
    req = normalize_requirement(logic.parser, logic.parser.header["victory_condition"])
    return logic.evaluate_requirement(req, frozenset(inv))


def graph_fingerprint(logic):
    rows = [(source, edges) for source, edges in sorted(logic._adj.items())]
    return hashlib.sha256(json.dumps(rows, sort_keys=True).encode()).hexdigest()


def _opens_next_check(world, counts, item, initial, active):
    inventory = dict(counts)
    inventory[item] = inventory.get(item, 0) + 1
    return any(name in active and name not in initial
               for name in world.logic.reachable_pickup_names(inventory))


def generate_layout(world):
    logic = world.logic
    world.dropped_locations = set()
    world.start_kit = []
    world.recommended_start_kit = []
    world.forced_boss_locations = set()
    world.early_expand_pins = []
    world.door_assignments = {}
    world.door_patches = []
    world.transport_matching = {}
    world.elevator_patches = []
    world.patch_extras = {}
    pristine = deepcopy(logic.parser.regions)
    doors_on = bool(world.options.door_lock_rando.value or world.options.randovania_door_rando.value)
    transports_on = bool(world.options.transport_rando.value)
    key = world.options.starting_location.current_key
    starts = list(load_starting_locations()) if key == "random_save_station" else [
        get_default() if key == "default" else get_by_option_key(key)]
    if not starts or starts[0] is None:
        raise FillError(f"Unknown starting location: {key}")
    if key == "random_save_station":
        world.random.shuffle(starts)
    failures = []
    attempts = 20 if doors_on or transports_on else 1
    for attempt in range(attempts):
        logic.parser.regions = deepcopy(pristine)
        world.door_assignments = {}
        world.transport_matching = {}
        world.start_kit = []
        transports = TransportRando.collect_transports(logic.parser)
        if transports_on:
            world.transport_matching = TransportRando.roll_matching(transports, world.random, mode="randomized")
            TransportRando.apply_matching(logic.parser, transports, world.transport_matching)
        logic.rebuild_graph()
        for info in starts:
            world.start_kit = []
            logic.set_starting_node(info.node_id)
            if not reaches_database_goal(world, world._full_inventory_counts()):
                failures.append(f"{info.path}: database victory unreachable with configured pool")
                continue
            world.start_kit = StartKit.build_start_kit(
                world, max_kit=int(world.options.starting_kit_items.value))
            counts = starting_counts(world)
            early = set(logic.reachable_pickup_names(counts)) & set(world.active_location_names())
            if not early:
                failures.append(f"{info.path}: no initial checks; increase starting_kit_items or choose another start")
                continue
            if doors_on:



                active = set(world.active_location_names())
                first_moves = []
                if world.multiworld.players == 1 and len(early) == 1:
                    first_moves = [item for item, qty in world._full_inventory_counts().items()
                                   if qty > counts.get(item, 0)
                                   and _opens_next_check(world, counts, item, early, active)]
                world.door_assignments = DoorRando.roll_assignments(
                    logic, world.random, doors_to_change=world.options.doors_to_change.value,
                    mode=world.options.door_lock_rando.value or 1,
                    change_doors_to=world.options.change_doors_to.value, start_counts=counts)
                DoorRando.apply_assignments(logic.parser, world.door_assignments)
                logic.rebuild_graph()
                opening = active.intersection(logic.reachable_pickup_names(counts))
                if not early.issubset(opening):
                    failures.append(f"{info.path}: door roll removed a starting check")
                    break
                if len(opening) == 1 and any(
                    not _opens_next_check(world, counts, item, opening, active) for item in first_moves
                ):
                    failures.append(f"{info.path}: door roll removed a first move from the only starting check")
                    break
            if not reaches_database_goal(world, world._full_inventory_counts()):
                failures.append(f"{info.path}: assigned layout cannot reach database victory")
                break
            world.door_patches = DoorRando.assignments_to_door_patches(world.door_assignments)
            world.elevator_patches = TransportRando.matching_to_elevators(world.transport_matching, transports)
            world.generation_attempt = attempt
            _apply_location_policy(world)
            world.generation_fingerprint = graph_fingerprint(logic)
            world._build_patch_extras_base()
            world.patch_extras.update({
                "generator_version": 2,
                "graph_fingerprint": world.generation_fingerprint,
                "generation_attempt": attempt,
                "unreachable_location_policy": world.options.unreachable_locations.current_key,
                "excluded_locations": sorted(world.dropped_locations),
                "temporal_event_assumptions": sorted(logic.temporal_events),
            })
            return
    raise FillError("Metroid Bread layout rejected without changing your options: " + "; ".join(failures[-4:]))


def _apply_location_policy(world):
    nodes = world.logic.get_reachable_nodes(world.logic.inventory_from_counts(world._full_inventory_counts()))
    unavailable = {name for name in world.active_location_names()
                   if world.logic.pickup_nodes[name] not in nodes}
    if not unavailable:
        return
    policy = world.options.unreachable_locations.current_key
    if policy == "error":
        raise FillError(f"{len(unavailable)} checks unreachable with the configured pool: {sorted(unavailable)[:8]}")
    if policy == "exclude" and world.options.accessibility.current_key != "minimal":
        world.dropped_locations = unavailable
    elif world.options.accessibility.current_key != "minimal":
        raise FillError("Unreachable checks retained with non-minimal accessibility; choose exclude or minimal.")


def post_fill(world):
    if graph_fingerprint(world.logic) != world.generation_fingerprint:
        raise FillError("Seed graph changed after item placement")
    from .validation import validate_world
    world.generation_validation = validate_world(world)


def place_dna(world):
    """Honor DNA preferences with AP's restrictive fill, not unchecked placements."""
    if world.options.dna_placement.value == 2:
        return
    from BaseClasses import CollectionState
    from Fill import fill_restrictive
    dna = [item for item in world.multiworld.itempool
           if item.player == world.player and item.name == "Metroid DNA"]
    if not dna:
        return
    state = CollectionState(world.multiworld)
    for item in world.multiworld.itempool:
        if item not in dna:
            state.collect(item, True)
    state.sweep_for_advancements()
    locations = list(world.multiworld.get_unfilled_locations(world.player))
    world.random.shuffle(locations)

    from .pickup_metadata import pickup_kind
    prefer_emmi = world.options.dna_placement.current_key == "prefer_emmi"
    def preference(loc):
        kind = pickup_kind(world.logic, loc.name)
        preferred = kind == "emmi" if prefer_emmi else kind in ("corpius", "corex", "cutscene")
        return not preferred
    locations.sort(key=preference)
    original = list(dna)
    fill_restrictive(world.multiworld, state, locations, dna, lock=True,
                     name="Metroid Bread DNA")
    for item in original:
        world.multiworld.itempool.remove(item)
