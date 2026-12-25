"""Physical pickup categories shared with the patcher."""
from functools import lru_cache
import json
import pkgutil
from pathlib import Path


@lru_cache(maxsize=1)
def special_pickups():
    path = "data/patcher/dread_special_pickups.json"
    try:
        data = pkgutil.get_data("worlds.metroid_bread", path)
    except (OSError, ValueError):
        data = None
    if data is None:
        data = (Path(__file__).resolve().parents[1] / path).read_bytes()
    return json.loads(data)


def pickup_kind(logic, name):
    r, a, n = logic.pickup_nodes[name]
    node = logic.parser.regions[r]["areas"][a]["nodes"][n]
    return special_pickups().get(str(node.get("pickup_index")), {}).get("pickup_type")
