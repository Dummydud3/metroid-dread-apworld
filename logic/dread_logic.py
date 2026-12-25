"""Live Randovania logic bridge for Metroid Bread Archipelago."""

from __future__ import annotations

from collections import deque
import heapq
from pathlib import Path
from typing import AbstractSet, Any, Dict, FrozenSet, Iterable, Mapping, Optional, Set, Tuple, TYPE_CHECKING

from worlds.metroid_bread.logic.logic_parser import RandovaniaLogicParser
from worlds.metroid_bread.Events import EVENT_RESOURCE_TO_ITEM

if TYPE_CHECKING:
    from BaseClasses import CollectionState
    from worlds.metroid_bread import MetroidBreadWorld

NodeId = Tuple[str, str, str]


MISC_ALWAYS_ON: FrozenSet[str] = frozenset({"SeparateBeams", "SeparateMissiles"})


MISC_TO_OPTION: Dict[str, str] = {
    "NerfPowerBombs": "nerf_power_bombs",
    "DoorLocks": "door_lock_rando",
    "Teleporters": "transport_rando",
}


TRICK_TO_OPTION: Dict[str, str] = {
    "Knowledge": "knowledge_tricks",
    "Movement": "movement_tricks",
    "Combat": "combat_tricks",
    "Pseudo": "pseudo_wave",
    "IBJ": "infinite_bomb_jump",
    "WBJ": "water_bomb_jump",
    "WSJ": "water_space_jump",
    "SWJ": "single_wall_wall_jump",
    "Slide": "slide_jump",
    "Speedbooster": "speedbooster_conservation",
    "Walljump": "wall_jump_tricks",
    "Suitless": "heat_cold_runs",
    "RGrapple": "reverse_grapple_block",
    "DBoost": "damage_boost",
    "FrozenEnemy": "stand_on_frozen_enemy",
    "GrappleMovement": "grapple_movement",
    "CrossSkip": "cross_bomb_skip",
    "TunnelSlope": "climb_sloped_tunnels",
    "ShortBoost": "short_boost",
    "DiffusionAbuse": "diffusion_abuse",
    "FlashSkip": "flash_shift_skip",
    "DBJ": "diagonal_bomb_jump",
    "LedgeWarp": "ledge_warp",
    "CBL": "cross_bomb_launch",
    "FloorClip": "floor_clip",
    "SlopeClimb": "climb_sloped_surfaces",
}

TRICK_DISPLAY: Dict[str, str] = {
    "Knowledge": "Knowledge",
    "Movement": "Movement",
    "Combat": "Combat",
    "Pseudo": "Pseudo Wave",
    "IBJ": "Infinite Bomb Jump",
    "WBJ": "Water Bomb Jump",
    "WSJ": "Water Space Jump",
    "SWJ": "Single Wall Jump",
    "Slide": "Slide Jump",
    "Speedbooster": "Speed Booster Conservation",
    "Walljump": "Wall Jump",
    "Suitless": "Heat/Cold Runs",
    "RGrapple": "Reverse Grapple Block",
    "DBoost": "Damage Boost",
    "FrozenEnemy": "Stand on Frozen Enemy",
    "GrappleMovement": "Grapple Movement",
    "CrossSkip": "Cross Bomb Skip",
    "TunnelSlope": "Climb Sloped Tunnels",
    "ShortBoost": "Short Boost",
    "DiffusionAbuse": "Diffusion Abuse",
    "FlashSkip": "Flash Shift Skip",
    "DBJ": "Diagonal Bomb Jump",
    "LedgeWarp": "Ledge Warp",
    "CBL": "Cross Bomb Launch",
    "FloorClip": "Floor Clip",
    "SlopeClimb": "Climb Sloped Surfaces",
}

TRICK_LEVEL_LABELS: Dict[int, str] = {
    1: "Beginner",
    2: "Intermediate",
    3: "Advanced",
    4: "Expert",
    5: "Ludicrous",
}










PROGRESSIVE_EXPAND: Dict[str, Tuple[str, ...]] = {
    "Progressive Beam": ("Wide Beam", "Plasma Beam", "Wave Beam"),
    "Progressive Charge Beam": ("Charge Beam", "Diffusion Beam"),
    "Progressive Missiles": ("Super Missile", "Ice Missile"),
    "Progressive Bombs": ("Bomb", "Cross Bomb"),
    "Progressive Suit": ("Varia Suit", "Gravity Suit"),
    "Progressive Spin": ("Spin Boost", "Space Jump"),
}


ITEM_SHORT_TO_AP: Dict[str, Optional[str]] = {
    "Nothing": None,
    "Power": None,
    "Wide": "Wide Beam",
    "Plasma": "Plasma Beam",
    "Wave": "Wave Beam",
    "Hyper": None,
    "Charge": "Charge Beam",
    "Diffusion": "Diffusion Beam",
    "Grapple": "Grapple Beam",
    "MissileLauncher": None,
    "Supers": "Super Missile",
    "Ice": "Ice Missile",
    "Storm": "Storm Missile",
    "Cloak": "Phantom Cloak",
    "Flash": "Flash Shift",
    "Pulse": "Pulse Radar",
    "PowerSuit": None,
    "Varia": "Varia Suit",
    "Gravity": "Gravity Suit",
    "HyperSuit": None,
    "Morph": "Morph Ball",
    "Bomb": "Bomb",
    "Cross": "Cross Bomb",
    "MainPB": "Power Bomb",
    "Magnet": "Spider Magnet",
    "Speed": "Speed Booster",
    "Spin": "Spin Boost",
    "Space": "Space Jump",
    "Screw": "Screw Attack",
    "ETank": "Energy Tank",
    "EFragment": "Energy Part",
    "MissileAmmo": "__missile_ammo__",
    "PBAmmo": "__pb_ammo__",
    "Slide": None,
    "Metroidnization": None,
    "FlashUpgrade": "Flash Shift Upgrade",
    "SpeedBoostUpgrade": "Speed Booster Upgrade",

    "Artifact1": "Metroid DNA",
    "Artifact2": "Metroid DNA",
    "Artifact3": "Metroid DNA",
    "Artifact4": "Metroid DNA",
    "Artifact5": "Metroid DNA",
    "Artifact6": "Metroid DNA",
    "Artifact7": "Metroid DNA",
    "Artifact8": "Metroid DNA",
    "Artifact9": "Metroid DNA",
    "Artifact10": "Metroid DNA",
    "Artifact11": "Metroid DNA",
    "Artifact12": "Metroid DNA",

    "Radar": "Pulse Radar",
    "VariaSuit": "Varia Suit",
    "GravitySuit": "Gravity Suit",
    "CrossBomb": "Cross Bomb",
    "PowerBomb": "Power Bomb",
    "SpiderMagnet": "Spider Magnet",
    "SpeedBooster": "Speed Booster",
    "SpinBoost": "Spin Boost",
    "SpaceJump": "Space Jump",
    "ScrewAttack": "Screw Attack",
    "Missile": "__missile_ammo__",
    "PowerBombAmmo": "__pb_ammo__",
    "Energy": "__energy__",
    "WaterNoBreath": None,
    "LavaNoBreath": None,
    "Shoot": None,
    "FreeMelee": None,
    "Omega": "Omega Cannon",
    "OmegaStream": "Omega Stream Beam",
}


