SKILL_DEFS = [
    ("Signal Parsing", "Boosts event clarity and context analysis."),
    ("Market Foresight", "Improves analytics and market decisions."),
    ("Vaultcraft", "Improves gear quality and inventory control."),
    ("Charm Protocol", "Enhances bonding, trust, and social outcomes."),
    ("Glitch Tolerance", "Reduces corruption penalties."),
    ("Daemon Sense", "Improves rare event discovery."),
    ("Codex Memory", "Unlocks lore faster and preserves findings."),
    ("Patchwork", "Improves recovery from negative states."),
    ("Scavenger", "Increases loot and credits from rewards."),
    ("Core Sync", "Strengthens active core affinities."),
    ("Field Lab", "Improves scientist/oracle testing actions."),
    ("Broadcast", "Improves social and stream-facing systems."),
]


class SkillsEngine:
    def __init__(self):
        self.skill_points = 3
        self.skills = [
            {
                "id": f"skill_{i}",
                "name": name,
                "description": desc,
                "level": 0,
                "max_level": 5,
                "affinity": "Scientist" if i in (0, 1, 5, 10) else "Universal",
                "base_cost": 1,
            }
            for i, (name, desc) in enumerate(SKILL_DEFS)
        ]

    def next_cost(self, skill: dict) -> int:
        level = int((skill or {}).get("level", 0))
        return min(5, 1 + level)

    def get_skill(self, index_or_id):
        if isinstance(index_or_id, str):
            for idx, skill in enumerate(self.skills):
                if skill.get("id") == index_or_id:
                    return idx, skill
            return None, None
        idx = int(index_or_id)
        if 0 <= idx < len(self.skills):
            return idx, self.skills[idx]
        return None, None

    def upgrade(self, index_or_id) -> bool:
        idx, skill = self.get_skill(index_or_id)
        if skill is None:
            return False
        if skill["level"] >= skill["max_level"]:
            return False
        cost = self.next_cost(skill)
        if self.skill_points < cost:
            return False
        skill["level"] += 1
        self.skill_points -= cost
        return True
