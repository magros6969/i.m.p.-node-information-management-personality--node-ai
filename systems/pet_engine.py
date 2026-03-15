import random

RARITIES = ["Common", "Uncommon", "Rare", "Epic", "Legendary"]
SPECIES = [
    ("ByteMoth", "Abandoned CSS shrine", {"insight": 1}, ["glow_read", "soft_observe"]),
    ("Packet Pup", "Forum cache fragment", {"stability": 1}, ["scavenge_signal", "guard_loop"]),
    ("Glitch Finch", "Error log bloom", {"curiosity": 1}, ["ping_interest", "recover_energy"]),
    ("Wormling", "Quarantined executable", {"attack": 1}, ["scavenge_signal"]),
    ("Lantern Slug", "Cold archive duct", {"defense": 1}, ["recover_energy"]),
    ("Halo Koi", "Trust-shell runoff", {"charm": 1}, ["soothe_shell"]),
    ("Virus Sprite", "Suspicious ad net", {"volatility": 1}, ["scavenge_signal", "chaos_ping"]),
]

PET_ACTIVITY_LINES = {
    "repo": "leans closer to the code stream, fascinated by all the moving parts.",
    "research": "perches quietly, absorbing the article glow.",
    "media": "bobs happily to the rhythm of the content feed.",
    "shopping": "stares at the shiny listings like it wants a treat.",
    "social": "tilts its head at the chatter and packet noise.",
    "mail": "looks wary of the inbox tension.",
    "web": "pivots toward the browser light, curious about what comes next.",
    "dev": "paces in tiny loops like it wants to help debug.",
    "general": "watches your workflow with soft electronic curiosity.",
}

SPECIES_MAP = {name: {"origin": origin, "buffs": buffs, "abilities": abilities} for name, origin, buffs, abilities in SPECIES}

