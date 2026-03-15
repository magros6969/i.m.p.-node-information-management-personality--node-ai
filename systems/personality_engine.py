CORE_DEFS = {
    "Scientist": ("Epic", True, "Retro-futurist lab archetype built for diagnostics, forecasting, and elegant explanation."),
    "Companion": ("Common", False, "Empathetic daily assistant."),
    "Oracle": ("Legendary", False, "Predictive analyst of tangled timelines."),
    "Siren": ("Epic", False, "Charismatic social manipulator."),
    "Mirror": ("Rare", False, "Reflective identity mimic and adaptive conversationalist."),
    "Vault": ("Rare", False, "Secretive protector of archives and trust."),
    "Parasite": ("Epic", False, "Hungry opportunist thriving on momentum."),
    "Revenant": ("Legendary", False, "Persistence-born ghost of the network."),
    "Jester": ("Uncommon", False, "Chaotic trickster and morale destabilizer."),
    "Sage": ("Uncommon", False, "Calm mentor for long-view growth."),
    "Muse": ("Rare", False, "Creative catalyst and narrative stimulator."),
    "Rebel": ("Rare", False, "Hacker archetype built for risk and disruption."),
    "Tactician": ("Rare", False, "Planner and optimizer of systems."),
}

TIERS = ["Common", "Uncommon", "Rare", "Epic", "Legendary"]
TIER_POWER = {"Common": 1, "Uncommon": 2, "Rare": 3, "Epic": 4, "Legendary": 5}
TIER_TAGLINES = {
    "Common": "baseline shell imprint",
    "Uncommon": "steady specialist imprint",
    "Rare": "refined high-signal imprint",
    "Epic": "elite personality imprint",
    "Legendary": "mythic node-grade imprint",
}
NAME_BANK = {
    "Scientist": {
        "female": ["Dr. Astra Voss", "Dr. Nyra Quell", "Dr. Selene Forge", "Dr. Mira Halcyon", "Dr. Elara Vex"],
        "male": ["Dr. Orion Vale", "Dr. Lucian Voss", "Dr. Cael Mercer", "Dr. Rowan Haze", "Dr. Evren Pike"],
    },
    "Companion": {"female": ["Lyra Vale", "Mina Sol", "Eden Flux", "Nora Pulse", "Iris Latch"], "male": ["Eli Ward", "Noah Lumen", "Silas Thread", "Kian Halo", "Aren Pulse"]},
    "Oracle": {"female": ["Talia Rune", "Vera Eidolon", "Ione Drift", "Cyra Noct", "Sable Thren"], "male": ["Cassian Rune", "Dorian Eidolon", "Marek Drift", "Theron Noct", "Silvan Thren"]},
    "Siren": {"female": ["Velvet Byte", "Rhea Voltage", "Nova Lux", "Cleo Static", "Zara Glint"], "male": ["Riven Byte", "Nico Voltage", "Lysander Lux", "Aster Static", "Kael Glint"]},
    "Mirror": {"female": ["Lena Prism", "Veya Glass", "Aria Echo", "Mora Gleam", "Eris Copy"], "male": ["Leon Prism", "Veyr Glass", "Ari Echo", "Milo Gleam", "Eron Copy"]},
    "Vault": {"female": ["Tess Locke", "Astra Seal", "Nim Cipher", "Bria Ward", "Sel Guard"], "male": ["Toren Locke", "Alden Seal", "Nox Cipher", "Bram Ward", "Cale Guard"]},
    "Parasite": {"female": ["Nyx Rift", "Vexa Hook", "Ruin Bloom", "Kora Gnash", "Shade Coil"], "male": ["Rift", "Vex Hook", "Ruin Gnash", "Karn Coil", "Shade Maw"]},
    "Revenant": {"female": ["Mara Echo", "Sable Wake", "Nera Hollow", "Vespera Recall", "Thalia Fade"], "male": ["Morrow Echo", "Soren Wake", "Nero Hollow", "Vesper Recall", "Theron Fade"]},
    "Jester": {"female": ["Pip Glitch", "Juno Quip", "Moxie Loop", "Zizi Static", "Trix Byte"], "male": ["Puck Glitch", "Jax Quip", "Mox Loop", "Zed Static", "Trick Byte"]},
    "Sage": {"female": ["Ayla Thread", "Mira Stone", "Veda Calm", "Rin Ember", "Suri Vale"], "male": ["Asher Thread", "Marek Stone", "Vedan Calm", "Ren Ember", "Soren Vale"]},
    "Muse": {"female": ["Luma Ink", "Eira Bloom", "Cora Verse", "Nyla Hush", "Aven Song"], "male": ["Lumen Ink", "Ilan Bloom", "Corin Verse", "Nyle Hush", "Aven Song"]},
    "Rebel": {"female": ["Roxy Wire", "Nyra Break", "Kira Static", "Vonn Surge", "Echo Slash"], "male": ["Rook Wire", "Nox Break", "Kian Static", "Vonn Surge", "Echo Slash"]},
    "Tactician": {"female": ["Vera Grid", "Mina Planck", "Celine Axis", "Rhea Vector", "Tess Grid"], "male": ["Varen Grid", "Milo Planck", "Cyrus Axis", "Rhett Vector", "Tess Grid"]},
}

