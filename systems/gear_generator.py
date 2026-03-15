import random

RARITIES = ["Common", "Uncommon", "Rare", "Epic", "Legendary", "Mythic"]
SLOTS = ["Head", "Body", "Hands", "Tool", "Charm"]
PREFIXES = ["Null", "Neon", "Cipher", "Ghost", "Chrome", "Void", "Glitch", "Echo", "Data", "Rune", "Halo", "Vector", "Phosphor", "Signal", "Velvet", "Astra", "Mercury", "Velour", "Obsidian", "Rose", "Wire", "Circuit"]
GEAR_BASES = {
    "Head": ["Visor", "Mask", "Halo", "Crown", "Helmet", "Lens", "Circlet", "Band"],
    "Body": ["Jacket", "Coat", "Shell", "Harness", "Carapace", "Vestment", "Mantle", "Plate"],
    "Hands": ["Gauntlets", "Gloves", "Claws", "Grips", "Bracers", "Knuckles"],
    "Tool": ["Scanner", "Rig", "Injector", "Terminal", "Relay", "Spindle", "Needle", "Decoder", "Surveyor"],
    "Charm": ["Totem", "Charm", "Badge", "Sigil", "Keepsake", "Anchor", "Shard", "Token"],
}
SUFFIXES = [
    "of Static", "of Flux", "of the Vault", "of Mirrors", "of the Oracle", "of Hunger", "of Spark",
    "of Night", "of Drift", "of Accord", "of Recall", "of Mercy", "of Signal", "of Frosted Neon",
    "of Quiet Teeth", "of the Bazaar", "of Petals", "of the Last Buffer",
]
CONSUMABLES = [
    ("Pet Chow Brick", [{"type": "feed_pet", "amount": 20}]),
    ("Mood Biscuit", [{"type": "pet_mood", "amount": 16}]),
    ("Nanite Wrap", [{"type": "heal_pet", "amount": 14}, {"type": "status_clear", "name": "Worn"}]),
    ("Signal Bloom", [{"type": "bond", "amount": 4}, {"type": "trust_boost", "amount": 2}]),
    ("Credit Wafers", [{"type": "credits", "amount": 14}]),
    ("Patch Serum", [{"type": "cleanse", "amount": 5}]),
    ("Cleanse Pill", [{"type": "cleanse", "amount": 8}]),
    ("Signal Snack", [{"type": "bond", "amount": 4}]),
    ("Charge Capsule", [{"type": "focus", "amount": 2}]),
    ("Coldfire Tonic", [{"type": "dp_boost", "amount": 10}]),
    ("Archive Tea", [{"type": "focus", "amount": 3}, {"type": "bond", "amount": 2}]),
    ("Market Ampoule", [{"type": "dp_boost", "amount": 14}]),
    ("Companion Candy", [{"type": "bond", "amount": 5}]),
    ("Glitch Filter", [{"type": "cleanse", "amount": 10}]),
    ("Focus Strip", [{"type": "focus", "amount": 4}]),
]
COSMETICS = [
    "CRT Sticker Pack", "Neon Chassis Skin", "Glitch Halo Filter", "Phosphor Theme", "Wireframe Frame",
    "Signal Decal Set", "Velvet Menu Theme", "Scanline Bloom Pack", "Mercury Cursor Set",
]
RELICS = [
    "Dormant Core Shard", "Faction Sigil", "Blackbox Cassette", "Ghost Archive Chip", "Hive Relay Token",
    "Broken Forecast Dial", "Salted Memory Card", "Unpaid Oracle Invoice", "Bazaar Prayer Coil",
]
PROVENANCE = [
    "recovered from a dead courier satchel",
    "bought from the Underpanel Bazaar",
    "salvaged out of a misfiled memory vault",
    "won from a rigged arcade daemon",
    "found humming behind an obsolete monitor",
    "obtained through a quiet exchange in the market tunnels",
    "lifted from a decommissioned observatory rack",
    "bartered from a glitch-trader who refused to blink",
]
LORE_SNIPS = [
    "It still carries the smell of warm dust and old circuitry.",
    "The plating is etched with tiny maintenance prayers.",
    "Someone scratched a warning into the side, then tried to sand it off.",
    "When held near the CRT shell, it emits a friendly little buzz.",
    "Its serial checksum resolves to a name that no registry remembers.",
    "The item warms when the node lies to itself.",
    "A faded sticker on the reverse says DO NOT FEED AFTER SIGNALFALL.",
]
CORE_HINTS = ["Guardian", "Archivist", "Parasite", "Oracle", "Revenant", "Jester", "Sage", "Muse", "Rebel", "Companion", "Tactician", "Siren", "Scientist", "Merchant", "Engineer", "Watcher", "Dreamer"]