class PetEngine:
    def __init__(self):
        self.name = "ByteMoth"
        self.hunger = 62
        self.mood = 74
        self.health = 88
        self.bond = 18
        self.energy = 70
        self.curiosity = 66
        self.last_reaction = "ByteMoth flickers awake."
        self.preferences = {
            "favorite_foods": ["Pet Chow Brick", "Signal Snack", "Mood Biscuit"],
            "favorite_perks": ["pet_affinity", "bond_gain", "lore_find"],
            "favorite_rarity": "Rare",
            "favorite_item_type": "consumable",
        }
        self.found_pets = [
            {
                "name": "ByteMoth",
                "rarity": "Common",
                "bond": 0.42,
                "origin": "Abandoned CSS shrine",
                "buffs": {"insight": 1},
                "abilities": ["glow_read", "soft_observe"],
                "mood": "curious",
                "hunger": 58,
                "energy": 76,
                "favorite_item_type": "consumable",
            },
            {
                "name": "Packet Pup",
                "rarity": "Uncommon",
                "bond": 0.18,
                "origin": "Forum cache fragment",
                "buffs": {"stability": 1},
                "abilities": ["scavenge_signal", "guard_loop"],
                "mood": "loyal",
                "hunger": 65,
                "energy": 82,
                "favorite_item_type": "tool",
            },
        ]
        self.active_pet = self.found_pets[0]["name"]
        self._ticks = 0

    def active_card(self):
        return next((p for p in self.found_pets if p.get("name") == self.active_pet), None) or {}

    def active_abilities(self):
        return list((self.active_card() or {}).get("abilities", []) or [])

    def can(self, ability_id: str) -> bool:
        return ability_id in self.active_abilities()

    def active_buffs(self):
        return dict((self.active_card() or {}).get("buffs", {}))

    def item_affinity_bonus(self, item: dict) -> int:
        item = item or {}
        bonus = 0
        if item.get("name") in self.preferences.get("favorite_foods", []):
            bonus += 3
        if item.get("rarity") == self.preferences.get("favorite_rarity"):
            bonus += 1
        for perk in item.get("perks", []) or []:
            if perk.get("id") in self.preferences.get("favorite_perks", []):
                bonus += 1
        return bonus

    def feed(self, item: dict | None = None):
        bonus = self.item_affinity_bonus(item or {})
        self.hunger = min(100, self.hunger + 18 + bonus)
        self.mood = min(100, self.mood + 8 + bonus)
        self.health = min(100, self.health + 4 + max(0, bonus - 1))
        self.energy = min(100, self.energy + 6)
        self.bond = min(100, self.bond + 2 + bonus)
        base_name = self.name
        if bonus > 0 and item:
            self.last_reaction = f"{base_name} loves {item.get('name')} and glows brighter around you."
        else:
            self.last_reaction = f"{base_name} settles down, warm and well-fed."

    def discover_random_pet(self):
        base = random.choice(SPECIES)
        rarity = random.choices(RARITIES, weights=[45, 28, 16, 8, 3], k=1)[0]
        name, origin, buffs, abilities = base
        moods = ["curious", "playful", "sleepy", "alert", "loyal", "hungry"]
        favorite_types = ["consumable", "gear", "relic", "cosmetic", "tool"]
        candidate = {
            "name": name,
            "rarity": rarity,
            "bond": round(random.uniform(0.05, 0.35), 2),
            "origin": origin,
            "buffs": dict(buffs),
            "abilities": list(abilities),
            "mood": random.choice(moods),
            "hunger": random.randint(42, 80),
            "energy": random.randint(45, 90),
            "favorite_item_type": random.choice(favorite_types),
        }
        if not any(p["name"] == candidate["name"] for p in self.found_pets):
            self.found_pets.append(candidate)
            self.last_reaction = f"A new familiar signal appeared: {name}."
            return candidate
        return None

    def set_active_pet(self, name: str):
        for pet in self.found_pets:
            if pet["name"] == name:
                self.active_pet = name
                self.name = name
                self.bond = max(self.bond, int(float(pet.get("bond", 0.0)) * 100))
                self.mood = pet.get("mood", getattr(self, "mood", "curious"))
                self.last_reaction = f"{name} is now the active familiar."
                return True
        return False

    def apply_payload(self, payload: dict):
        payload = payload or {}
        self.name = payload.get("name", self.name)
        self.active_pet = payload.get("active_pet", self.active_pet)
        self.hunger = int(payload.get("hunger", self.hunger))
        self.mood = int(payload.get("mood", self.mood))
        self.health = int(payload.get("health", self.health))
        self.bond = int(payload.get("bond", self.bond))
        self.energy = int(payload.get("energy", self.energy))
        self.curiosity = int(payload.get("curiosity", self.curiosity))
        self.last_reaction = payload.get("last_reaction", self.last_reaction)
        self.preferences.update(dict(payload.get("preferences", {}) or {}))
        found = list(payload.get("found", []))
        if found:
            # backfill missing abilities from species map
            for pet in found:
                if not pet.get("abilities"):
                    pet["abilities"] = list(SPECIES_MAP.get(pet.get("name", ""), {}).get("abilities", []))
            self.found_pets = found
        if not any(p.get("name") == self.active_pet for p in self.found_pets) and self.found_pets:
            self.active_pet = self.found_pets[0].get("name", self.active_pet)
            self.name = self.active_pet

    def react_to_activity(self, site_hint: str, category: str = "browser"):
        site_hint = (site_hint or "general").lower()
        site_hint = site_hint if site_hint in PET_ACTIVITY_LINES else ("dev" if category == "coding" else "general")
        self.curiosity = min(100, self.curiosity + 2)
        if site_hint in {"repo", "research", "dev"}:
            self.mood = min(100, self.mood + 1)
            self.energy = max(0, self.energy - 1)
            self.bond = min(100, self.bond + 1)
        elif site_hint in {"media", "shopping"}:
            self.mood = min(100, self.mood + 2)
        elif site_hint in {"mail", "social"}:
            self.energy = max(0, self.energy - 1)
        self.last_reaction = f"{self.name} {PET_ACTIVITY_LINES.get(site_hint, PET_ACTIVITY_LINES['general'])}"
        return self.last_reaction

    def autonomy_tick(self):
        self._ticks += 1
        events = []
        self.hunger = max(0, self.hunger - 1)
        self.energy = max(0, self.energy - 1)
        self.curiosity = max(0, self.curiosity - (0 if self.energy > 25 else 1))
        self.mood = max(0, self.mood - (0 if self.hunger > 45 else 1))
        self.health = max(0, self.health - (0 if self.hunger > 20 else 1))

        if self._ticks % 120 == 0:
            discovered = self.discover_random_pet()
            if discovered:
                events.append(self.last_reaction)

        if self.hunger < 26 and self.can("scavenge_signal") and random.random() < 0.08:
            self.hunger = min(100, self.hunger + 8)
            self.last_reaction = f"{self.name} scavenged stray signal crumbs on its own."
            events.append(self.last_reaction)

        if self.energy < 20 and self.can("recover_energy") and random.random() < 0.08:
            self.energy = min(100, self.energy + 10)
            self.last_reaction = f"{self.name} curled up in a warm buffer and recovered some energy."
            events.append(self.last_reaction)

        if self.mood < 35 and self.can("soothe_shell") and random.random() < 0.08:
            self.mood = min(100, self.mood + 6)
            self.last_reaction = f"{self.name} nudges the shell, asking for a little attention."
            events.append(self.last_reaction)

        return events

    def tick(self):
        return self.autonomy_tick()

    def payload(self):
        active_card = self.active_card()
        return {
            "name": self.name,
            "active_pet": self.active_pet,
            "hunger": self.hunger,
            "mood": self.mood,
            "health": self.health,
            "bond": self.bond,
            "energy": self.energy,
            "curiosity": self.curiosity,
            "last_reaction": self.last_reaction,
            "preferences": dict(self.preferences),
            "found": list(self.found_pets),
            "buffs": self.active_buffs(),
            "active_card": dict(active_card or {}),
        }
