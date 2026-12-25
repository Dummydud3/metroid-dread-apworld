"""Native AP regions compiled from the finalized database graph."""
from BaseClasses import Region
from .Locations import MetroidBreadLocation, location_table
from .logic.native_graph import (compile_rule, event_nodes, event_region_name,
                                node_region_name, normalize_requirement, register_rule_dependencies)


def area_region_name(game_region, area):
    return f"{game_region}/{area}"


def create_regions(multiworld, player):
    world = multiworld.worlds[player]
    logic = world.logic
    world.node_regions = {node: Region(node_region_name(node), player, multiworld)
                          for node in logic._adj}
    world.event_regions = {event: Region(event_region_name(event), player, multiworld)
                           for event in logic.parser.resources["events"]}
    menu = Region("Menu", player, multiworld)
    multiworld.regions.extend([menu, *world.node_regions.values(), *world.event_regions.values()])
    menu.connect(world.node_regions[logic.starting_node], "Start Game")
    if logic._option_enabled("x_starts_released"):
        menu.connect(world.event_regions["ElunReleaseX"], "Initially released X")
    for event, nodes in event_nodes(logic.parser).items():
        for node in nodes:
            world.node_regions[node].connect(world.event_regions[event],
                                            f"Event source:{event}:{'/'.join(node)}")
    for source, edges in logic._adj.items():
        for index, (target, req) in enumerate(edges):
            entrance = world.node_regions[source].connect(
                world.node_regions[target], f"Database:{'/'.join(source)}:{index}",
                rule=compile_rule(world, req))
            register_rule_dependencies(world, entrance, req)
    for name in world.active_location_names():
        node = logic.pickup_nodes[name]
        parent = world.node_regions[node]
        parent.locations.append(MetroidBreadLocation(player, name, location_table[name].id, parent))
    goal = Region("Victory", player, multiworld)
    multiworld.regions.append(goal)
    req = normalize_requirement(logic.parser, logic.parser.header["victory_condition"])
    entrance = menu.connect(goal, "Database victory", rule=compile_rule(world, req))
    register_rule_dependencies(world, entrance, req)
    victory = MetroidBreadLocation(player, "Raven Beak", None, goal)
    victory.place_locked_item(world.create_item("Raven Beak Defeated"))
    goal.locations.append(victory)
    logic._generation_frozen = True