class DreadLogic:
    """Per-player Randovania graph evaluator."""

    def __init__(self, world: "MetroidBreadWorld"):
        self.world = world
        self.player = world.player
        logic_path = Path(__file__).resolve().parents[1] / "logic_database"
        self.parser = RandovaniaLogicParser(str(logic_path))
        self.parser.load_database()

        start = self.parser.header["starting_location"]
        self.starting_node = (start["region"], start["area"], start["node"])



        self._reachable_cache: Dict[Tuple[FrozenSet[str], bool], Set[NodeId]] = {}

        self._compiled: Dict[int, Any] = {}
        self._trick_levels: Dict[str, int] = {}
        self._panel_inv_cache: Dict[FrozenSet[str], FrozenSet[str]] = {}
        self._link_cache: Dict[Tuple[FrozenSet[str], bool], Tuple[Dict[NodeId, list], Dict[NodeId, list]]] = {}

        self._adj: Dict[NodeId, list] = {}
        self._rev_adj: Optional[Dict[NodeId, list]] = None

        self._build_adjacency()

        from .native_graph import event_nodes
        self._event_items = {node: EVENT_RESOURCE_TO_ITEM.get(event, "Event resource:" + event)
                             for event, nodes in event_nodes(self.parser).items() for node in nodes}

        self.pickup_nodes: Dict[str, NodeId] = {}
        for region, area, node, _idx in self.parser.get_pickup_locations():
            name = f"{region} - {area} - {node}"
            self.pickup_nodes[name] = (region, area, node)

    def _build_adjacency(self):
        from .native_graph import normalize_requirement, node_dependencies
        self.temporal_events = set()
        for region, data in self.parser.regions.items():
            for area, area_data in data["areas"].items():
                for name in area_data["nodes"]:
                    source = (region, area, name)
                    self._adj[source] = [((r, a, n), normalize_requirement(
                        self.parser, req, temporal=self.temporal_events))
                        for r, a, n, req in self.parser.get_node_connections(*source)]
        for source, edges in self._adj.items():
            for target, req in edges:
                if target not in self._adj:
                    raise ValueError(f"Broken database connection: {source} -> {target}")
        self._compile_requirements()
        self._visit_dependencies = set().union(*(node_dependencies(req)
            for edges in self._adj.values() for _, req in edges))
        self._rev_adj = None
        self.clear_cache()


    def _ensure_reverse(self) -> Dict[NodeId, list]:
        if self._rev_adj is not None:
            return self._rev_adj
        rev: Dict[NodeId, list] = {}
        for src, edges in self._adj.items():
            for tgt, req in edges:
                rev.setdefault(tgt, []).append((src, req))
        self._rev_adj = rev
        return rev

    def set_starting_node(self, node: NodeId) -> None:
        self.starting_node = node
        self._reachable_cache.clear()

    def rebuild_graph(self):
        if getattr(self, "_generation_frozen", False):
            raise RuntimeError("Cannot change a seed graph after creating AP regions")
        self._adj.clear()
        self._build_adjacency()



    def inventory_from_counts(self, counts: Dict[str, int]) -> FrozenSet[str]:
        """Build BFS inventory from item-name â†’ count (tracker / client use)."""
        owned: Set[str] = set()


        for prog, parts in PROGRESSIVE_EXPAND.items():
            count = int(counts.get(prog, 0) or 0)
            for i, part in enumerate(parts):
                if count > i:
                    owned.add(part)

        from worlds.metroid_bread.Items import item_table
        from worlds.metroid_bread.Events import event_item_table

        for name in item_table:
            if name in PROGRESSIVE_EXPAND:
                continue
            if int(counts.get(name, 0) or 0) > 0:
                owned.add(name)
                owned.add(f"Count:{name}:{int(counts[name])}")
        for name in event_item_table:
            if int(counts.get(name, 0) or 0) > 0:
                owned.add(name)


        from worlds.metroid_bread.logic.flash_shift import logical_ability_and_chains, plan_from_options

        fs_plan = plan_from_options(self.world.options)
        has_flash, chains = logical_ability_and_chains(counts, fs_plan)
        if has_flash:
            owned.add("Flash Shift")
        if chains > 0 or int(counts.get("Flash Shift Upgrade", 0) or 0) > 0:
            owned.add("Flash Shift Upgrade")
        owned.add(f"__flash_upgrade_{int(chains)}__")


        start_missiles = 15
        try:
            start_missiles = int(self.world.options.starting_missiles.value)
        except Exception:
            start_missiles = 15
        mt_per = 2
        try:
            mt_per = int(self.world.options.missile_tank_ammo.value)
        except Exception:
            mt_per = 2
        mp_per = 10
        try:
            mp_per = int(self.world.options.missile_plus_tank_ammo.value)
        except Exception:
            mp_per = 10
        missiles = (
            start_missiles
            + int(counts.get("Missile Tank", 0) or 0) * mt_per
            + int(counts.get("Missile+ Tank", 0) or 0) * mp_per
        )

        if int(counts.get("Missile Launcher", 0) or 0) > 0:
            missiles += 15
        owned.add(f"__missile_ammo_{int(missiles)}__")
        if missiles > 0:
            owned.add("__missiles__")

        start_pb = 0
        try:
            start_pb = int(self.world.options.starting_power_bombs.value)
        except Exception:
            start_pb = 0
        pb_per = 1
        try:
            pb_per = int(self.world.options.power_bomb_tank_ammo.value)
        except Exception:
            pb_per = 1
        pb = int(counts.get("Power Bomb Tank", 0) or 0) * pb_per + (
            start_pb + 2 if int(counts.get("Power Bomb", 0) or 0) > 0 else 0
        )
        pb = pb if int(counts.get("Power Bomb", 0) or 0) > 0 else 0
        owned.add(f"__pb_ammo_{pb}__")
        if pb > 0:
            owned.add("__pb_ammo__")
        ept = 100
        try:
            ept = max(1, int(self.world.options.energy_per_tank.value))
        except Exception:
            ept = 100
        parts = int(counts.get("Energy Part", 0) or 0)
        if not self._option_enabled("immediate_energy_parts"):
            parts = (parts // 4) * 4
        energy = (
            (ept - 1)
            + int(counts.get("Energy Tank", 0) or 0) * ept
            + parts * (ept / 4)
        )
        owned.add(f"__energy_{int(energy)}__")
        owned.add("__energy__")

        dna = int(counts.get("Metroid DNA", 0) or 0)
        if dna:
            owned.add("Metroid DNA")
            owned.add(f"__dna_{dna}__")

        return frozenset(owned)

    def inventory_from_state(self, state: CollectionState) -> FrozenSet[str]:
        """Normalized set of logical capability / event names for BFS caching."""
        player = self.player
        signature = tuple(sorted(state.prog_items[player].items()))
        cache = getattr(state, "_dread_inventories", None)
        if cache is None:
            cache = state._dread_inventories = {}
        previous = cache.get(player)
        if previous is not None and previous[0] == signature:
            return previous[1]
        from worlds.metroid_bread.Items import item_table
        from worlds.metroid_bread.Events import event_item_table

        counts: Dict[str, int] = {}
        for prog in PROGRESSIVE_EXPAND:
            counts[prog] = state.count(prog, player)
        for name in item_table:
            if name in PROGRESSIVE_EXPAND:
                continue
            if state.has(name, player):
                counts[name] = state.count(name, player)
        for name in event_item_table:
            if state.has(name, player):
                counts[name] = state.count(name, player)
        result = self.inventory_from_counts(counts)
        cache[player] = (signature, result)
        return result

    def reachable_pickup_names(
        self,
        counts: Dict[str, int],
        *,
        exclude_auto_events: Optional[AbstractSet[str]] = None,
    ) -> list[str]:
        """Location names currently in-logic for the given inventory counts."""
        inv = self.inventory_from_counts(counts)
        nodes = self.get_reachable_nodes(inv, exclude_auto_events=exclude_auto_events)
        return sorted(name for name, node in self.pickup_nodes.items() if node in nodes)

    def reachable_areas(
        self,
        counts: Dict[str, int],
        *,
        exclude_auto_events: Optional[AbstractSet[str]] = None,
    ) -> Set[Tuple[str, str]]:
        """Unique (region, area) pairs reachable with the given inventory."""
        inv = self.inventory_from_counts(counts)
        nodes = self.get_reachable_nodes(inv, exclude_auto_events=exclude_auto_events)
        areas: Set[Tuple[str, str]] = {
            (self.starting_node[0], self.starting_node[1])
        }
        for region, area, _node in nodes:
            areas.add((region, area))
        return areas

    def trick_level(self, trick_short: str) -> int:

        if getattr(self, "_ignore_tricks", False):
            return 99
        cached = self._trick_levels.get(trick_short)
        if cached is not None:
            return cached
        opt_name = TRICK_TO_OPTION.get(trick_short)
        if not opt_name:
            self._trick_levels[trick_short] = 0
            return 0
        opt = getattr(self.world.options, opt_name, None)
        if opt is None:
            self._trick_levels[trick_short] = 0
            return 0
        level = int(opt.value)
        self._trick_levels[trick_short] = level
        return level



    def evaluate_requirement(self, req, inventory: FrozenSet[str]) -> bool:
        if not req or not isinstance(req, dict):
            return True
        fn = self._compiled.get(id(req))
        if fn is not None:
            return fn(inventory)
        return self._eval_requirement(req, inventory)

    def _compile_requirements(self) -> None:
        """Turn each graph requirement into a direct inventory check."""
        self._compiled = {}
        self._compiled_refs = {}
        for edges in self._adj.values():
            for _target, req in edges:
                self._compile_req(req)

    def _compile_req(self, req):
        if not isinstance(req, dict):
            return lambda inv: True
        key = id(req)
        self._compiled_refs[key] = req
        existing = self._compiled.get(key)
        if existing is not None:
            return existing

        self._compiled[key] = lambda inv: True
        fn = self._compile_req_body(req)
        self._compiled[key] = fn
        return fn

    def _compile_req_body(self, req):
        req_type = req.get("type")
        if req_type in (None, "trivial"):
            return lambda inv: True
        if req_type == "impossible":
            return lambda inv: False
        if req_type == "node":
            from .native_graph import visited_token, node_dependencies
            token = visited_token(next(iter(node_dependencies(req))))
            return lambda inv: token in inv
        if req_type == "resource":
            data = req.get("data") or {}
            rtype = data.get("type")
            rname = data.get("name")
            amount = int(data.get("amount", 1))
            negate = bool(data.get("negate", False))

            def check(inv, rtype=rtype, rname=rname, amount=amount, negate=negate):
                ok = self._resource_ok(rtype, rname, amount, inv)
                return (not ok) if negate else ok

            return check
        if req_type == "template":
            tmpl = self.parser.templates.get(req.get("data"))
            if not tmpl:
                raise ValueError(f"Unknown template: {req.get('data')}")
            inner = tmpl.get("requirement") if isinstance(tmpl, dict) else tmpl
            return self._compile_req(inner)
        if req_type == "and":
            parts = [
                self._compile_req(item)
                for item in ((req.get("data") or {}).get("items") or [])
            ]
            return lambda inv, parts=parts: all(part(inv) for part in parts)
        if req_type == "or":
            parts = [
                self._compile_req(item)
                for item in ((req.get("data") or {}).get("items") or [])
            ]
            if not parts:
                return lambda inv: False
            return lambda inv, parts=parts: any(part(inv) for part in parts)
        raise ValueError(f"Unsupported requirement: {req}")

    def _eval_requirement(self, req, inventory: FrozenSet[str]) -> bool:
        if not req:
            return True
        if not isinstance(req, dict):
            return True

        req_type = req.get("type")
        if req_type == "trivial":
            return True
        if req_type == "impossible":
            return False
        if req_type == "node":
            from .native_graph import visited_token, node_dependencies
            return visited_token(next(iter(node_dependencies(req)))) in inventory

        if req_type == "resource":
            data = req.get("data") or {}
            rtype = data.get("type")
            rname = data.get("name")
            amount = int(data.get("amount", 1))
            negate = bool(data.get("negate", False))
            ok = self._resource_ok(rtype, rname, amount, inventory)
            return (not ok) if negate else ok

        if req_type == "template":
            tname = req.get("data")
            tmpl = self.parser.templates.get(tname)
            if not tmpl:
                raise ValueError(f"Unknown template: {tname}")
            inner = tmpl.get("requirement") if isinstance(tmpl, dict) else tmpl
            return self.evaluate_requirement(inner, inventory)

        if req_type == "and":
            items = (req.get("data") or {}).get("items") or []
            return all(self.evaluate_requirement(i, inventory) for i in items)

        if req_type == "or":
            items = (req.get("data") or {}).get("items") or []
            if not items:
                return False
            return any(self.evaluate_requirement(i, inventory) for i in items)

        raise ValueError(f"Unsupported requirement: {req}")

    def _resource_ok(self, rtype: str, rname: str, amount: int, inventory: FrozenSet[str]) -> bool:
        if rtype == "items":
            if rname.startswith("Artifact"):
                required = 0
                try:
                    required = int(self.world.options.required_dna.value)
                except Exception:
                    required = 0
                if required <= 0:
                    return True
                try:
                    art_index = int(rname.replace("Artifact", ""))
                except ValueError:
                    art_index = amount

                if art_index > required:
                    return True
                dna_count = 0
                for token in inventory:
                    if token.startswith("__dna_") and token.endswith("__"):
                        try:
                            dna_count = max(dna_count, int(token[len("__dna_"):-2]))
                        except ValueError:
                            pass
                return dna_count >= art_index

            if rname not in ITEM_SHORT_TO_AP:
                return False
            ap = ITEM_SHORT_TO_AP[rname]
            if ap is None:
                return True
            if ap == "__pb_ammo__":
                return any(t != "__pb_ammo__" and t.startswith("__pb_ammo_") and t.endswith("__")
                           and int(t[10:-2]) >= amount for t in inventory)
            if ap == "__missile_ammo__":
                best = 0
                for token in inventory:
                    if token.startswith("__missile_ammo_") and token.endswith("__"):
                        try:
                            best = max(best, int(token[len("__missile_ammo_"):-2]))
                        except ValueError:
                            pass

                if best == 0 and "__missiles__" in inventory:
                    best = 1
                return best >= amount
            if ap == "__energy__":
                return self._current_energy(inventory) >= amount
            if ap == "Flash Shift Upgrade":
                if amount <= 1:
                    return "Flash Shift Upgrade" in inventory or any(
                        t.startswith("__flash_upgrade_") and t.endswith("__")
                        for t in inventory
                    )
                best = 0
                for token in inventory:
                    if token.startswith("__flash_upgrade_") and token.endswith("__"):
                        try:
                            best = max(best, int(token[len("__flash_upgrade_"):-2]))
                        except ValueError:
                            pass
                return best >= amount
            if amount <= 1:
                return ap in inventory
            prefix = f"Count:{ap}:"
            return any(token.startswith(prefix) and int(token[len(prefix):]) >= amount for token in inventory)

        if rtype == "events":
            if rname == "ElunReleaseX" and self._option_enabled("x_starts_released"):
                return True
            return EVENT_RESOURCE_TO_ITEM.get(rname, "Event resource:" + rname) in inventory

        if rtype == "tricks":
            return self.trick_level(rname) >= amount

        if rtype == "damage":
            return self._damage_ok(rname, amount, inventory)

        if rtype == "misc":
            return self._misc_ok(rname)

        return False

    def _option_enabled(self, name: str) -> bool:
        opt = getattr(self.world.options, name, None)
        if opt is None:
            return False
        try:
            return int(opt.value) > 0
        except Exception:
            return bool(getattr(opt, "value", False))

    def _misc_ok(self, rname: str) -> bool:
        """RDV misc resources gate optional patches (e.g. NerfPowerBombs)."""
        if rname in MISC_ALWAYS_ON:
            return True



        if rname == "DoorLocks":
            return self._option_enabled("door_lock_rando") or self._option_enabled(
                "randovania_door_rando"
            )
        opt_name = MISC_TO_OPTION.get(rname)
        if not opt_name:
            return False
        return self._option_enabled(opt_name)

    def _current_energy(self, inventory: FrozenSet[str]) -> int:
        """Collected max HP. Numeric ``__energy_N__`` wins; 99 if none is present.

        Matches RDV's starting energy of ``energy_per_tank - 1`` plus tanks and
        parts (see ``inventory_from_counts``). A legacy inventory that only has
        the ``__energy__`` flag is treated as base 99 HP.
        """
        best: Optional[int] = None
        for token in inventory:
            if not token.startswith("__energy_") or not token.endswith("__") or token == "__energy__":
                continue
            try:
                value = int(token[len("__energy_"):-2])
            except ValueError:
                continue
            best = value if best is None else max(best, value)
        return 99 if best is None else best

    def _env_damage_taken(self, name, amount, inventory):
        if name not in ("Heat", "Cold", "Lava"):
            return None
        return self._database_damage_taken(name, amount, inventory)

    def _database_damage_taken(self, name, amount, inventory):
        if name not in self.parser.resources["damage"]:
            raise ValueError(f"Unknown damage resource: {name}")
        multiplier = 1.0
        for row in self.parser.resources.get("damage_reductions", []):
            if row["name"] != name:
                continue
            for reduction in row["reductions"]:
                if self._resource_ok("items", reduction["name"], 1, inventory):
                    multiplier = min(multiplier, float(reduction["multiplier"]))
        return float(amount) * multiplier

    def _min_energy_to_survive(self, taken: float) -> int:
        """Smallest integer HP that stays strictly above ``taken`` (RDV ``health <= 0`` fails)."""
        if taken <= 0.0:
            return 1
        return int(taken) + 1

    def _damage_ok(self, name, amount, inventory):
        return self._current_energy(inventory) > self._database_damage_taken(name, amount, inventory)



    def _links(self, inventory: FrozenSet[str]):
        """Open forward and reverse edges for this inventory, computed once."""
        key = (inventory, bool(getattr(self, "_ignore_tricks", False)))
        cached = self._link_cache.get(key)
        if cached is not None:
            return cached
        fwd: Dict[NodeId, list] = {}
        rev: Dict[NodeId, list] = {}
        for src, edges in self._adj.items():
            outs = []
            for target, req in edges:
                fn = self._compiled.get(id(req))
                ok = fn(inventory) if fn is not None else self.evaluate_requirement(req, inventory)
                if ok:
                    outs.append(target)
                    rev.setdefault(target, []).append(src)
            if outs:
                fwd[src] = outs
        pair = (fwd, rev)
        if len(self._link_cache) > 4096:
            self._link_cache.clear()
        self._link_cache[key] = pair
        return pair

    def _bfs_once(
        self,
        inventory: FrozenSet[str],
        start: NodeId | AbstractSet[NodeId],
    ) -> Set[NodeId]:
        """Expand from one node or a seed set (multi-source)."""
        if isinstance(start, (set, frozenset, list, deque)):
            seeds: Iterable[NodeId] = start
        else:
            seeds = (start,)  # type: ignore[assignment]
        fwd, _rev = self._links(inventory)
        reachable: Set[NodeId] = set(seeds)
        queue: deque[NodeId] = deque(reachable)
        while queue:
            current = queue.popleft()
            for target in fwd.get(current, ()):
                if target in reachable:
                    continue
                reachable.add(target)
                queue.append(target)
        return reachable

    def _nodes_that_can_reach(self, goal: NodeId, inventory: FrozenSet[str]) -> Set[NodeId]:
        """Nodes with a satisfied path to ``goal`` (escape back toward the start)."""
        return self._nodes_that_can_reach_any((goal,), inventory)

    def _nodes_that_can_reach_any(
        self,
        goals: Iterable[NodeId],
        inventory: FrozenSet[str],
    ) -> Set[NodeId]:
        """Nodes with a satisfied path to any goal (start component or main roam)."""
        _fwd, rev = self._links(inventory)
        found: Set[NodeId] = set(goals)
        queue: deque[NodeId] = deque(found)
        while queue:
            current = queue.popleft()
            for src in rev.get(current, ()):
                if src in found:
                    continue
                found.add(src)
                queue.append(src)
        return found









    def get_reachable_nodes(self, inventory, start=None, collect_events=True,
                            exclude_auto_events=None):
        start = start or self.starting_node
        exclude = frozenset(exclude_auto_events or ())
        key = (inventory, start, collect_events, exclude, bool(getattr(self, "_ignore_tricks", False)))
        if key in self._reachable_cache:
            return self._reachable_cache[key]
        inv = set(inventory)
        while True:
            reachable = self._bfs_once(frozenset(inv), start)
            additions = {item for node, item in self._event_items.items()
                         if node in reachable and item not in inv and item not in exclude}
            from .native_graph import visited_token
            additions.update(visited_token(node) for node in self._visit_dependencies & reachable
                             if visited_token(node) not in inv)
            if not collect_events or not additions:
                break
            inv.update(additions)
        if len(self._reachable_cache) > 8192:
            self._reachable_cache.clear()
        self._reachable_cache[key] = reachable
        return reachable

    def can_reach_node(self, node: NodeId, state: CollectionState) -> bool:
        inv = self.inventory_from_state(state)
        return node in self.get_reachable_nodes(inv)

    def can_reach_location_name(self, location_name: str, state: CollectionState) -> bool:
        node = self.pickup_nodes.get(location_name)
        if node is None:

            parts = location_name.split(" - ", 2)
            if len(parts) == 3:
                node = (parts[0], parts[1], parts[2])
            else:
                return False
        return self.can_reach_node(node, state)

    def clear_cache(self) -> None:
        self._reachable_cache.clear()
        self._link_cache.clear()



    def node_for_location(self, location_name: str) -> Optional[NodeId]:
        node = self.pickup_nodes.get(location_name)
        if node is not None:
            return node
        parts = location_name.split(" - ", 2)
        if len(parts) == 3:
            candidate = (parts[0], parts[1], parts[2])
            if candidate in self._adj:
                return candidate
        return None

    def _reverse_adj(self) -> Dict[NodeId, list]:
        if self._rev_adj is not None:
            return self._rev_adj
        rev: Dict[NodeId, list] = {}
        for src, edges in self._adj.items():
            for tgt, req in edges:
                rev.setdefault(tgt, []).append((src, req))
        self._rev_adj = rev
        return rev

    def _item_fact_label(self, rname: str, amount: int) -> Optional[str]:
        if rname.startswith("Artifact"):
            return "Metroid DNA" if amount <= 1 else f"Metroid DNA (Ã—{amount})"
        if rname not in ITEM_SHORT_TO_AP:
            return None
        ap = ITEM_SHORT_TO_AP[rname]
        if ap is None:
            return None
        if ap == "__missile_ammo__":
            return "Missiles" if amount <= 1 else f"Missiles (Ã—{amount})"
        if ap == "__pb_ammo__":
            return "Power Bombs" if amount <= 1 else f"Power Bombs (Ã—{amount})"
        if ap == "__energy__":
            return f"Energy ({amount})"
        if ap == "Flash Shift Upgrade":
            return "Flash Shift Upgrade" if amount <= 1 else f"Flash Shift chains (Ã—{amount})"
        if ap == "Metroid DNA":
            return "Metroid DNA" if amount <= 1 else f"Metroid DNA (Ã—{amount})"
        return ap

    def _trick_fact_label(self, rname: str, amount: int) -> str:
        name = TRICK_DISPLAY.get(rname, rname)
        level = TRICK_LEVEL_LABELS.get(int(amount), str(amount))
        return f"{name} ({level})"

    def _event_fact_label(self, rname: str) -> Optional[str]:
        item = EVENT_RESOURCE_TO_ITEM.get(rname)
        if not item:
            return None
        if item.startswith("Event - "):
            return item[8:]
        return item

    def _add_unique(self, bucket: list, seen: Set[str], label: Optional[str]) -> None:
        if not label or label in seen:
            return
        seen.add(label)
        bucket.append(label)

    def _note_env_damage(
        self,
        name: str,
        amount: int,
        inventory: FrozenSet[str],
        items: list,
        seen_items: Set[str],
        *,
        missing: bool,
    ) -> bool:
        """Record suit immunity or the HP a Heat/Cold/Lava edge actually costs.

        The Suitless trick is a sibling resource and is recorded there, at the
        level that edge asks for. This does not invent an extra trick floor.
        """
        taken = self._env_damage_taken(name, amount, inventory)
        if taken is None:
            return False
        has_varia = "Varia Suit" in inventory
        has_grav = "Gravity Suit" in inventory
        if name == "Heat":
            if has_varia:
                if not missing:
                    self._add_unique(items, seen_items, "Varia Suit")
            elif has_grav:
                if not missing:
                    self._add_unique(items, seen_items, "Gravity Suit")
            elif missing:
                self._add_unique(items, seen_items, "Varia Suit")
        elif name in ("Cold", "Lava"):
            if has_grav:
                if not missing:
                    self._add_unique(items, seen_items, "Gravity Suit")
            elif missing:
                self._add_unique(items, seen_items, "Gravity Suit")
            if has_varia and taken > 0.0 and not missing:
                self._add_unique(items, seen_items, "Varia Suit")
        if taken > 0.0:
            self._add_unique(
                items,
                seen_items,
                self._item_fact_label("Energy", self._min_energy_to_survive(taken)),
            )
        return True

    def _collect_damage_used(
        self,
        name: str,
        amount: int,
        inventory: FrozenSet[str],
        items: list,
        tricks: list,
        seen_items: Set[str],
        seen_tricks: Set[str],
    ) -> None:
        if self._note_env_damage(name, amount, inventory, items, seen_items, missing=False):
            return
        if name == "Damage":
            if self.trick_level("Combat") >= 1:
                self._add_unique(tricks, seen_tricks, self._trick_fact_label("Combat", 1))
            else:
                self._add_unique(items, seen_items, self._item_fact_label("Energy", amount))
            return
        if name == "OOB" and self.trick_level("FloorClip") >= 1:
            self._add_unique(tricks, seen_tricks, self._trick_fact_label("FloorClip", 1))

    def _collect_damage_missing(
        self,
        name: str,
        amount: int,
        inventory: FrozenSet[str],
        items: list,
        tricks: list,
        events: list,
        seen_items: Set[str],
        seen_tricks: Set[str],
        seen_events: Set[str],
    ) -> None:
        if self._damage_ok(name, amount, inventory):
            return
        if self._note_env_damage(name, amount, inventory, items, seen_items, missing=True):
            return
        if name == "Damage":
            self._add_unique(items, seen_items, self._item_fact_label("Energy", amount))
            if self.trick_level("Combat") >= 1:
                self._add_unique(tricks, seen_tricks, self._trick_fact_label("Combat", 1))
            return
        if name == "OOB" and self.trick_level("FloorClip") >= 1:
            self._add_unique(tricks, seen_tricks, self._trick_fact_label("FloorClip", 1))

    def _collect_used_facts(
        self,
        req,
        inventory: FrozenSet[str],
        items: list,
        tricks: list,
        seen_items: Set[str],
        seen_tricks: Set[str],
    ) -> None:
        if not req or not isinstance(req, dict):
            return
        if not self.evaluate_requirement(req, inventory):
            return
        req_type = req.get("type")
        if req_type in (None, "trivial", "impossible"):
            return
        if req_type == "template":
            tname = req.get("data")
            tmpl = self.parser.templates.get(tname)
            if not tmpl:
                return
            inner = tmpl.get("requirement") if isinstance(tmpl, dict) else tmpl
            self._collect_used_facts(inner, inventory, items, tricks, seen_items, seen_tricks)
            return
        if req_type == "and":
            for child in (req.get("data") or {}).get("items") or []:
                self._collect_used_facts(child, inventory, items, tricks, seen_items, seen_tricks)
            return
        if req_type == "or":
            children = (req.get("data") or {}).get("items") or []
            satisfied = [c for c in children if self.evaluate_requirement(c, inventory)]
            if not satisfied:
                return

            def _or_score(child) -> Tuple[int, int]:
                ci: list = []
                ct: list = []
                self._collect_used_facts(child, inventory, ci, ct, set(), set())
                return (len(ct), len(ci))

            best = min(satisfied, key=_or_score)
            self._collect_used_facts(best, inventory, items, tricks, seen_items, seen_tricks)
            return
        if req_type != "resource":
            return
        data = req.get("data") or {}
        if bool(data.get("negate", False)):
            return
        rtype = data.get("type")
        rname = data.get("name")
        amount = int(data.get("amount", 1))
        if rtype == "items":
            self._add_unique(items, seen_items, self._item_fact_label(rname, amount))
        elif rtype == "tricks":
            if self.trick_level(rname) >= amount:
                self._add_unique(tricks, seen_tricks, self._trick_fact_label(rname, amount))
        elif rtype == "damage":
            self._collect_damage_used(
                rname, amount, inventory, items, tricks, seen_items, seen_tricks
            )

    def _empty_need_group(self) -> Dict[str, list]:
        return {"items": [], "tricks": [], "events": []}

    def _merge_need_groups(self, left: Dict[str, list], right: Dict[str, list]) -> Dict[str, list]:
        out = self._empty_need_group()
        for key in ("items", "tricks", "events"):
            seen: Set[str] = set()
            for label in list(left.get(key) or []) + list(right.get(key) or []):
                self._add_unique(out[key], seen, label)
        return out

    def _group_nonempty(self, group: Dict[str, list]) -> bool:
        return bool(group.get("items") or group.get("tricks") or group.get("events"))

    def _missing_groups(self, req, inventory: FrozenSet[str]) -> list:
        if not req or not isinstance(req, dict):
            return []
        if self.evaluate_requirement(req, inventory):
            return []
        req_type = req.get("type")
        if req_type == "impossible":
            return [{"items": [], "tricks": [], "events": ["Impossible in this seed"]}]
        if req_type == "template":
            tname = req.get("data")
            tmpl = self.parser.templates.get(tname)
            if not tmpl:
                return []
            inner = tmpl.get("requirement") if isinstance(tmpl, dict) else tmpl
            return self._missing_groups(inner, inventory)
        if req_type == "and":
            groups = [self._empty_need_group()]
            for child in (req.get("data") or {}).get("items") or []:
                child_groups = self._missing_groups(child, inventory)
                if not child_groups:
                    continue
                groups = [self._merge_need_groups(g, cg) for g in groups for cg in child_groups]
            return [g for g in groups if self._group_nonempty(g)]
        if req_type == "or":
            groups = []
            for child in (req.get("data") or {}).get("items") or []:
                groups.extend(self._missing_groups(child, inventory))
            return [g for g in groups if self._group_nonempty(g)]
        if req_type != "resource":
            return []
        data = req.get("data") or {}
        if bool(data.get("negate", False)):
            return []
        rtype = data.get("type")
        rname = data.get("name")
        amount = int(data.get("amount", 1))
        items: list = []
        tricks: list = []
        events: list = []
        seen_items: Set[str] = set()
        seen_tricks: Set[str] = set()
        seen_events: Set[str] = set()
        if rtype == "items":
            if not self._resource_ok(rtype, rname, amount, inventory):
                self._add_unique(items, seen_items, self._item_fact_label(rname, amount))
        elif rtype == "tricks":
            have = self.trick_level(rname)
            if have >= 1 and have < amount:
                self._add_unique(tricks, seen_tricks, self._trick_fact_label(rname, amount))
        elif rtype == "events":
            if not self._resource_ok(rtype, rname, amount, inventory):
                self._add_unique(events, seen_events, self._event_fact_label(rname))
        elif rtype == "damage":
            self._collect_damage_missing(
                rname,
                amount,
                inventory,
                items,
                tricks,
                events,
                seen_items,
                seen_tricks,
                seen_events,
            )
        group = {"items": items, "tricks": tricks, "events": events}
        return [group] if self._group_nonempty(group) else []

    def _bfs_explain(
        self,
        inventory: FrozenSet[str],
        start: NodeId,
        exclude_auto_events: Optional[AbstractSet[str]] = None,
    ) -> Tuple[Set[NodeId], Dict[NodeId, NodeId], Dict[NodeId, object], Dict[NodeId, FrozenSet[str]]]:
        exclude = frozenset(exclude_auto_events or ())
        inv: Set[str] = set(inventory)
        reachable: Set[NodeId] = {start}
        parent: Dict[NodeId, NodeId] = {}
        edge_req: Dict[NodeId, object] = {}
        inv_at: Dict[NodeId, FrozenSet[str]] = {start: frozenset(inv)}

        def expand(current_inv: FrozenSet[str]) -> None:
            queue: deque[NodeId] = deque(reachable)
            while queue:
                current = queue.popleft()
                for target, requirement in self._adj.get(current, ()):
                    if target in reachable:
                        continue
                    if self.evaluate_requirement(requirement, current_inv):
                        reachable.add(target)
                        parent[target] = current
                        edge_req[target] = requirement
                        inv_at[target] = current_inv
                        queue.append(target)

        for _ in range(len(self._event_items) + 2):
            expand(frozenset(inv))
            gained = False
            for node, event_item in self._event_items.items():
                if event_item in exclude:
                    continue
                if node in reachable and event_item not in inv:
                    inv.add(event_item)
                    gained = True
            if not gained:
                break
        return reachable, parent, edge_req, inv_at

    def _path_nodes(self, target: NodeId, parent: Dict[NodeId, NodeId], start: NodeId) -> Optional[list]:
        if target != start and target not in parent:
            return None
        path = [target]
        seen: Set[NodeId] = {target}
        while path[-1] in parent:
            prev = parent[path[-1]]
            if prev in seen:
                break
            seen.add(prev)
            path.append(prev)
        path.reverse()
        if path[0] != start:
            return None
        return path

    def _first_blocker_req(
        self,
        target: NodeId,
        reachable: Set[NodeId],
        inventory: FrozenSet[str],
    ):
        if target in reachable:
            return None
        rev = self._reverse_adj()
        seen: Set[NodeId] = {target}
        queue: deque[NodeId] = deque([target])
        hop: Dict[NodeId, Tuple[NodeId, object]] = {}
        frontier = None
        while queue:
            node = queue.popleft()
            for pred, req in rev.get(node, ()):
                if pred in seen:
                    continue
                seen.add(pred)
                hop[pred] = (node, req)
                if pred in reachable:
                    frontier = pred
                    queue.clear()
                    break
                queue.append(pred)
        if frontier is None:
            return None
        cur = frontier
        guard = 0
        while cur != target and guard < 4096:
            guard += 1
            nxt, req = hop[cur]
            if not self.evaluate_requirement(req, inventory):
                return req
            cur = nxt
        return None

    def _via_areas(self, path: list) -> list:
        via: list = []
        seen: Set[str] = set()
        for region, area, _node in path:
            label = f"{region} - {area}"
            if label in seen:
                continue
            seen.add(label)
            via.append(label)
        return via

    def explain_location(
        self,
        location_name: str,
        counts: Dict[str, int],
        *,
        exclude_auto_events: Optional[AbstractSet[str]] = None,
    ) -> dict:
        """Items / enabled tricks used (or blocking) a check for the visualizer."""
        node = self.node_for_location(location_name)
        if node is None:
            return {
                "location": location_name,
                "in_logic": False,
                "items": [],
                "tricks": [],
                "events": [],
                "alternatives": [],
                "via": [],
                "error": f"Unknown location: {location_name}",
            }

        inv = self.inventory_from_counts(counts)
        reachable, parent, edge_req, inv_at = self._bfs_explain(
            inv, self.starting_node, exclude_auto_events=exclude_auto_events
        )
        in_logic = node in reachable
        items: list = []
        tricks: list = []
        events: list = []
        alternatives: list = []
        via: list = []

        if in_logic:
            path = self._path_nodes(node, parent, self.starting_node) or [self.starting_node]
            via = self._via_areas(path)
            seen_items: Set[str] = set()
            seen_tricks: Set[str] = set()
            for step in path[1:]:
                req = edge_req.get(step)
                step_inv = inv_at.get(step, inv)
                if req:
                    self._collect_used_facts(
                        req, step_inv, items, tricks, seen_items, seen_tricks
                    )
        else:
            blocker = self._first_blocker_req(node, reachable, inv)
            groups = self._missing_groups(blocker, inv) if blocker else []
            alternatives = groups
            if len(groups) == 1:
                items = list(groups[0].get("items") or [])
                tricks = list(groups[0].get("tricks") or [])
                events = list(groups[0].get("events") or [])
            elif len(groups) > 1:
                seen_items = set()
                seen_tricks = set()
                seen_events = set()
                for group in groups:
                    for label in group.get("items") or []:
                        self._add_unique(items, seen_items, label)
                    for label in group.get("tricks") or []:
                        self._add_unique(tricks, seen_tricks, label)
                    for label in group.get("events") or []:
                        self._add_unique(events, seen_events, label)

        return {
            "location": location_name,
            "in_logic": in_logic,
            "items": items,
            "tricks": tricks,
            "events": events,
            "alternatives": alternatives,
            "via": via,
            "error": "",
        }



    _PANEL_ABILITIES: Tuple[Tuple[str, Tuple[str, ...]], ...] = (
        ("Morph Ball", ("Morph Ball",)),
        ("Bomb", ("Bomb",)),
        ("Cross Bomb", ("Cross Bomb",)),
        ("Power Bomb", ("Power Bomb", "__pb_ammo__")),
        ("Spider Magnet", ("Spider Magnet",)),
        ("Charge Beam", ("Charge Beam",)),
        ("Diffusion Beam", ("Diffusion Beam",)),
        ("Wide Beam", ("Wide Beam",)),
        ("Plasma Beam", ("Plasma Beam",)),
        ("Wave Beam", ("Wave Beam",)),
        ("Grapple Beam", ("Grapple Beam",)),
        ("Super Missile", ("Super Missile",)),
        ("Ice Missile", ("Ice Missile",)),
        ("Storm Missile", ("Storm Missile",)),
        ("Phantom Cloak", ("Phantom Cloak",)),
        ("Flash Shift", ("Flash Shift",)),
        ("Pulse Radar", ("Pulse Radar",)),
        ("Varia Suit", ("Varia Suit",)),
        ("Gravity Suit", ("Gravity Suit",)),
        ("Speed Booster", ("Speed Booster",)),
        ("Spin Boost", ("Spin Boost",)),
        ("Space Jump", ("Space Jump",)),
        ("Screw Attack", ("Screw Attack",)),
        ("Flash Shift chains", ("__flash_upgrade_9__",)),
        ("Missiles", ("__missile_ammo_999__",)),
        ("Energy", ("__energy_9999__",)),
    )

    def _panel_base_inventory(self) -> FrozenSet[str]:
        """Gear the seed starts with, so it is not listed as a requirement."""
        inv = {"__missile_ammo_15__", "__energy_99__"}
        try:
            start_missiles = int(self.world.options.starting_missiles.value)
        except Exception:
            start_missiles = 15
        if start_missiles > 0:
            inv.add(f"__missile_ammo_{start_missiles}__")
        try:
            if int(self.world.options.start_with_pulse_radar.value) > 0:
                inv.add("Pulse Radar")
        except Exception:
            pass
        try:
            if int(self.world.options.starting_power_bombs.value) > 0:
                inv.add("Power Bomb")
                inv.add("__pb_ammo__")
        except Exception:
            pass
        return frozenset(inv)

    def _panel_inventory(self, labels: AbstractSet[str]) -> FrozenSet[str]:
        key = labels if isinstance(labels, frozenset) else frozenset(labels)
        cached = self._panel_inv_cache.get(key)
        if cached is not None:
            return cached
        inv = set(self._panel_base_inventory())
        token_of = {label: tokens for label, tokens in self._PANEL_ABILITIES}
        for label in key:
            inv.update(token_of.get(label, (label,)))
        frozen = frozenset(inv)
        self._panel_inv_cache[key] = frozen
        return frozen

    def _panel_help_labels(self, req, inventory: FrozenSet[str]) -> Set[str]:
        """Ability names that could satisfy a failing requirement."""
        found: Set[str] = set()
        if not isinstance(req, dict):
            return found
        req_type = req.get("type")
        if req_type in (None, "trivial", "impossible"):
            return found
        if req_type == "template":
            tmpl = self.parser.templates.get(req.get("data"))
            inner = tmpl.get("requirement") if isinstance(tmpl, dict) else tmpl
            return self._panel_help_labels(inner, inventory)
        if req_type == "and":
            for item in (req.get("data") or {}).get("items") or []:
                if not self.evaluate_requirement(item, inventory):
                    found |= self._panel_help_labels(item, inventory)
            return found
        if req_type == "or":
            items = (req.get("data") or {}).get("items") or []
            if any(self.evaluate_requirement(item, inventory) for item in items):
                return found
            for item in items:
                found |= self._panel_help_labels(item, inventory)
            return found
        if req_type != "resource":
            return found
        data = req.get("data") or {}
        if data.get("negate"):
            return found
        if self.evaluate_requirement(req, inventory):
            return found
        rtype = data.get("type")
        rname = data.get("name")
        if rtype == "items":
            ap = ITEM_SHORT_TO_AP.get(rname) if rname in ITEM_SHORT_TO_AP else None
            if ap == "__missile_ammo__":
                found.add("Missiles")
            elif ap == "__pb_ammo__":
                found.add("Power Bomb")
            elif ap == "__energy__":
                found.add("Energy")
            elif ap == "Flash Shift Upgrade":
                found.add("Flash Shift chains")
            elif ap and ap != "Metroid DNA":
                found.add(ap)
            return found
        if rtype == "damage":
            if rname == "Heat":
                found.add("Varia Suit")
                found.add("Energy")
            elif rname in ("Cold", "Lava"):
                found.add("Gravity Suit")
                found.add("Energy")
            elif rname == "Damage":
                found.add("Energy")
        return found

    def _panel_clauses(self, req, inventory: FrozenSet[str]) -> list:
        """Sets of panel items that could satisfy this failing requirement.

        Each set is one way through. An AND joins them. An OR keeps them
        separate, so Morph-or-Bomb does not demand both.
        """
        if not isinstance(req, dict):
            return []
        if self.evaluate_requirement(req, inventory):
            return []
        req_type = req.get("type")
        if req_type in (None, "trivial", "impossible"):
            return []
        if req_type == "template":
            tmpl = self.parser.templates.get(req.get("data"))
            inner = tmpl.get("requirement") if isinstance(tmpl, dict) else tmpl
            return self._panel_clauses(inner, inventory)
        if req_type == "and":
            groups = []
            for item in (req.get("data") or {}).get("items") or []:
                if self.evaluate_requirement(item, inventory):
                    continue
                options = self._panel_clauses(item, inventory)
                if not options:
                    return []
                groups.append(options)
            acc = [frozenset()]
            for options in groups:
                nxt = []
                for base in acc:
                    for opt in options:
                        merged = base | opt
                        if len(merged) <= 6:
                            nxt.append(merged)
                acc = nxt
                if len(acc) > 24:
                    break
            return acc
        if req_type == "or":
            clauses = []
            for item in (req.get("data") or {}).get("items") or []:
                if self.evaluate_requirement(item, inventory):
                    return []
                clauses.extend(self._panel_clauses(item, inventory))
            return clauses
        labels = self._panel_help_labels(req, inventory)
        return [frozenset((label,)) for label in labels if label]

    def _frontier_abilities(
        self,
        inventory: FrozenSet[str],
        reachable: Optional[Set[NodeId]] = None,
    ) -> Set[str]:
        if reachable is None:
            reachable = self.get_reachable_nodes(inventory)
        found: Set[str] = set()
        known = {label for label, _tokens in self._PANEL_ABILITIES}
        for node in reachable:
            for target, req in self._adj.get(node, ()):
                if target in reachable:
                    continue
                if self.evaluate_requirement(req, inventory):
                    continue
                for label in self._panel_help_labels(req, inventory):
                    if label in known:
                        found.add(label)
        return found

    def minimal_abilities(
        self,
        node: NodeId,
        *,
        ignore_tricks: bool = False,
        max_size: int = 6,
        max_states: int = 800,
    ) -> Optional[list]:
        """Smallest ability set that reaches node under the seed trickset.

        Returns None when no set of at most max_size abilities reaches it.
        Tricks are not listed; ignore_tricks treats them as allowed so an
        out-of-logic check can still report the items that reach it.
        """
        self._ignore_tricks = ignore_tricks
        if ignore_tricks:
            self._reachable_cache.clear()
        try:
            order = [label for label, _tokens in self._PANEL_ABILITIES]
            rank = {label: i for i, label in enumerate(order)}

            def reached(labels: FrozenSet[str]) -> bool:
                return node in self.get_reachable_nodes(self._panel_inventory(labels))

            empty: FrozenSet[str] = frozenset()
            if reached(empty):
                return []
            queue: deque[FrozenSet[str]] = deque([empty])
            seen = {empty}
            while queue and len(seen) <= max_states:
                current = queue.popleft()
                if len(current) >= max_size:
                    continue
                inventory = self._panel_inventory(current)
                reachable_now = self.get_reachable_nodes(inventory)
                for label in self._frontier_abilities(inventory, reachable_now):
                    if label in current:
                        continue
                    nxt = frozenset(set(current) | {label})
                    if nxt in seen:
                        continue
                    seen.add(nxt)
                    if reached(nxt):
                        return sorted(nxt, key=lambda name: rank.get(name, 99))
                    queue.append(nxt)
            return None
        finally:
            if ignore_tricks:
                self._ignore_tricks = False
                self._reachable_cache.clear()

    def map_panel_lines(self, node: NodeId) -> list:
        """Lines for the pause-map panel. Empty means nothing is required."""
        catalog = self.catalog_panel_lines([node])
        return list(catalog.get(node) or [])

    def catalog_panel_lines(self, nodes: Iterable[NodeId]) -> Dict[NodeId, list]:
        """Minimum ability lines for many checks, searched once per mode.

        A check the trickset can obtain gets that smallest item set. A check
        the trickset cannot obtain gets only the items that reach it.
        """
        pending = [node for node in nodes]
        solved: Dict[NodeId, list] = {}
        self._panel_reach_only = set()
        self._fill_panel_catalog(pending, solved, ignore_tricks=False)
        left = [node for node in pending if node not in solved]
        if left:
            before = set(solved)
            self._fill_panel_catalog(left, solved, ignore_tricks=True)
            self._panel_reach_only.update(node for node in solved if node not in before)
        still = [node for node in pending if node not in solved]
        if still:
            self._greedy_panel_fill(still, solved)
        return solved

    def _greedy_panel_fill(self, nodes: list, solved: Dict[NodeId, list]) -> None:
        """One short route for checks the combination search did not reach."""
        self._catalog_fast = True
        self._reachable_cache.clear()
        try:
            order = [label for label, _tokens in self._PANEL_ABILITIES]
            rank = {label: i for i, label in enumerate(order)}
            current: FrozenSet[str] = frozenset()
            pending: Set[NodeId] = set(nodes)
            for _ in range(10):
                inventory = self._panel_inventory(current)
                reachable = self.get_reachable_nodes(inventory)
                lines = sorted(current, key=lambda name: rank.get(name, 99))
                for node in list(pending):
                    if node in reachable:
                        solved[node] = lines
                        pending.discard(node)
                if not pending:
                    break
                labels: Set[str] = set()
                for node in reachable:
                    for target, req in self._adj.get(node, ()):
                        if target in reachable or self.evaluate_requirement(req, inventory):
                            continue
                        for clause in self._panel_clauses(req, inventory):
                            labels.update(clause - current)
                best = None
                best_score = -1
                for label in labels:
                    nxt_reach = self.get_reachable_nodes(
                        self._panel_inventory(current | frozenset((label,)))
                    )
                    score = len(pending & nxt_reach) * 1000 + len(nxt_reach)
                    if score > best_score:
                        best_score = score
                        best = label
                if best is None or best_score < 0:
                    break
                current = current | frozenset((best,))
        finally:
            self._catalog_fast = False
            self._reachable_cache.clear()

    def _shrink_panel_labels(self, node: NodeId, *, ignore_tricks: bool) -> Optional[list]:
        """Drop abilities until the set is minimal. Used when the breadth search stops early."""
        self._catalog_fast = True
        self._ignore_tricks = ignore_tricks
        self._reachable_cache.clear()
        try:
            labels = [label for label, _tokens in self._PANEL_ABILITIES]
            rank = {label: i for i, label in enumerate(labels)}
            full = frozenset(labels)
            if node not in self.get_reachable_nodes(self._panel_inventory(full)):
                return None
            have = set(labels)
            changed = True
            while changed:
                changed = False
                for label in labels:
                    if label not in have:
                        continue
                    trial = have - {label}
                    if node in self.get_reachable_nodes(self._panel_inventory(frozenset(trial))):
                        have.remove(label)
                        changed = True
            return sorted(have, key=lambda name: rank.get(name, 99))
        finally:
            self._catalog_fast = False
            self._ignore_tricks = False
            self._reachable_cache.clear()

    def _fill_panel_catalog(
        self,
        nodes: list,
        solved: Dict[NodeId, list],
        *,
        ignore_tricks: bool,
    ) -> None:
        steps = 0
        targets: Set[NodeId] = set()
        self._catalog_fast = True
        self._ignore_tricks = ignore_tricks
        self._reachable_cache.clear()
        try:
            order = [label for label, _tokens in self._PANEL_ABILITIES]
            rank = {label: i for i, label in enumerate(order)}
            targets = set(nodes)
            empty: FrozenSet[str] = frozenset()



            seq = 0
            heap: list = [(0, 0, empty)]
            seen = {empty}
            reach_best: Dict[FrozenSet[NodeId], int] = {}
            while heap and targets and len(seen) <= 160:
                _size, _seq, current = heapq.heappop(heap)
                steps += 1
                if steps % 100 == 0:
                    print(
                        f"[..] catalog step={steps} queued={len(heap)} seen={len(seen)} left={len(targets)}",
                        flush=True,
                    )
                inventory = self._panel_inventory(current)
                reachable = self.get_reachable_nodes(inventory)
                sig = frozenset(reachable)
                best = reach_best.get(sig)
                if best is not None and best < len(current):
                    continue
                reach_best[sig] = len(current)
                hit = targets & reachable
                if hit:
                    lines = sorted(current, key=lambda name: rank.get(name, 99))
                    for node in hit:
                        solved[node] = lines
                        targets.discard(node)
                    if not targets:
                        break
                if len(current) >= 6:
                    continue
                bundles = set()
                for node in reachable:
                    for target, req in self._adj.get(node, ()):
                        if target in reachable:
                            continue
                        if self.evaluate_requirement(req, inventory):
                            continue
                        for clause in self._panel_clauses(req, inventory):
                            missing = clause - current
                            if not missing or len(current) >= 6:
                                continue


                            for label in missing:
                                bundles.add(current | frozenset((label,)))
                for nxt in bundles:
                    if nxt in seen:
                        continue
                    seen.add(nxt)
                    seq += 1
                    heapq.heappush(heap, (len(nxt), seq, nxt))
        finally:
            print(
                f"[..] pause-map catalog pass states={steps} still={len(targets)}",
                flush=True,
            )
            self._catalog_fast = False
            self._ignore_tricks = False
            self._reachable_cache.clear()


def map_panel_rows(option_values: Mapping) -> list:
    """Minimum ability rows for every pickup, under the seed's trickset.

    Each row is scenario, map x/y, area name, and the panel lines. An empty
    line list means the check needs no listed ability. Out-of-logic checks
    already contain only the items that reach them.
    """
    import json

    class _Holder:
        def __init__(self, value):
            self.value = value

    class _Options:
        def __init__(self, values: Mapping):
            self._values = {str(key): val for key, val in dict(values).items()}

        def __getattr__(self, name: str):
            if name not in self._values:
                raise AttributeError(name)
            return _Holder(self._values[name])

    class _World:
        player = 1

        def __init__(self, values: Mapping):
            self.options = _Options(values)

    logic = DreadLogic(_World(option_values))
    print("[..] Building pause-map ability catalog", flush=True)
    pickup_path = Path(__file__).resolve().parents[1] / "data" / "patcher" / "dread_pickup_actors.json"
    pickups = json.loads(pickup_path.read_text(encoding="utf-8"))
    nodes = []
    meta = []
    for info in pickups.values():
        if not isinstance(info, dict):
            continue
        region = info.get("region")
        area = info.get("area")
        node = info.get("node")
        scenario = info.get("scenario")
        coords = info.get("coordinates") or {}
        if not (region and area and node and scenario):
            continue
        try:
            x = int(round(float(coords["x"])))
            y = int(round(float(coords["y"])))
        except (KeyError, TypeError, ValueError):
            continue
        node_id = (str(region), str(area), str(node))
        nodes.append(node_id)
        meta.append((str(scenario), x, y, str(area), node_id))
    catalog = logic.catalog_panel_lines(nodes)
    rows = []
    for scenario, x, y, area, node_id in meta:
        rows.append({
            "scenario": scenario,
            "x": x,
            "y": y,
            "area": area,
            "lines": list(catalog.get(node_id) or []),
        })
    return rows
