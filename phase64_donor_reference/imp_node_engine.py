from systems.memory import ConversationMemory
from systems.chub_connector import ChubConnector
from systems.character_manager import CharacterManager
from systems.avatar_engine import AvatarEngine
from systems.local_character_engine import LocalCharacterEngine

class IMPNodeEngine:
    def __init__(self):
        self.memory = ConversationMemory()
        self.chub = ChubConnector()
        self.characters = CharacterManager("characters")
        self.active_character = self.characters.get_default()
        self.avatar = AvatarEngine()
        self.local_engine = LocalCharacterEngine()
        self.use_chub = False
        self.fallback_to_local = True
        if self.active_character:
            self.avatar.set_from_character(self.characters.get(self.active_character))

    def configure_chub(self, url, key):
        self.chub.configure(url, key)
        return "Chub configured"

    def set_use_chub(self, enabled):
        self.use_chub = bool(enabled)
        return f"Chub mode {'enabled' if self.use_chub else 'disabled'}"

    def set_fallback_to_local(self, enabled):
        self.fallback_to_local = bool(enabled)
        return f"Local fallback {'enabled' if self.fallback_to_local else 'disabled'}"

    def get_runtime_status(self):
        return {
            "use_chub": self.use_chub,
            "fallback_to_local": self.fallback_to_local,
            "active_character": self.active_character,
        }

    def list_characters(self):
        return self.characters.list()

    def set_character(self, name):
        if self.characters.exists(name):
            self.active_character = name
            self.avatar.set_from_character(self.characters.get(name))
            self.memory.clear()
            return True, f"Character set to {name}"
        return False, f"Character not found: {name}"

    def get_active_character(self):
        return self.active_character

    def get_active_character_summary(self):
        card = self.characters.get(self.active_character)
        return self.characters.summary(card)

    def get_avatar_payload(self):
        card = self.characters.get(self.active_character)
        return self.avatar.render_payload(card)

    def _local_chat(self, text):
        card = self.characters.get(self.active_character)
        reply = self.local_engine.reply(text, card, self.memory.get_messages())
        self.memory.add_user(text)
        self.memory.add_ai(reply)
        self.avatar.set_expression("talk")
        return True, reply, "Local engine reply."

    def chat(self, text):
        card = self.characters.get(self.active_character)

        if not self.use_chub:
            return self._local_chat(text)

        history = self.memory.get_messages()
        ok, reply = self.chub.chat(text, history, card)

        if ok:
            self.memory.add_user(text)
            self.memory.add_ai(reply)
            self.avatar.set_expression("talk")
            return True, reply, "Chub reply received."

        if self.fallback_to_local:
            ok2, reply2, msg2 = self._local_chat(text)
            return ok2, reply2, f"Chub unavailable. {msg2}"

        self.avatar.set_expression("error")
        return False, reply, "Chub reply failed."

    def export_active_card(self):
        card = self.characters.get(self.active_character)
        return self.characters.export_card(card)

    def export_active_lorebook(self):
        card = self.characters.get(self.active_character)
        return self.characters.export_lorebook(card)
