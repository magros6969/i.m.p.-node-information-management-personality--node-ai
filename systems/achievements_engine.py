class AchievementsEngine:
    def __init__(self):
        self.achievements = {
            "first_purchase": {"title": "First Acquisition", "desc": "Buy your first black-market item.", "unlocked": False, "category": "Inventory"},
            "first_equip": {"title": "Interface Online", "desc": "Equip your first gear piece.", "unlocked": False, "category": "RPG"},
            "three_skills": {"title": "Lab Work", "desc": "Spend 3 skill points.", "unlocked": False, "category": "Skills"},
            "export_packet": {"title": "Handshake Stub", "desc": "Export your first social packet.", "unlocked": False, "category": "Social"},
            "first_friend": {"title": "Network Pulse", "desc": "Add a friend code.", "unlocked": False, "category": "Social"},
            "first_feed": {"title": "Keep It Alive", "desc": "Feed your first data-familiar.", "unlocked": False, "category": "Pet"},
            "repo_runner": {"title": "Repository Runner", "desc": "Trigger 5 repository/code reactions.", "unlocked": False, "category": "Activity"},
            "research_rabbit": {"title": "Research Rabbit Hole", "desc": "Trigger 5 research/documentation reactions.", "unlocked": False, "category": "Activity"},
            "night_builder": {"title": "Late Night Builder", "desc": "Perform 5 actions after hours.", "unlocked": False, "category": "Activity"},
            "pet_keeper": {"title": "Signal Keeper", "desc": "Raise familiar bond to 40 or more.", "unlocked": False, "category": "Pet"},
            "market_watcher": {"title": "Tape Reader", "desc": "Perform 5 market actions.", "unlocked": False, "category": "Market"},
            "level_five": {"title": "Shell Growth", "desc": "Reach level 5.", "unlocked": False, "category": "RPG"},
            "lore_hunter": {"title": "Codex Diver", "desc": "Unlock 10 lore entries.", "unlocked": False, "category": "Lore"},
        }

    def unlock(self, key: str):
        if key in self.achievements:
            self.achievements[key]["unlocked"] = True

    def is_unlocked(self, key: str) -> bool:
        return bool(self.achievements.get(key, {}).get("unlocked"))

    def check_progress(self, stats: dict):
        stats = stats or {}
        if stats.get("friends", 0) >= 1:
            self.unlock("first_friend")
        if stats.get("feeds", 0) >= 1:
            self.unlock("first_feed")
        if stats.get("repo_events", 0) >= 5:
            self.unlock("repo_runner")
        if stats.get("research_events", 0) >= 5:
            self.unlock("research_rabbit")
        if stats.get("late_night_actions", 0) >= 5:
            self.unlock("night_builder")
        if stats.get("market_actions", 0) >= 5:
            self.unlock("market_watcher")
        if stats.get("level", 1) >= 5:
            self.unlock("level_five")
        if stats.get("pet_bond", 0) >= 40:
            self.unlock("pet_keeper")
        if stats.get("lore_entries", 0) >= 10:
            self.unlock("lore_hunter")
        if stats.get("spent_skill_points", 0) >= 3:
            self.unlock("three_skills")

    def list_entries(self):
        return [{"id": k, **v} for k, v in self.achievements.items()]
