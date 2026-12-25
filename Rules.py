"""Goal rules. Traversal rules live on the native AP entrances."""
from .logic import bosses


def set_rules(multiworld, player, options):
    world = multiworld.worlds[player]
    def completion(state):
        if not state.has("Raven Beak Defeated", player):
            return False
        if options.game_goal.value == 1:
            return all(loc.can_reach(state) for loc in multiworld.get_locations(player)
                       if loc.address is not None)
        if options.game_goal.value == 2:
            return all(world.node_regions[node].can_reach(state)
                       for node in bosses.boss_nodes_for_access())
        return True
    multiworld.completion_condition[player] = completion
