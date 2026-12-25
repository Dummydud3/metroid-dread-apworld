"""Randovania Logic Database Parser for Archipelago"""

import json
import os
import pkgutil
from pathlib import Path
from typing import Dict, List, Any, Set, Tuple, Optional


LOGIC_DATABASE_DIRNAME = "logic_database"


REGION_FILES: Tuple[str, ...] = (
    "Artaria.json", "Cataris.json", "Dairon.json", "Burenia.json",
    "Ferenia.json", "Ghavoran.json", "Hanubia.json", "Elun.json", "Itorash.json",
)


_PACKAGE = "worlds.metroid_bread" if __package__ else None


def read_database_bytes(filename: str, fallback_dir: Optional[Path]) -> bytes:
    """Read a logic_database file in a way that works both as a loose folder"""
    if _PACKAGE:
        try:
            data = pkgutil.get_data(_PACKAGE, f"{LOGIC_DATABASE_DIRNAME}/{filename}")
        except (OSError, ValueError):

            data = None
        if data is not None:
            return data


    if fallback_dir is not None:
        return (fallback_dir / filename).read_bytes()

    raise FileNotFoundError(
        f"Could not locate logic database file '{filename}' via package '{_PACKAGE}' "
        "or filesystem fallback."
    )


class RandovaniaLogicParser:
    """Parse Randovania logic database and convert to Archipelago rules"""
    
    def __init__(self, logic_db_path: str = ""):
        self.logic_db_path = Path(logic_db_path) if logic_db_path else None
        self.header = None
        self.regions = {}
        self.templates = {}
        self.resources = {}
        self.dock_weaknesses = {}
        
    def load_database(self):
        """Load all logic database files"""
        print("Loading Randovania logic database...")
        

        header_bytes = read_database_bytes("header.json", self.logic_db_path)
        self.header = json.loads(header_bytes.decode("utf-8"))
        

        if "resource_database" in self.header:
            self.resources = self.header["resource_database"]
            

            if "requirement_template" in self.resources:
                self.templates = self.resources["requirement_template"]
        

        if "dock_weakness_database" in self.header:
            self.dock_weaknesses = self.header["dock_weakness_database"]
        

        for region_file in REGION_FILES:
            try:
                region_bytes = read_database_bytes(region_file, self.logic_db_path)
            except (FileNotFoundError, OSError) as exc:
                raise ValueError(f"Missing required logic database region: {region_file}") from exc
            region_data = json.loads(region_bytes.decode("utf-8"))
            self.regions[region_data["name"]] = region_data
            print(f"  Loaded {region_data['name']}")
        
        print(f"[OK] Loaded {len(self.regions)} regions")
        print(f"[OK] Loaded {len(self.resources.get('items', {}))} items")
        print(f"[OK] Loaded {len(self.templates)} requirement templates")
        
    def get_pickup_locations(self) -> List[Tuple[str, str, str, str]]:
        """Get all pickup locations across all regions"""
        locations = []
        
        for region_name, region_data in self.regions.items():
            if "areas" not in region_data:
                continue
            
            for area_name, area_data in region_data["areas"].items():
                if "nodes" not in area_data:
                    continue
                
                for node_name, node_data in area_data["nodes"].items():

                    if node_data.get("node_type") == "pickup":

                        pickup_index = node_data["pickup_index"]
                        locations.append((region_name, area_name, node_name, pickup_index))
        
        return locations
    
    def get_dock_connections(self) -> List[Tuple[str, str, str, str, str, str, Any]]:
        """Get all dock (door/teleporter) connections between areas/regions"""
        connections = []
        
        for region_name, region_data in self.regions.items():
            if "areas" not in region_data:
                continue
            
            for area_name, area_data in region_data["areas"].items():
                if "nodes" not in area_data:
                    continue
                
                for node_name, node_data in area_data["nodes"].items():

                    if node_data.get("node_type") == "dock":

                        default_conn = node_data.get("default_connection")
                        if default_conn:
                            target_region = default_conn.get("region", region_name)
                            target_area = default_conn["area"]
                            target_node = default_conn["node"]
                            
                            requirement = self._dock_open_requirement(node_data)
                            
                            connections.append((
                                region_name, area_name, node_name,
                                target_region, target_area, target_node,
                                requirement
                            ))
        
        return connections
    
    def get_node_connections(self, region_name: str, area_name: str, node_name: str) -> List[Tuple[str, str, str, Any]]:
        """Get all connections FROM a specific node"""
        connections = []
        
        if region_name not in self.regions:
            return connections
        
        region = self.regions[region_name]
        if "areas" not in region or area_name not in region["areas"]:
            return connections
        
        area = region["areas"][area_name]
        if "nodes" not in area or node_name not in area["nodes"]:
            return connections
        
        node = area["nodes"][node_name]
        node_type = node.get("node_type")
        node_connections = node.get("connections", {})
        

        if node_type == "dock":

            default_conn = node.get("default_connection")
            
            if default_conn:
                target_region = default_conn.get("region", region_name)
                target_area = default_conn.get("area")
                target_node = default_conn.get("node")
                
                requirement = self._dock_open_requirement(node)
                
                connections.append((target_region, target_area, target_node, requirement))
        

        for target_node_name, requirement in node_connections.items():

            connections.append((region_name, area_name, target_node_name, requirement))
        
        return connections
    
    def get_starting_nodes(self) -> List[Tuple[str, str, str]]:
        """Get all valid starting locations (spawn points)"""
        starting_nodes = []
        
        for region_name, region_data in self.regions.items():
            if "areas" not in region_data:
                continue
            
            for area_name, area_data in region_data["areas"].items():
                if "nodes" not in area_data:
                    continue
                
                for node_name, node_data in area_data["nodes"].items():
                    if node_data.get("valid_starting_location", False):
                        starting_nodes.append((region_name, area_name, node_name))
        
        return starting_nodes
    
    def _dock_open_requirement(self, node):
        override = node.get("override_default_open_requirement")
        if override is not None:
            return override
        base = self._get_dock_weakness_requirement(node.get("default_dock_weakness"))
        lock = node.get("override_default_lock_requirement")
        if lock is not None:
            data = self._dock_weakness_data(node.get("default_dock_weakness"))
            return {"type": "and", "data": {"items": [data["requirement"], lock]}}
        return base

    def _dock_weakness_data(self, name):
        for block in self.header["dock_weakness_database"]["types"].values():
            if name in block["items"]:
                return block["items"][name]
        raise ValueError(f"Unknown dock weakness: {name!r}")

    def _get_dock_weakness_requirement(self, weakness_name):
        data = self._dock_weakness_data(weakness_name)
        parts = [data["requirement"]]
        if data.get("lock"):
            parts.append(data["lock"]["requirement"])
        return {"type": "and", "data": {"items": parts}}
    
    def resolve_requirement(self, req: Any, context: str = "") -> Optional[str]:
        """Convert a Randovania requirement into an Archipelago rule lambda string"""
        if req is None:
            return "True"
        
        if isinstance(req, dict):
            req_type = req.get("type")
            

            if req_type == "trivial":
                return "True"
            

            if req_type == "impossible":
                return "False"
            

            if req_type == "resource":
                data = req.get("data", {})
                resource_type = data.get("type")
                resource_name = data.get("name")
                amount = data.get("amount", 1)
                negate = data.get("negate", False)
                

                ap_item = self._map_resource_to_ap_item(resource_type, resource_name)
                if not ap_item:
                    return None
                
                if amount == 1:
                    result = f"state.has('{ap_item}', player)"
                else:
                    result = f"state.has('{ap_item}', player, {amount})"
                
                if negate:
                    result = f"not ({result})"
                
                return result
            

            if req_type == "template":
                template_name = req.get("data")
                if template_name in self.templates:
                    return self.resolve_requirement(self.templates[template_name], f"template:{template_name}")
                return None
            

            if req_type == "and":
                items = req.get("data", {}).get("items", [])
                sub_reqs = [self.resolve_requirement(item, f"{context}/and") for item in items]
                sub_reqs = [r for r in sub_reqs if r is not None and r != "True"]
                
                if not sub_reqs:
                    return "True"
                if "False" in sub_reqs:
                    return "False"
                if len(sub_reqs) == 1:
                    return sub_reqs[0]
                
                return "(" + " and ".join(sub_reqs) + ")"
            

            if req_type == "or":
                items = req.get("data", {}).get("items", [])
                sub_reqs = [self.resolve_requirement(item, f"{context}/or") for item in items]
                sub_reqs = [r for r in sub_reqs if r is not None and r != "False"]
                
                if not sub_reqs:
                    return "False"
                if "True" in sub_reqs:
                    return "True"
                if len(sub_reqs) == 1:
                    return sub_reqs[0]
                
                return "(" + " or ".join(sub_reqs) + ")"
        
        return None
    
    def _map_resource_to_ap_item(self, resource_type: str, resource_name: str) -> Optional[str]:
        """Map Randovania resource names to Archipelago item names"""
        if resource_type == "items":

            item_mapping = {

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
                "MissileAmmo": "__missile_ammo__",

                "Cloak": "Phantom Cloak",
                "Flash": "Flash Shift",
                "Pulse": "Pulse Radar",

                "Morph": "Morph Ball",
                "Bomb": "Bomb",
                "Cross": "Cross Bomb",
                "MainPB": "Power Bomb",
                "PBAmmo": "Power Bomb",

                "Magnet": "Spider Magnet",
                "Speed": "Speed Booster",
                "Spin": "Spin Boost",
                "Space": "Space Jump",
                "Screw": "Screw Attack",
                "Slide": None,

                "PowerSuit": None,
                "Varia": "Varia Suit",
                "Gravity": "Gravity Suit",
                "HyperSuit": None,

                "ETank": "Energy Tank",
                "EFragment": "Energy Part",
                "FlashUpgrade": "Flash Shift Upgrade",
                "SpeedBoostUpgrade": "Speed Booster Upgrade",
                "Nothing": None,
                "Metroidnization": None,
            }
            
            mapped = item_mapping.get(resource_name)
            if mapped:
                return mapped
            

            return None
        
        elif resource_type == "events":

            try:
                from worlds.metroid_bread.Events import EVENT_RESOURCE_TO_ITEM
                return EVENT_RESOURCE_TO_ITEM.get(resource_name)
            except ImportError:
                return f"Event - {resource_name}"

        elif resource_type == "tricks":

            return None

        elif resource_type == "damage":

            return None

        return None


def main():
    """Test the parser"""
    logic_path = Path(__file__).resolve().parents[1] / "logic_database"
    parser = RandovaniaLogicParser(logic_path)
    parser.load_database()
    

    locations = parser.get_pickup_locations()
    print(f"\n[OK] Found {len(locations)} pickup locations")
    

    print("\nExample locations:")
    for i, (region, area, node, idx) in enumerate(locations[:5]):
        print(f"  {region} - {area} - {node} (pickup #{idx})")
    

    connections = parser.get_dock_connections()
    print(f"\n[OK] Found {len(connections)} dock connections (doors/teleporters)")
    

    print("\nExample connections:")
    for i, (sr, sa, sn, tr, ta, tn, req) in enumerate(connections[:5]):
        print(f"  {sr}/{sa}/{sn} -> {tr}/{ta}/{tn}")


if __name__ == "__main__":
    main()
