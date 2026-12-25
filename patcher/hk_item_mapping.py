

HOLLOW_KNIGHT_TO_DREAD_ITEM_MAP = {
    
    "Abyss_Shriek": "Energy Tank",
    "Isma's_Tear": "Progressive Suit",
    "Crystal_Heart": "Speed Booster",
    "Monomon": "Energy Tank",
    "Void_Heart": "Progressive Suit",
    "King_Fragment": "Energy Tank",
    "Queen_Fragment": "Energy Tank",
    
    
    
    
    "Greenpath_Stag": "Energy Part",
    "Queen's_Station_Stag": "Energy Part",
    "City_Storerooms_Stag": "Energy Part",
    "Hidden_Station_Stag": "Energy Part",
    "Distant_Village_Stag": "Energy Part",
    
    
    "City_Crest": "Missile+ Tank",
    "Love_Key": "Missile+ Tank",
    "Shopkeeper's_Key": "Missile+ Tank",
    "Tram_Pass": "Missile+ Tank",
    "Simple_Key": "Missile+ Tank",
    
    
    "Mask_Shard": "Energy Part",
    "Vessel_Fragment": "Energy Part",
    "Lifeblood_Cocoon_Large": "Energy Part",
    
    
    "Charm_Notch": "Power Bomb Tank",
    
    
    "Sharp_Shadow": "Missile+ Tank",
    "Dashmaster": "Missile+ Tank",
    "Soul_Eater": "Missile+ Tank",
    "Spell_Twister": "Missile+ Tank",
    "Dream_Wielder": "Missile+ Tank",
    "Longnail": "Missile+ Tank",
    
    
    "Thorns_of_Agony": "Missile Tank",
    "Fury_of_the_Fallen": "Missile Tank",
    "Steady_Body": "Missile Tank",
    "Defender's_Crest": "Missile Tank",
    "Dreamshield": "Missile Tank",
    "Fragile_Heart": "Missile Tank",
    "Fragile_Greed": "Missile Tank",
    
    
    "Dream_Gate": "Power Bomb Tank",
    "Godtuner": "Power Bomb Tank",
    
    
    "Grimmchild2": "Progressive Charge Beam",
    
    
    "Wanderer's_Journal": "Missile Tank",
    "Hallownest_Seal": "Missile Tank",
    "King's_Idol": "Missile Tank",
    "Arcane_Egg": "Missile Tank",
    "Rancid_Egg": "Missile Tank",
    "Pale_Ore": "Missile Tank",
    
    
    "_default": "Missile Tank",
}


def map_hk_item_to_dread(hk_item_name):
    """Map a Hollow Knight item name to an equivalent Metroid Bread item."""

    if hk_item_name in HOLLOW_KNIGHT_TO_DREAD_ITEM_MAP:
        return HOLLOW_KNIGHT_TO_DREAD_ITEM_MAP[hk_item_name]
    

    return HOLLOW_KNIGHT_TO_DREAD_ITEM_MAP["_default"]



VALID_DREAD_ITEMS = [
    "Energy Part",
    "Energy Tank",
    "Ice Missile",
    "Missile Tank",
    "Missile+ Tank",
    "Morph Ball",
    "Power Bomb",
    "Power Bomb Tank",
    "Progressive Charge Beam",
    "Progressive Spin",
    "Progressive Suit",
    "Screw Attack",
    "Super Missile",
]
