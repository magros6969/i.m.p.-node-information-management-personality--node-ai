import json
import os

class CharacterManager:
    def __init__(self, folder):
        self.folder = folder
        os.makedirs(folder, exist_ok=True)
        if not os.listdir(folder):
            self._create_default()

    def _create_default(self):
        scientist = {
            "name": "Dr Astra Voss",
            "description": "A brilliant female scientist with a slightly sultry tone.",
            "system_prompt": "You are a brilliant female scientist with a slightly sultry tone.",
            "scenario": "A softly lit lab full of impossible instruments.",
            "tags": ["female", "scientist", "smart", "sultry"]
        }
        with open(os.path.join(self.folder, "scientist.json"), "w", encoding="utf-8") as f:
            json.dump(scientist, f, indent=2)

    def list(self):
        return [f[:-5] for f in os.listdir(self.folder) if f.endswith(".json")]

    def exists(self, name):
        return os.path.exists(os.path.join(self.folder, name + ".json"))

    def get(self, name):
        with open(os.path.join(self.folder, name + ".json"), "r", encoding="utf-8") as f:
            raw = json.load(f)
        return self._normalize(raw)

    def get_default(self):
        items = self.list()
        return items[0] if items else None

    def _normalize(self, raw):
        if raw.get("spec") == "chara_card_v2":
            data = raw.get("data", {})
            return {
                "name": data.get("name", "Unknown"),
                "description": data.get("description", ""),
                "personality": data.get("personality", ""),
                "first_mes": data.get("first_mes", ""),
                "scenario": data.get("scenario", ""),
                "system_prompt": data.get("system_prompt", ""),
                "post_history_instructions": data.get("post_history_instructions", ""),
                "mes_example": data.get("mes_example", ""),
                "tags": data.get("tags", []),
                "avatar": data.get("avatar", ""),
                "creator": data.get("creator", ""),
            }
        return raw

    def summary(self, card):
        parts = [
            f"NAME: {card.get('name', '')}",
            f"TAGS: {', '.join(card.get('tags', []))}",
            "",
            "DESCRIPTION:",
            card.get("description", ""),
            "",
            "SCENARIO:",
            card.get("scenario", ""),
            "",
            "FIRST MESSAGE:",
            card.get("first_mes", ""),
            "",
            "SYSTEM PROMPT:",
            card.get("system_prompt", ""),
            "",
            "AVATAR:",
            card.get("avatar", ""),
        ]
        return "\n".join(parts)

    def export_card(self, card):
        return json.dumps(card, indent=2)

    def export_lorebook(self, card):
        lore = {
            "name": f"{card.get('name', 'Character')} Lorebook",
            "entries": [
                {
                    "keys": [card.get("name", ""), "character"],
                    "content": card.get("description", ""),
                    "comment": "Imported character description"
                },
                {
                    "keys": ["scenario", card.get("name", "")],
                    "content": card.get("scenario", ""),
                    "comment": "Imported scenario"
                }
            ]
        }
        return json.dumps(lore, indent=2)
