"""Metroid Bread world implementation for Archipelago"""

from __future__ import annotations

from pathlib import Path
from typing import Dict, List
import json


try:
    from . import launcher  # noqa: F401
except ImportError:
    pass

from BaseClasses import Tutorial, ItemClassification
from worlds.AutoWorld import World, WebWorld
from .Items import MetroidBreadItem, item_table, item_name_groups
from .Locations import location_table, location_name_groups
from .Options import MetroidBreadOptions, metroid_bread_option_groups
from .Regions import create_regions
from .Rules import set_rules
from worlds.metroid_bread.logic.dread_logic import DreadLogic
from worlds.metroid_bread.logic import StartKit
from worlds.metroid_bread.logic.logic_options import collect_logic_options_from_options


class MetroidBreadWeb(WebWorld):
    tutorials = [Tutorial(
        "Multiworld Setup Guide",
        "A guide to setting up Metroid Bread for Archipelago multiworld",
        "English",
        "setup_en.md",
        "setup/en",
        ["Contributors"]
    )]
    theme = "ocean"
    bug_report_page = "https://github.com/ArchipelagoMW/Archipelago/issues"


class MetroidBreadWorld(World):
    """Metroid Bread is a 2D action-adventure game and the fifth main installment in the Metroid series."""
    game = "Metroid Bread"
    options_dataclass = MetroidBreadOptions
    options: MetroidBreadOptions
    option_groups = metroid_bread_option_groups
    web = MetroidBreadWeb()
    logic: DreadLogic

    item_name_to_id = {name: data.id for name, data in item_table.items() if data.id is not None}
    location_name_to_id = {name: data.id for name, data in location_table.items()}

    item_name_groups = item_name_groups
    location_name_groups = location_name_groups

    required_client_version = (0, 4, 0)
    explicit_indirect_conditions = True


    door_assignments: dict
    door_patches: list
    transport_matching: dict
    elevator_patches: list
    patch_extras: dict
    start_kit: list
    recommended_start_kit: list

    def generate_early(self):
        from .logic.generation import generate_layout
        self.logic = DreadLogic(self)
        generate_layout(self)

    def _planned_item_counts(self):
        from .logic.item_pool import planned_item_counts
        return planned_item_counts(self.options)

    def _build_patch_extras_base(self) -> None:
        room_name = ("NEVER", "ALWAYS", "WITH_FADE")[int(self.options.room_name_display.value)]
        rb_table = ("unmodified", "consistent_low", "consistent_high")[
            int(self.options.raven_beak_damage_table.value)
        ]
        required = int(self.options.required_dna.value)
        goal = int(self.options.game_goal.value)

        patch_artifacts = max(required, 1) if goal == 2 else required
        self.patch_extras = {
            "door_patches": self.door_patches,
            "elevators": self.elevator_patches,
            "game_goal": goal,

            "required_artifacts": patch_artifacts,

            "required_dna": required,
            "hint_all_dna": bool(self.options.hint_all_dna.value) and required > 0,
            "cosmetic_combat": {
                "bShowBossLifebar": bool(self.options.show_boss_lifebar.value),
                "bShowEnemyLife": bool(self.options.show_enemy_life.value),
                "bShowEnemyDamage": bool(self.options.show_enemy_damage.value),
                "bShowPlayerDamage": bool(self.options.show_player_damage.value),
                "immediate_energy_parts": bool(self.options.immediate_energy_parts.value),
                "constant_environment_damage": {
                    "heat": (
                        int(self.options.constant_heat_damage.value)
                        if int(self.options.constant_heat_damage.value) > 0
                        else None
                    ),
                    "cold": (
                        int(self.options.constant_cold_damage.value)
                        if int(self.options.constant_cold_damage.value) > 0
                        else None
                    ),
                    "lava": (
                        int(self.options.constant_lava_damage.value)
                        if int(self.options.constant_lava_damage.value) > 0
                        else None
                    ),
                },
                "enable_death_counter": bool(self.options.enable_death_counter.value),
                "show_dna_in_hud": bool(self.options.show_dna_in_hud.value) and required > 0,
                "enable_room_name_display": room_name,
                "raven_beak_damage_table_handling": rb_table,
                "nerf_power_bombs": bool(self.options.nerf_power_bombs.value),
                "skip_item_popups": bool(self.options.skip_item_popups.value),
                "default_x_released": bool(self.options.x_starts_released.value),
                "energy_per_tank": int(self.options.energy_per_tank.value),
            },
            "station_map_warp": bool(self.options.station_map_warp.value),
            "warp_requirement": self.options.warp_requirement.current_key,
            "warp_reach": self.options.warp_reach.current_key,
            "disabled_lights": sorted(self.options.disabled_lights.value),
            "starting_missiles": int(self.options.starting_missiles.value),
            "starting_power_bombs": int(self.options.starting_power_bombs.value),
            "missile_tank_ammo": int(self.options.missile_tank_ammo.value),
            "missile_plus_tank_ammo": int(self.options.missile_plus_tank_ammo.value),
            "power_bomb_tank_ammo": int(self.options.power_bomb_tank_ammo.value),
            "vanilla_flash_shift_behaviour": bool(self.options.vanilla_flash_shift_behaviour.value),
            "flash_shift_upgrade_amount": int(self.options.flash_shift_upgrade_amount.value),
            "flash_shift_upgrade_count": int(self.options.flash_shift_upgrade_count.value),
            "flash_shift_included_ammo": int(self.options.flash_shift_included_ammo.value),
            "flash_shift_upgrade_requires_main_item": bool(
                self.options.flash_shift_upgrade_requires_main_item.value
            ),
            "start_with_pulse_radar": bool(self.options.start_with_pulse_radar.value),
            "starting_items": StartKit.odr_starting_items(self.start_kit, options=self.options),

            "transport_matching": dict(self.transport_matching or {}),
            "door_assignments": [
                {"scenario": scenario, "actor": actor, "weakness": weakness}
                for (scenario, actor), weakness in sorted(
                    (self.door_assignments or {}).items()
                )
            ],
        }


    def _uses_rdv_door_algo(self) -> bool:
        """True when door locks should use Randovania's Individual Doors placer."""
        opt = getattr(self.options, "randovania_door_rando", None)
        if opt is None:
            return False
        try:
            return int(opt.value) > 0
        except Exception:
            return bool(getattr(opt, "value", False))


    def _full_inventory_counts(self):
        counts = self._planned_item_counts()
        if self.options.start_with_pulse_radar:
            counts["Pulse Radar"] = 1

        for name, amount in self.options.start_inventory.value.items():
            counts[name] = counts.get(name, 0) + amount
        return counts


    def create_regions(self):
        if not hasattr(self, "logic"):
            self.logic = DreadLogic(self)
        create_regions(self.multiworld, self.player)

    def create_items(self):
        itempool = []
        items_to_create = self._planned_item_counts()
        from .logic.flash_shift import plan_from_options
        fs_plan = plan_from_options(self.options)
        if self.options.start_with_pulse_radar:
            self.multiworld.push_precollected(self.create_item("Pulse Radar"))


        granted = []
        for pool_item in self.start_kit:
            if items_to_create.get(pool_item, 0) <= 0:
                continue
            items_to_create[pool_item] -= 1
            self.multiworld.push_precollected(self.create_item(pool_item))
            granted.append(pool_item)
        self.start_kit = granted
        self.patch_extras["starting_items"] = StartKit.odr_starting_items(
            granted, options=self.options
        )

        fs_upgrades_in_pool = int(items_to_create.get("Flash Shift Upgrade", 0) or 0)

        for item_name, count in items_to_create.items():
            for _ in range(count):
                itempool.append(self.create_item(item_name))


        if (
            not fs_plan["vanilla"]
            and not fs_plan["require_main"]
            and fs_upgrades_in_pool > 0
        ):
            for item in itempool:
                if item.name == "Flash Shift Upgrade":
                    item.classification = ItemClassification.progression
                    break

        if self.options.early_morph_ball and items_to_create.get("Morph Ball", 0) > 0:
            self.multiworld.local_early_items[self.player]["Morph Ball"] = 1


        active_locations = self.active_location_names()
        total_locations = len(active_locations)
        items_created = len(itempool)

        if items_created < total_locations:
            for _ in range(total_locations - items_created):
                itempool.append(self.create_filler())
        elif items_created > total_locations:
            extras = items_created - total_locations
            trim_order = ("Missile Tank", "Power Bomb Tank")
            kept = []
            trimmed = 0
            for item in reversed(itempool):
                if (
                    trimmed < extras
                    and item.name in trim_order
                    and item.name != "Flash Shift Upgrade"
                    and not item.advancement
                ):
                    trimmed += 1
                    continue
                kept.append(item)
            itempool = list(reversed(kept))
            if len(itempool) > total_locations:
                raise Exception(
                    f"Too many items created: {len(itempool)} items for {total_locations} locations"
                )


        upgrades_kept = sum(1 for i in itempool if i.name == "Flash Shift Upgrade")
        if upgrades_kept != fs_upgrades_in_pool:
            raise Exception(
                f"Flash Shift Upgrade pool guarantee failed: expected "
                f"{fs_upgrades_in_pool}, kept {upgrades_kept}"
            )


        tracker_pool: Dict[str, int] = {}
        for item in itempool:
            tracker_pool[item.name] = tracker_pool.get(item.name, 0) + 1
        for kit_name in self.start_kit:
            tracker_pool[kit_name] = tracker_pool.get(kit_name, 0) + 1
        if self.options.start_with_pulse_radar:
            tracker_pool["Pulse Radar"] = tracker_pool.get("Pulse Radar", 0) + 1
        self.patch_extras["tracker_item_pool"] = {
            name: count for name, count in tracker_pool.items() if count > 0
        }

        self.multiworld.itempool += itempool

    def active_location_names(self):
        names = list(location_table)
        if not self.options.include_boss_pickups:
            from .logic.pickup_metadata import pickup_kind
            names = [name for name in names if pickup_kind(self.logic, name) is None]
        excluded = getattr(self, "dropped_locations", set())
        return [name for name in names if name not in excluded]

    def create_item(self, name: str) -> MetroidBreadItem:
        item_data = item_table[name]
        classification = item_data.classification

        if name in ("Energy Tank", "Energy Part", "Missile Tank", "Missile+ Tank", "Power Bomb Tank", "Flash Shift Upgrade"):
            classification = ItemClassification.progression_skip_balancing
        if item_data.id is None:
            return MetroidBreadItem(name, classification, None, self.player)
        return MetroidBreadItem(name, classification, item_data.id, self.player)

    def set_rules(self):
        set_rules(self.multiworld, self.player, self.options)

    def pre_fill(self):
        from .logic.generation import place_dna
        place_dna(self)


    def post_fill(self):
        from .logic.generation import post_fill
        post_fill(self)


    def generate_basic(self):
        kit = ", ".join(StartKit.logical_names(self.start_kit)) or "none"
        print(
            f"[Metroid Bread Player {self.player}] "
            f"RDV logic graph active (start={self.logic.starting_node}); "
            f"doors={len(self.door_patches)} elevators={len(self.elevator_patches)} "
            f"dna={self.options.required_dna.value} start_kit={kit}"
        )

    def fill_slot_data(self):
        region, area, node = self.logic.starting_node
        extras = dict(self.patch_extras or {})
        placements = []
        dna_locs = []
        for loc in self.multiworld.get_locations(self.player):
            item = loc.item
            if item is None or loc.name.count(" - ") < 2:
                continue
            placements.append({
                "location": loc.name,
                "item": item.name,
                "item_player": self.multiworld.get_player_name(item.player),
            })
            if item.player == self.player and item.name == "Metroid DNA":
                dna_locs.append(loc.name)
        if extras.get("hint_all_dna") and dna_locs:
            extras["dna_locations"] = dna_locs

        logic_options = collect_logic_options_from_options(self.options)
        extras["logic_options"] = dict(logic_options)
        tracker_pool = extras.get("tracker_item_pool")
        if not isinstance(tracker_pool, dict):
            tracker_pool = {}
        slot_data = {
            "player_name": self.multiworld.get_player_name(self.player),
            "seed_name": str(getattr(self.multiworld, "seed_name", "") or ""),
            "death_link": self.options.death_link.value,
            "game_goal": int(self.options.game_goal.value),
            "required_dna": int(self.options.required_dna.value),
            "starting_location": {
                "region": region,
                "area": area,
                "node": node,
                "path": f"{region}/{area}/{node}",
            },
            "energy_per_tank": int(self.options.energy_per_tank.value),
            "door_lock_rando": int(self.options.door_lock_rando.value),
            "randovania_door_rando": int(self._uses_rdv_door_algo()),
            "transport_rando": int(self.options.transport_rando.value),
            "logic_options": dict(logic_options),

            "tracker_item_pool": dict(tracker_pool),
            "placements": placements,
            "patch_extras": extras,
        }
        return slot_data

    def generate_output(self, output_directory: str) -> None:
        """Write slot JSON beside the seed so the patcher does not read a spoiler."""

        from .logic.generation import post_fill
        post_fill(self)

        filename = self.multiworld.get_out_file_name_base(self.player)
        path = Path(output_directory) / f"{filename}_slot.json"
        path.write_text(
            json.dumps(self.fill_slot_data(), ensure_ascii=False),
            encoding="utf-8",
        )
        (Path(output_directory) / f"{filename}_progression.json").write_text(
            json.dumps(self.generation_validation, indent=2), encoding="utf-8")

    def get_filler_item_name(self):
        return "Missile Tank"

    def create_filler(self):
        item = self.create_item(self.get_filler_item_name())
        item.classification = ItemClassification.filler
        return item