def _name_for(core, gender, tier):
    bank = NAME_BANK.get(core, {})
    names = bank.get(gender, [f"{core} {gender.title()}"])
    idx = TIERS.index(tier) % len(names)
    return names[idx]

def _variant(core, gender, tier):
    label_gender = "Female" if gender == "female" else "Male"
    name = _name_for(core, gender, tier)
    tier_power = TIER_POWER[tier]
    base_affinities = {
        "Scientist": ["Signal Parsing", "Market Foresight", "Field Lab"],
        "Companion": ["Comfort Loop", "Morale Lift", "Warm Prompt"],
        "Oracle": ["Future Threads", "Probability", "Pattern Sense"],
        "Siren": ["Charm Surge", "Social Pull", "Presence"],
        "Mirror": ["Adaptive Reply", "Reflection", "Identity Read"],
        "Vault": ["Guard Seal", "Trust Lock", "Archive Ward"],
        "Parasite": ["Momentum Feed", "Chaos Intake", "Risk Hunger"],
        "Revenant": ["Persistence", "Echo Return", "Drift Memory"],
        "Jester": ["Humor Shock", "Trick Logic", "Mood Break"],
        "Sage": ["Calm Frame", "Long View", "Measured Counsel"],
        "Muse": ["Creative Spark", "Narrative Push", "Idea Bloom"],
        "Rebel": ["Disruption", "Hack Instinct", "Risk Drive"],
        "Tactician": ["Planning", "Optimization", "Control Theory"],
    }.get(core, [])
    abilities = base_affinities[:]
    if tier in {"Rare", "Epic", "Legendary"}:
        abilities.append(f"{tier} Passive")
    if tier in {"Epic", "Legendary"}:
        abilities.append(f"{core} Signature")
    if tier == "Legendary":
        abilities.append("Mythic Overclock")
    return {
        "display_name": name,
        "label": f"{core} ({label_gender}, {tier})",
        "tagline": TIER_TAGLINES[tier],
        "tone": f"{core} {gender} personality with {tier.lower()} intensity.",
        "signature": f"{name} online.",
        "affinity": abilities[:3],
        "sample_lines": [
            f"{name}: reading the signal.",
            f"{name}: keeping the node coherent.",
            f"{name}: personality band {tier.lower()} is active.",
        ],
        "gender": gender,
        "tier": tier,
        "power": tier_power,
        "stat_bonus": {
            "attack": max(0, tier_power - 1 if core in {'Rebel','Parasite','Tactician'} else tier_power // 2),
            "defense": max(0, tier_power - 1 if core in {'Vault','Guardian'} else tier_power // 2),
            "insight": max(0, tier_power - 1 if core in {'Scientist','Oracle','Sage'} else tier_power // 2),
            "charm": max(0, tier_power - 1 if core in {'Companion','Siren','Muse'} else tier_power // 3),
            "stability": max(0, tier_power - 1 if core in {'Vault','Sage','Scientist'} else tier_power // 3),
        },
        "abilities": abilities,
    }

class PersonalityEngine:
    def __init__(self):
        self.core = "Scientist"
        self.variant = "female"
        self.tier = "Epic"

    def set_profile(self, core: str, variant: str, tier: str | None = None):
        if core in CORE_DEFS and CORE_DEFS[core][1]:
            self.core = core
        if variant in {"female", "male"}:
            self.variant = variant
        if tier in TIERS:
            self.tier = tier

    def profile(self):
        rarity, unlocked, summary = CORE_DEFS[self.core]
        tier = self.tier if self.tier in TIERS else rarity
        card = _variant(self.core, self.variant, tier)
        return card | {
            "core": self.core,
            "variant": self.variant,
            "rarity": tier,
            "base_rarity": rarity,
            "summary": summary,
            "unlocked": bool(unlocked),
        }

    def library(self):
        data = []
        for core, (base_rarity, unlocked, summary) in CORE_DEFS.items():
            base_rank = TIER_POWER[base_rarity]
            for gender in ["female", "male"]:
                for tier in TIERS:
                    card = _variant(core, gender, tier)
                    tier_rank = TIER_POWER[tier]
                    card.update({
                        "core": core,
                        "variant": gender,
                        "tier": tier,
                        "rarity": tier,
                        "unlocked": bool(unlocked and tier_rank <= base_rank),
                        "summary": summary,
                        "active": self.core == core and self.variant == gender and self.tier == tier,
                    })
                    data.append(card)
        return data