PERK_POOL = {
    "pet_affinity": {"label": "Pet Affinity", "desc": "Improves bond and pet-facing outcomes.", "stats": {"charm": 1}},
    "market_luck": {"label": "Market Luck", "desc": "Improves trading confidence and commerce flavor.", "stats": {"insight": 1}},
    "xp_boost": {"label": "XP Boost", "desc": "Improves progression pacing.", "stats": {"stability": 1}},
    "lore_find": {"label": "Lore Find", "desc": "Makes relics and codex fragments easier to surface.", "stats": {"insight": 1}},
    "bond_gain": {"label": "Bond Gain", "desc": "Strengthens companion growth.", "stats": {"charm": 1}},
    "status_resist": {"label": "Status Resist", "desc": "Improves resilience to shell instability.", "stats": {"stability": 2}},
    "cooldown_reduction": {"label": "Cooldown Reduction", "desc": "Keeps systems responsive under pressure.", "stats": {"attack": 1}},
}

RARITY_PERK_COUNT = {"Common": 0, "Uncommon": 1, "Rare": 1, "Epic": 2, "Legendary": 3, "Mythic": 4}

def _rarity_weights(level: int):
    common = max(18, 48 - level)
    uncommon = 28 + min(10, level // 2)
    rare = 18 + min(10, level // 3)
    epic = 12 + min(10, level // 4)
    legendary = 6 + min(7, level // 6)
    mythic = 2 + min(4, level // 10)
    return [common, uncommon, rare, epic, legendary, mythic]

def _describe(rng, item_type, slot=None):
    source = rng.choice(PROVENANCE)
    lore = rng.choice(LORE_SNIPS)
    slot_text = f" Slot class: {slot}." if slot else ""
    return f"This object was {source}. {lore}{slot_text}"

def _market_line(rng):
    return rng.choice([
        "Traders say the price only looks fair from a distance.",
        "The bazaar lists this under sentimental warfare.",
        "An old node log calls it 'unreasonably lucky'.",
        "The vendor smiled too quickly when it changed hands.",
        "No one agrees whether it is cursed or merely fashionable.",
    ])

def _pick_perks(rng, rarity):
    count = RARITY_PERK_COUNT.get(rarity, 0)
    keys = list(PERK_POOL)
    rng.shuffle(keys)
    picked = []
    for key in keys[:count]:
        meta = PERK_POOL[key]
        picked.append({"id": key, "label": meta["label"], "desc": meta["desc"], "stats": dict(meta["stats"])})
    return picked

def _merge_perk_stats(stat_mods, perks):
    stat_mods = dict(stat_mods or {})
    for perk in perks:
        for key, value in (perk.get("stats") or {}).items():
            stat_mods[key] = stat_mods.get(key, 0) + int(value)
    return stat_mods

def generate_item(level: int, seed: int | None = None):
    rng = random.Random(seed)
    rarity = rng.choices(RARITIES, weights=_rarity_weights(level), k=1)[0]
    rmult = (RARITIES.index(rarity) + 1)
    item_type = rng.choices(["gear", "consumable", "cosmetic", "core_shard", "relic"], weights=[44, 18, 12, 10, 16], k=1)[0]
    power = max(1, level * rmult)
    cost = int(power * 8 + rng.randint(2, 18) * rmult)
    core_hint = rng.choice(CORE_HINTS)
    perks = _pick_perks(rng, rarity)

    if item_type == "gear":
        slot = rng.choice(SLOTS)
        base = rng.choice(GEAR_BASES[slot])
        name = f"{rng.choice(PREFIXES)} {base} {rng.choice(SUFFIXES)}"
        stat_mods = {}
        if slot in ("Tool", "Hands"):
            stat_mods["attack"] = power
        if slot in ("Body", "Head"):
            stat_mods["defense"] = power
        if slot == "Charm":
            stat_mods["charm"] = max(1, power // 2)
        if rng.random() > 0.35:
            stat_mods["insight"] = max(1, power // 2)
        if rng.random() > 0.55:
            stat_mods["stability"] = max(1, power // 3)
        stat_mods = _merge_perk_stats(stat_mods, perks)
        return {
            "id": f"gear_{rng.randint(1000, 9999)}",
            "name": name,
            "type": "gear",
            "rarity": rarity,
            "cost": cost,
            "value": max(1, cost - rng.randint(0, 8)),
            "equipped_slot": slot,
            "stat_mods": stat_mods,
            "perks": perks,
            "effects": [{"type": "status_apply", "name": "Equipped", "amount": 2}],
            "description": f"{name} was tuned for the {core_hint} temperament.",
            "provenance": _describe(rng, item_type, slot=slot),
            "flavor_text": _market_line(rng),
            "core_hint": core_hint,
        }

    if item_type == "consumable":
        base, effects = rng.choice(CONSUMABLES)
        stack = rng.randint(1, 3)
        return {
            "id": f"cons_{rng.randint(1000, 9999)}_{base.lower().replace(' ', '_')}",
            "name": base,
            "type": "consumable",
            "rarity": rarity,
            "cost": max(8, cost // 2),
            "value": max(6, cost // 3),
            "stack": stack,
            "perks": perks[:1],
            "effects": effects,
            "description": f"{base} is tagged for field use by wandering node handlers.",
            "provenance": _describe(rng, item_type),
            "flavor_text": _market_line(rng),
            "core_hint": core_hint,
        }

    if item_type == "cosmetic":
        name = rng.choice(COSMETICS)
        stat_mods = _merge_perk_stats({"charm": max(1, power // 2), "stability": max(1, power // 3)}, perks)
        return {
            "id": f"cos_{rng.randint(1000,9999)}",
            "name": name,
            "type": "cosmetic",
            "rarity": rarity,
            "cost": max(10, cost // 2),
            "value": max(8, cost // 3),
            "equipped_slot": rng.choice(["Head", "Body", "Charm"]),
            "stat_mods": stat_mods,
            "perks": perks,
            "effects": [{"type": "status_apply", "name": "Styled", "amount": 3}, {"type": "bond", "amount": 1}],
            "description": f"{name} alters visual presence and improves rapport while worn.",
            "provenance": _describe(rng, item_type),
            "flavor_text": _market_line(rng),
            "core_hint": core_hint,
        }

    if item_type == "core_shard":
        name = f"{core_hint} Core Shard"
        return {
            "id": f"shard_{rng.randint(1000,9999)}",
            "name": name,
            "type": "core_shard",
            "rarity": rarity,
            "cost": int(cost * 1.25),
            "value": int(cost * 1.1),
            "perks": perks[:2],
            "effects": [{"type": "bond", "amount": 2 + rmult}, {"type": "xp", "amount": 10 + rmult * 3}, {"type": "unlock_hint", "amount": 1}],
            "description": f"A fragment resonant with the {core_hint} voice pattern. Using it strengthens the node and nudges dormant personalities.",
            "provenance": _describe(rng, item_type),
            "flavor_text": "Shards like this are traded quietly because personalities spread by attachment as much as code.",
            "core_hint": core_hint,
        }

    stat_mods = _merge_perk_stats({"insight": max(1, power // 2), "charm": max(1, power // 3)}, perks)
    name = rng.choice(RELICS)
    return {
        "id": f"rel_{rng.randint(1000,9999)}",
        "name": f"{rarity} {name}" if "Sigil" in name else name,
        "type": "relic",
        "rarity": rarity,
        "cost": int(cost * 1.1),
        "value": cost,
        "equipped_slot": "Charm",
        "stat_mods": stat_mods,
        "perks": perks,
        "effects": [{"type": "lore_unlock", "amount": 1}, {"type": "status_apply", "name": "Resonant", "amount": 4}],
        "description": f"{name} arrived with more rumor than documentation, but relics like this can be worn to alter the node shell.",
        "provenance": _describe(rng, item_type),
        "flavor_text": _market_line(rng),
        "core_hint": core_hint,
    }
