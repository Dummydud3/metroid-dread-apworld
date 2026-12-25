"""Configured item pool and starting inventory shared by generation and previews."""
from collections import Counter


def planned_item_counts(options):
    items_to_create = {}

    if options.progressive_beams:
        items_to_create["Progressive Beam"] = 3
    else:
        items_to_create["Wide Beam"] = 1
        items_to_create["Plasma Beam"] = 1
        items_to_create["Wave Beam"] = 1

    if options.progressive_charge:
        items_to_create["Progressive Charge Beam"] = 2
    else:
        items_to_create["Charge Beam"] = 1
        items_to_create["Diffusion Beam"] = 1

    if options.progressive_missiles:
        items_to_create["Progressive Missiles"] = 2
    else:
        items_to_create["Super Missile"] = 1
        items_to_create["Ice Missile"] = 1
    items_to_create["Storm Missile"] = 1

    if options.progressive_bombs:
        items_to_create["Progressive Bombs"] = 2
    else:
        items_to_create["Bomb"] = 1
        items_to_create["Cross Bomb"] = 1

    if options.progressive_suit:
        items_to_create["Progressive Suit"] = 2
    else:
        items_to_create["Varia Suit"] = 1
        items_to_create["Gravity Suit"] = 1

    if options.progressive_spin:
        items_to_create["Progressive Spin"] = 2
    else:
        items_to_create["Spin Boost"] = 1
        items_to_create["Space Jump"] = 1

    major_items = [
        "Grapple Beam", "Phantom Cloak",
        "Morph Ball", "Power Bomb", "Spider Magnet",
        "Speed Booster", "Screw Attack",
    ]
    if not options.start_with_pulse_radar:
        major_items.append("Pulse Radar")
    for item_name in major_items:
        if item_name not in items_to_create:
            items_to_create[item_name] = 1

    from worlds.metroid_bread.logic.flash_shift import plan_from_options

    fs_plan = plan_from_options(options)
    if fs_plan["main_count"] > 0:
        items_to_create["Flash Shift"] = int(fs_plan["main_count"])

    fs_upgrade_planned = int(fs_plan["upgrade_count"] or 0)
    if fs_upgrade_planned > 0:
        items_to_create["Flash Shift Upgrade"] = fs_upgrade_planned
    sb_up = int(options.speed_booster_upgrade_count.value)
    if sb_up > 0:
        items_to_create["Speed Booster Upgrade"] = sb_up

    items_to_create["Energy Tank"] = options.energy_tanks.value
    items_to_create["Energy Part"] = options.energy_parts.value
    items_to_create["Missile Tank"] = options.missile_tanks.value
    items_to_create["Missile+ Tank"] = options.missile_plus_tanks.value
    items_to_create["Power Bomb Tank"] = options.power_bomb_tanks.value

    required_dna = int(options.required_dna.value)
    if required_dna > 0:
        items_to_create["Metroid DNA"] = required_dna

    items_to_create["Missile Tank"] = max(0, items_to_create["Missile Tank"] - fs_upgrade_planned)
    return items_to_create


def starting_counts(world):
    counts = Counter(getattr(world, "start_kit", []))
    mw = getattr(world, "multiworld", None)
    actual = Counter(item.name for item in mw.precollected_items[world.player]) if mw else Counter()
    requested = Counter()
    for field in ("start_inventory", "start_inventory_from_pool"):
        value = getattr(getattr(world.options, field, None), "value", {})
        if isinstance(value, dict):
            requested.update(value)
    for name in actual.keys() | requested.keys():
        counts[name] += max(actual[name], requested[name])
    if world.options.start_with_pulse_radar:
        counts["Pulse Radar"] = max(1, counts["Pulse Radar"])
    return dict(counts)
