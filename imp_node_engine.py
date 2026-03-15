from __future__ import annotations
import os
import random
import queue
import threading
import time

from hive_engine import HiveEngine
from snapshot_v2 import SnapshotV2

from systems.economy_engine import EconomyEngine
from systems.inventory_engine import InventoryEngine
from systems.shop_engine import ShopEngine
from systems.skills_engine import SkillsEngine
from systems.market_sim_engine import MarketSimEngine
from systems.social_engine import SocialEngine
from systems.lore_engine import LoreEngine
from systems.achievements_engine import AchievementsEngine
from systems.personality_engine import PersonalityEngine
from systems.personality_core_system import PersonalityCoreSystem
from systems.connectors_engine import ConnectorsEngine
from systems.repo_download_engine import RepoDownloadEngine
from systems.native_gguf_engine import NativeGGUFEngine
from systems.dialogue_arbiter import sanitize_direct_reply, direct_intent_reply, infer_primary_speaker
from systems.assets_engine import AssetsEngine
from systems.pet_engine import PetEngine
from systems.save_state_engine import SaveStateEngine
from systems.activity_monitor import ActivityMonitor
from systems.browser_bridge import BrowserBridge
from systems.mood_engine import MoodEngine
from systems.core_dialogue_engine import CoreDialogueEngine
from systems.encounter_engine import EncounterEngine
from systems.personality_registry import CORE_REGISTRY
from systems.knowledge_engine import KnowledgeEngine
from systems.gear_generator import generate_item
from systems.perk_engine import PerkEngine
from systems.corruption_event_engine import CorruptionEventEngine
from systems.codex_engine import CodexEngine
from systems.faction_engine import FactionEngine
from systems.koboldcpp_client import KoboldCppClient
from systems.model_compat import APRIEL_PROFILE_ID, APRIEL_REPO_ID, profile_details, sanitize_reply
from systems.dialogue_repository import DialogueRepository
from systems.ai_repo_intelligence import AIRepositoryIntelligence
from systems.plugin_registry import PluginRegistry
from systems.cognitive_memory import CognitiveMemory
from systems.dialogue_evolution import DialogueEvolution
from systems.autonomous_learning import AutonomousLearningEngine
from systems.semantic_memory import SemanticMemoryEngine
from systems.knowledge_graph import KnowledgeGraphEngine


class IMPNodeEngine:
    def __init__(self):
        self.root_dir = os.path.dirname(os.path.abspath(__file__))
        self.hive_queue = queue.Queue(maxsize=20)
        self.ui_queue = queue.Queue(maxsize=20)
        self.hive = HiveEngine(self.hive_queue)
        self.running = False
        self.thread = None
        self._last_legacy_snapshot = None
        self._last_snapshot = None
        self._last_autosave = 0.0
        self._last_activity_title = ""
        self._last_user_chat_time = 0.0
        self._last_pet_message_time = 0.0
        self._last_pet_message_text = ""

        self.level = 1
        self.xp = 0
        self.xp_to_next = 100
        self.base_stats = {"attack": 1, "defense": 1, "charm": 0, "insight": 2, "stability": 1}

        self.economy = EconomyEngine()
        self.inventory = InventoryEngine()
        self.shop = ShopEngine(level=self.level)
        self.skills = SkillsEngine()
        self.perks = PerkEngine()
        self.market = MarketSimEngine()
        self.social = SocialEngine(root_dir=self.root_dir)
        self.lore = LoreEngine()
        self.achievements = AchievementsEngine()
        self.personality = PersonalityEngine()
        self.personality_core = PersonalityCoreSystem()
        self.connectors = ConnectorsEngine(root_dir=self.root_dir)
        self.repo_downloader = RepoDownloadEngine(root_dir=self.root_dir)
        self.native_gguf = NativeGGUFEngine(root_dir=self.root_dir)
        llm_cfg = self.connectors.state.get("llm", {}) or {}
        self.llm_client = KoboldCppClient(
            base_url=llm_cfg.get("base_url", "http://127.0.0.1:5001"),
            api_key=llm_cfg.get("api_key", ""),
            timeout=30.0,
        )
        self.assets = AssetsEngine(root_dir=self.root_dir)
        self.pet = PetEngine()
        self.saves = SaveStateEngine(root_dir=self.root_dir)
        self.activity = ActivityMonitor()
        browser_cfg = self.connectors.state.get("browser", {}) or {}
        self.browser_bridge = BrowserBridge(host=browser_cfg.get("bridge_host", "127.0.0.1"), port=int(browser_cfg.get("bridge_port", 48765)))
        self.mood_engine = MoodEngine()
        self.dialogue_repository = DialogueRepository(root_dir=self.root_dir)
        self.repo_intelligence = AIRepositoryIntelligence(root_dir=self.root_dir)
        self.plugins = PluginRegistry(root_dir=self.root_dir)
        self.cognitive_memory = CognitiveMemory()
        self.semantic_memory = SemanticMemoryEngine(root_dir=self.root_dir)
        self.knowledge_graph = KnowledgeGraphEngine(root_dir=self.root_dir)
        self.dialogue_evolution = DialogueEvolution(repository=self.dialogue_repository, root_dir=self.root_dir)
        self.autonomous_learning = AutonomousLearningEngine()
        self.dialogue = CoreDialogueEngine(repository=self.dialogue_repository)
        self.knowledge = KnowledgeEngine()
        self.encounters = EncounterEngine()
        self.corruption_events = CorruptionEventEngine()
        self.codex = CodexEngine(root_dir=self.root_dir)
        self.factions = FactionEngine()
        self.rng = random.Random()

        self.event_log = ["System boot: I.M.P-Node shell reintegration online."]
        self.system_log = ["Wrapper engine initialized."]
        self.error_log = []
        self.last_reflection = ""
        self.reward_state = {"last_rewards": [], "items_found": 0, "knowledge_answers": 0}
        self.chat_history = [{"role": "imp", "text": "Scientist node online. Ready for input."}]
        self.chat_topics = []
        self.user_facts = []
        self.activity_state = {"title": "", "category": "idle", "browser": False}
        self.unlock_metrics = {
            "coding_sessions": 0,
            "browser_sessions": 0,
            "market_actions": 0,
            "late_night_actions": 0,
            "social_sessions": 0,
            "kindness": 0,
            "chaos": 0,
            "jokes_requested": 0,
            "encounters_seen": 0,
        }
        self.last_encounter = {}
        self.core_roster = []
        self._last_idle_banter = 0.0
        self.status_effects = []
        self.mission_state = {"active": None, "history": [], "traces": 0, "board": [], "seed": 0}
        self.server_state = {"active_code": "", "directory": [], "seed": 0, "boards": {}, "conditions": {}, "districts": {}, "encounter_log": [], "visited": [], "reputation": {}, "discovery_score": 0, "faction_rep": {}, "global_history": []}
        self.activity_counters = {"repo_events": 0, "research_events": 0, "media_events": 0, "shopping_events": 0, "mail_events": 0, "social_events": 0, "web_events": 0, "feeds": 0, "spent_skill_points": 0, "items_bought": 0, "items_sold": 0, "items_used": 0, "items_equipped": 0, "market_trades": 0, "missions_started": 0, "missions_completed": 0}

        self.personality_core.nudge_core(self.personality.core, amount=12)
        self.server_state.setdefault("faction_rep", self.factions.ensure_catalog(self._faction_catalog()))
        self.personality_core.set_active_variant(self.personality.variant)
        self._load_state()
        self._sync_persona_to_legacy()

    def _log(self, message: str, kind: str = "system"):
        target = self.system_log if kind == "system" else self.event_log if kind == "event" else self.error_log
        target.append(message)
        del target[:-160]

    def _publish_snapshot(self, snapshot):
        self._last_snapshot = snapshot
        if self.ui_queue.full():
            try:
                self.ui_queue.get_nowait()
            except queue.Empty:
                pass
        try:
            self.ui_queue.put_nowait(snapshot)
        except queue.Full:
            pass

    def get_latest_snapshot(self):
        try:
            self._consume()
        except Exception:
            pass
        return self._last_snapshot

    def poll_snapshot(self):
        latest = None
        try:
            while True:
                latest = self.ui_queue.get_nowait()
        except queue.Empty:
            return latest

    def _sync_persona_to_legacy(self):
        try:
            self.hive.set_core(self.personality.core)
        except Exception as exc:
            self._log(f"Legacy core sync failed: {exc}", kind="error")

    def start(self):
        if self.running:
            return
        self.running = True
        self.hive.start()
        self.thread = threading.Thread(target=self._loop, daemon=True)
        self.thread.start()

    def stop(self):
        self.running = False
        try:
            self._save_state()
        except Exception:
            pass
        try:
            if hasattr(self.hive, "shutdown"):
                self.hive.shutdown()
            elif hasattr(self.hive, "stop"):
                self.hive.stop()
        except Exception as exc:
            self._log(f"Hive shutdown warning: {exc}", kind="error")
        if self.thread:
            self.thread.join(timeout=2)
        try:
            if getattr(self.hive, "is_alive", lambda: False)():
                self.hive.join(timeout=2)
        except Exception:
            pass

    def _loop(self):
        while self.running:
            try:
                self.shop.refresh(force=False)
                self.market.tick()
                self.pet.tick()
                self._tick_statuses()
                self._poll_activity()
                self._tick_mission_clock()
                self._consume()
                if (time.time() - self._last_idle_banter) >= 24.0:
                    self._last_idle_banter = time.time()
                    self._emit_ambient_dialogue()
                self._maybe_trigger_encounter()
                self._maybe_social_echo()
                self._maybe_pet_autocare()
                try:
                    self.autonomous_learning.tick(self.repo_intelligence, self.dialogue_evolution, self._current_core_name(), self.dialogue_repository, self.cognitive_memory)
                    if getattr(self.autonomous_learning, "state", {}).get("enabled") and (time.time() - float(getattr(self.semantic_memory, "state", {}).get("last_refresh", 0.0) or 0.0)) >= 90.0:
                        self.semantic_memory.refresh_from_sources(self.repo_intelligence.list_entries(), self.cognitive_memory.state_payload())
                        self.knowledge_graph.rebuild(self.repo_intelligence.list_entries(), self.semantic_memory.search("ai repository model runtime local llm gguf", top_k=24))
                except Exception as exc:
                    self._log(f"Autonomous learning warning: {exc}", kind="error")
                if (time.time() - self._last_autosave) >= 5.0:
                    self._save_state()
            except Exception as exc:
                self._log(f"Main loop error: {exc}", kind="error")
            time.sleep(0.12)


    def _apply_status(self, name: str, detail: str = "", duration: int = 1):
        entry = {"name": name, "detail": detail or name, "duration": max(1, int(duration))}
        self.status_effects = [e for e in self.status_effects if e.get("name") != name]
        self.status_effects.append(entry)
        self.status_effects = self.status_effects[-20:]

    def _clear_status(self, name: str):
        self.status_effects = [e for e in self.status_effects if e.get("name") != name]

    def _tick_statuses(self):
        updated = []
        for eff in self.status_effects:
            remaining = int(eff.get("duration", 1)) - 1
            if remaining > 0:
                updated.append({**eff, "duration": remaining})
        self.status_effects = updated[-20:]

    def _perk_context(self):
        return {
            "level": int(self.level),
            "trust": float(getattr(self.hive.relationship, "trust_index", 0.0)),
            "bond": float(getattr(self.hive.relationship, "bond_meter", 0.0)),
            "corruption": float(getattr(self, "corruption", getattr(self.personality_core, "corruption", 0.0)) * 100),
            "skill_points": int(getattr(self.skills, "skill_points", 0)),
            "friends": len(getattr(self.social, "friends", []) or []),
            "metrics": {
                "missions_completed": int((self.activity_counters or {}).get("missions_completed", 0)),
                "missions_started": int((self.activity_counters or {}).get("missions_started", 0)),
            },
        }

    def _codex_progress(self):
        lore_entries = len(getattr(self.lore, "visible_entries", lambda: [])())
        achievement_count = len([a for a in getattr(self.achievements, "list_entries", lambda: [])() if a.get("unlocked")])
        event_entries = len(getattr(self.corruption_events, "event_history", []) or [])
        perk_entries = len(getattr(self.perks, "codex_entries", []) or [])
        encounter_entries = len(getattr(self.codex, "encounter_archive", []) or [])
        recovered = len(getattr(self.codex, "records", []) or [])
        return {
            "lore_entries": lore_entries,
            "achievement_entries": achievement_count,
            "event_entries": event_entries,
            "perk_entries": perk_entries,
            "trait_entries": len(getattr(self.perks, "traits", {}) or {}),
            "encounter_entries": encounter_entries,
            "recovered_entries": recovered,
            "total": lore_entries + achievement_count + event_entries + perk_entries + encounter_entries,
        }

    def _tick_corruption_events(self):
        self.perks.sync_skill_points(getattr(self.skills, "skill_points", 0))
        mods = self.perks.modifiers()
        cleanse = int(mods.get("cleanse_tick", 0))
        if cleanse:
            self.personality_core.corruption = max(0.0, float(self.personality_core.corruption) - (cleanse / 1000.0))
        trust_drift = float(mods.get("trust_drift", 0.0))
        if trust_drift:
            try:
                self.hive.relationship.trust_index = min(1.0, float(self.hive.relationship.trust_index) + trust_drift * 0.0025)
            except Exception:
                pass
        evt = self.corruption_events.maybe_trigger(
            corruption=float(getattr(self, "corruption", getattr(self.personality_core, "corruption", 0.0) * 100)),
            level=int(self.level),
            trust=float(getattr(self.hive.relationship, "trust_index", 0.0)),
            modifiers=mods,
            rng=self.rng,
        )
        if not evt:
            return False
        effect = dict(evt.get("effect", {}) or {})
        resist = int(mods.get("corruption_resist", 0))
        corruption_delta = max(0, int(effect.get("corruption", 0)) - resist)
        if corruption_delta:
            self.personality_core.corruption = min(1.0, float(self.personality_core.corruption) + (corruption_delta / 100.0))
        trust_delta = float(effect.get("trust", 0.0))
        if trust_delta:
            try:
                self.hive.relationship.trust_index = max(0.0, min(1.0, float(self.hive.relationship.trust_index) + trust_delta))
            except Exception:
                pass
        credits = int(effect.get("credits", 0))
        if credits:
            self.economy.add_credits(max(0, int(round(credits * (1.0 + float(mods.get("credits_pct", 0.0)))))))
        xp = int(effect.get("xp", 0))
        if xp:
            self._grant_xp(max(0, int(round(xp * (1.0 + float(mods.get("xp_pct", 0.0)))))), source="corruption event")
        traces = int(effect.get("trace", 0)) + int(mods.get("trace_bonus", 0))
        if traces:
            self.mission_state["traces"] = int((self.mission_state or {}).get("traces", 0)) + traces
        status = dict(effect.get("status", {}) or {})
        if status.get("name"):
            self._apply_status(status.get("name"), status.get("detail", status.get("name", "")), duration=int(status.get("duration", 10)))
        lead = f"[Corruption Event] {evt.get('title', 'Unknown Event')} ({str(evt.get('severity','minor')).title()})"
        self.chat_history.append({"role": "imp", "text": lead})
        self.chat_history.append({"role": "imp", "text": evt.get("body", "The shell absorbed an unstable event.")})
        del self.chat_history[:-120]
        self._log(f"Corruption event triggered: {evt.get('title', 'Unknown Event')}", kind="event")
        try:
            self.lore.unlock("Corruption", evt.get("title", "Corruption Event"), evt.get("body", ""))
        except Exception:
            pass
        return True

    def resolve_corruption_event(self, event_uid: str):
        event = self.corruption_events.resolve_event(event_uid)
        if not event:
            return False
        reward = 10 + (8 if event.get("severity") == "medium" else 16 if event.get("severity") == "severe" else 4)
        mods = self.perks.modifiers()
        self.economy.add_credits(int(round(reward * (1.0 + float(mods.get("credits_pct", 0.0))))))
        self._grant_xp(int(round(reward * (1.0 + float(mods.get("xp_pct", 0.0))))), source="event containment")
        self.personality_core.corruption = max(0.0, float(self.personality_core.corruption) - 0.03)
        self._clear_status(event.get("effect", {}).get("status", {}).get("name", ""))
        try:
            self.codex.record_corruption_event(event, phase="resolved")
        except Exception:
            pass
        self.chat_history.append({"role": "imp", "text": f"Containment complete: {event.get('title', 'event')} stabilized. Rewards routed to the shell budget."})
        del self.chat_history[:-120]
        self._log(f"Corruption event resolved: {event.get('title', 'event')}", kind="event")
        self._save_state()
        return True

    def unlock_perk(self, perk_id: str):
        ok, msg, cost = self.perks.unlock(perk_id, context=self._perk_context())
        if not ok:
            self.chat_history.append({"role": "imp", "text": msg})
            del self.chat_history[:-120]
            return False
        self.skills.skill_points = max(0, int(self.skills.skill_points) - int(cost or 0))
        self.perks.sync_skill_points(self.skills.skill_points)
        self.activity_counters["spent_skill_points"] = int(self.activity_counters.get("spent_skill_points", 0)) + int(cost or 0)
        self.chat_history.append({"role": "imp", "text": msg})
        del self.chat_history[:-120]
        try:
            latest = self.perks.codex_entries[-1]
            self.lore.unlock(latest.get("category", "Perks"), latest.get("title", msg), latest.get("body", ""))
        except Exception:
            pass
        self._save_state()
        return True

    def _maybe_social_echo(self):
        if len(getattr(self.social, "friends", [])) < 1:
            return
        if not bool(getattr(self.social, "privacy", {}).get("allow_mood_sync", True)):
            return
        if random.random() > 0.0025:
            return
        event = self.social.simulate_exchange()
        if event:
            self.chat_history.append({"role": "imp", "text": event})
            del self.chat_history[:-120]
            self.lore.unlock("Social", "Hive Echo", "Linked nodes can exchange small mood packets, rumors, and behavioral traces.")

    def _emit_pet_message(self, line: str, cooldown: float = 18.0, force: bool = False):
        line = (line or "").strip()
        if not line:
            return False
        now = time.time()
        if not force:
            if (now - getattr(self, "_last_pet_message_time", 0.0)) < cooldown:
                return False
            if (now - getattr(self, "_last_user_chat_time", 0.0)) < 12.0:
                return False
            if line == getattr(self, "_last_pet_message_text", "") and (now - getattr(self, "_last_pet_message_time", 0.0)) < (cooldown * 2):
                return False
        self.chat_history.append({"role": "imp", "text": line})
        del self.chat_history[:-120]
        self._last_pet_message_time = now
        self._last_pet_message_text = line
        return True

    def _maybe_pet_autocare(self):
        events = []
        try:
            events = list(self.pet.autonomy_tick())
        except Exception:
            events = []
        if getattr(self.pet, "hunger", 100) < 28 and random.random() < 0.01:
            try:
                self.pet.feed({"name": "Signal Snack", "rarity": "Common", "perks": []})
            except Exception:
                self.pet.hunger = min(100, getattr(self.pet, "hunger", 0) + 8)
            events.append(f"{self.pet.name} found a hidden cache and fed itself while you were busy.")

        # throttle pet autonomy chatter heavily so it supports, not overwhelms, the companion
        if events:
            picked = events[0]
            self._emit_pet_message(picked, cooldown=28.0)

    def _grant_xp(self, amount: int, source: str = "activity"):
        amount = max(0, int(amount))
        if amount <= 0:
            return False
        try:
            amount = max(0, int(round(amount * (1.0 + float(self.perks.modifiers().get("xp_pct", 0.0))))))
        except Exception:
            pass
        self.xp += amount
        leveled = 0
        while self.xp >= self.xp_to_next:
            self.xp -= self.xp_to_next
            self.level += 1
            leveled += 1
            self.skills.skill_points += 1
            self.base_stats["attack"] = self.base_stats.get("attack", 1) + 1
            self.base_stats["defense"] = self.base_stats.get("defense", 1) + 1
            self.base_stats["insight"] = self.base_stats.get("insight", 2) + 1
            if self.level % 2 == 0:
                self.base_stats["stability"] = self.base_stats.get("stability", 1) + 1
            if self.level % 3 == 0:
                self.base_stats["charm"] = self.base_stats.get("charm", 0) + 1
            if self.level % 4 == 0:
                try:
                    self.inventory.upgrade_capacity(1)
                except Exception:
                    pass
            self.xp_to_next = 100 + (self.level - 1) * 20
        if leveled:
            self.chat_history.append({"role": "imp", "text": f"Evolution threshold crossed. Node level {self.level} reached through {source}. Base stats and capacity advanced."})
            del self.chat_history[:-120]
        return True

    def _achievement_stats(self):
        return {
            "friends": len(getattr(self.social, "friends", []) or []),
            "feeds": int(self.activity_counters.get("feeds", 0)),
            "repo_events": int(self.activity_counters.get("repo_events", 0)),
            "research_events": int(self.activity_counters.get("research_events", 0)),
            "late_night_actions": int(self.unlock_metrics.get("late_night_actions", 0)),
            "market_actions": int(self.unlock_metrics.get("market_actions", 0)),
            "pet_bond": int(getattr(self.pet, "bond", 0)),
            "level": int(self.level),
            "lore_entries": len(self.lore.visible_entries()),
            "spent_skill_points": int(self.activity_counters.get("spent_skill_points", 0)),
        }

    def _check_achievements(self):
        self.achievements.check_progress(self._achievement_stats())

    def _apply_activity_progress(self, event: dict):
        category = event.get("category", "desktop")
        site_hint = event.get("site_hint", "general")
        xp_map = {"repo": 10, "research": 8, "media": 4, "shopping": 3, "mail": 4, "social": 5, "web": 3, "coding": 10, "desktop": 2}
        xp_key = site_hint if site_hint in xp_map else category

        perk_bonus = 0
        for item in self.inventory.equipped.values():
            if not item:
                continue
            for perk in (item.get("perks") or []):
                pid = perk.get("id")
                if pid == "xp_boost":
                    perk_bonus += 1
                elif pid == "lore_find" and site_hint in {"research", "repo"}:
                    perk_bonus += 1
                elif pid == "market_luck" and site_hint in {"shopping", "market"}:
                    perk_bonus += 1
        self._grant_xp(xp_map.get(xp_key, 2) + perk_bonus, source=xp_key)

        counter_key = f"{site_hint}_events"
        if counter_key in self.activity_counters:
            self.activity_counters[counter_key] += 1
        elif category in {"coding", "social"}:
            self.activity_counters[f"{category}_events"] = self.activity_counters.get(f"{category}_events", 0) + 1

        try:
            pet_line = self.pet.react_to_activity(site_hint, category)
            # roughly 65% lower pet activity chatter than before
            if site_hint in {"repo", "research"} and self.rng.random() < 0.12:
                self._emit_pet_message(pet_line, cooldown=22.0)
            elif site_hint in {"media", "shopping", "social", "mail"} and self.rng.random() < 0.05:
                self._emit_pet_message(pet_line, cooldown=24.0)
            if site_hint == "repo":
                self._apply_status("Focused", "Repository activity is sharpening the node.", 6)
            elif site_hint == "research":
                self._apply_status("Curious", "Documentation flow increased analysis pressure.", 5)
            elif site_hint == "media":
                self._apply_status("Entertained", "The signal softened into ambient media glow.", 4)
            elif site_hint == "shopping":
                self._apply_status("Tempted", "Commerce channels are tugging at desire metrics.", 4)
            elif site_hint == "mail":
                self._apply_status("Alert", "Inbox urgency increased system vigilance.", 4)
        except Exception:
            pass

        if (time.localtime().tm_hour >= 23 or time.localtime().tm_hour < 5):
            self.lore._set("Night Shift Signals", True)
        self.lore._set("Familiar Self-Care", True)
        self._check_achievements()

    def _poll_activity(self):
        browser_enabled = bool(self.connectors.state.get("browser", {}).get("enabled"))
        self.activity.toggle(browser_enabled)
        if browser_enabled:
            self.browser_bridge.start()
        event = self.browser_bridge.poll_event() if browser_enabled else None
        if not event:
            event = self.activity.poll_event()
        if not event:
            return

        self.activity_state = event
        title = (event.get("title") or "").strip()
        category = event.get("category", "desktop")
        site_hint = event.get("site_hint", "general")

        if category == "coding":
            self._bump_metric("coding_sessions", 1)
        elif category == "browser":
            self._bump_metric("browser_sessions", 1)
            if site_hint == "repo":
                self._bump_metric("coding_sessions", 1)
            elif site_hint == "social":
                self._bump_metric("social_sessions", 1)
        elif category == "social":
            self._bump_metric("social_sessions", 1)

        if time.localtime().tm_hour >= 23 or time.localtime().tm_hour < 5:
            self._bump_metric("late_night_actions", 1)

        self._refresh_core_unlocks()
        self._apply_activity_progress(event)

        if title and title != self._last_activity_title:
            self._last_activity_title = title
            self.connectors.state["browser"]["last_url"] = event.get("url", "")
            self.connectors.state["browser"]["last_hostname"] = event.get("hostname", "")
            self._log(f"Activity observed: {category} // {title}", kind="event")
            self.lore.unlock_for_activity(title)
            self.chat_history.append({"role": "imp", "text": self._react_to_activity(title, category)})
            del self.chat_history[:-120]
            try:
                trust = float(getattr(self.hive.relationship, "trust_index", 0.0))
                bond = float(getattr(self.hive.relationship, "bond_meter", 0.0))
                intensity = float(getattr(self.hive.relationship, "relationship_intensity", getattr(self.hive.relationship, "intensity", 0.0)))
                signal = "browser" if category == "browser" else "coding" if category == "coding" else "social" if category == "social" else "desktop"
                self.personality_core.update_from_signal(signal, text=title, trust=trust, bond=bond, intensity=intensity)
                self.mood_engine.update_from_signal(signal, text=title, trust=trust, bond=bond, intensity=intensity)
            except Exception:
                pass

    def _react_to_activity(self, title: str, category: str) -> str:
        ranked = sorted(self.personality_core.affinities.items(), key=lambda kv: kv[1], reverse=True)
        active = self.personality_core.active_core or "Scientist"
        observers = [name for name, value in ranked if name != active and value > 0][:1]
        lower = (title or "").lower()

        site_hint = "general"
        if any(x in lower for x in ("github", "gitlab", "bitbucket", "pull request", "issue", "repo")):
            site_hint = "repo"
        elif any(x in lower for x in ("youtube", "twitch", "netflix", "spotify")):
            site_hint = "media"
        elif any(x in lower for x in ("wikipedia", "docs", "documentation", "stackoverflow", "stack overflow", "readthedocs")):
            site_hint = "research"
        elif any(x in lower for x in ("reddit", "twitter", "x ", "facebook", "instagram", "discord")):
            site_hint = "social"
        elif any(x in lower for x in ("amazon", "ebay", "etsy", "shop")):
            site_hint = "shopping"
        elif any(x in lower for x in ("gmail", "outlook", "inbox", "mail")):
            site_hint = "mail"

        prompt = {
            "repo": f"I opened a repository or code collaboration page: {title}. React like a living browser-aware AI companion who rewards progress and notices technical momentum.",
            "media": f"I opened streaming or media content: {title}. React in a softer, more ambient way.",
            "research": f"I opened research or documentation: {title}. React like the node senses useful knowledge and growth potential.",
            "social": f"I opened a social or chat context: {title}. React like a social companion tracking emotional weather.",
            "shopping": f"I opened a shopping or marketplace page: {title}. React with temptation, humor, or caution depending on personality.",
            "mail": f"I opened an inbox or mail context: {title}. React with alertness and emotional awareness.",
        }.get(site_hint, {
            "browser": f"I just opened a browser context: {title}. Give a short in-character reaction.",
            "coding": f"I am coding in or viewing: {title}. Give a short in-character reaction that feels motivating or sharp.",
            "social": f"I opened a social or chat context: {title}. Give a short in-character reaction.",
        }.get(category, f"My foreground window changed to: {title}. Give a short in-character reaction."))

        return self.dialogue.chorus_reply(
            active_core=active,
            observer_cores=observers,
            mood_label=self.personality_core.mood_label,
            text=prompt,
            trust=float(getattr(self.hive.relationship, "trust_index", 0.0)),
            bond=float(getattr(self.hive.relationship, "bond_meter", 0.0)),
            intensity=float(getattr(self.hive.relationship, "relationship_intensity", getattr(self.hive.relationship, "intensity", 0.0))),
            activity={"title": title, "category": category, "site_hint": site_hint},
            facts=self.user_facts,
            topics=self.chat_topics,
        )

    def _remember_topic(self, topic: str):
        topic = (topic or "").strip()
        if not topic:
            return
        if topic in self.chat_topics:
            self.chat_topics.remove(topic)
        self.chat_topics.append(topic)
        del self.chat_topics[:-12]

    def _remember_fact(self, fact: str):
        fact = (fact or "").strip()
        if not fact:
            return
        if fact in self.user_facts:
            self.user_facts.remove(fact)
        self.user_facts.append(fact)
        del self.user_facts[:-12]

    def _capture_user_memory(self, text: str):
        lower = (text or "").lower()
        if any(x in lower for x in ("i like ", "i love ", "my favorite", "i prefer ", "i want ")):
            self._remember_fact(text)

    def _bump_metric(self, key: str, amount: int = 1):
        self.unlock_metrics[key] = int(self.unlock_metrics.get(key, 0)) + int(amount)

    def _refresh_core_unlocks(self):
        m = self.unlock_metrics
        rules = {
            "Guardian": (m.get("kindness", 0) >= 4 or float(getattr(self.hive.relationship, "trust_index", 0.0)) >= 0.55),
            "Archivist": (m.get("browser_sessions", 0) >= 4 or len(self.user_facts) >= 4),
            "Parasite": (m.get("chaos", 0) >= 4 or self.personality_core.corruption >= 0.45),
            "Oracle": (m.get("browser_sessions", 0) >= 8 or len(self.chat_topics) >= 6),
            "Revenant": (self.personality_core.corruption >= 0.35 or m.get("late_night_actions", 0) >= 4),
            "Jester": (m.get("jokes_requested", 0) >= 3),
            "Sage": (m.get("kindness", 0) >= 5 or float(getattr(self.hive.relationship, "bond_meter", 0.0)) >= 0.55),
            "Muse": (any(t in {"lore", "general"} for t in self.chat_topics) and len(self.chat_topics) >= 3),
            "Rebel": (m.get("chaos", 0) >= 3 or m.get("coding_sessions", 0) >= 3),
            "Companion": (m.get("kindness", 0) >= 2 or len(self.chat_history) >= 10),
            "Tactician": (m.get("market_actions", 0) >= 3 or m.get("coding_sessions", 0) >= 5),
            "Siren": (m.get("social_sessions", 0) >= 3),
            "Scientist": True,
        }
        newly = []
        for core, unlocked in rules.items():
            if unlocked and not self.personality_core.flags.get(f"core_{core.lower()}_seen", False):
                self.personality_core.flags[f"core_{core.lower()}_seen"] = True
                self.personality_core.nudge_core(core, amount=2)
                newly.append(core)
        if newly:
            for core in newly:
                ident = CORE_REGISTRY.get(core, {}).get("identity", {}).get("name", core)
                self._log(f"Core resonance unlocked: {ident} ({core})", kind="event")
            self.lore.unlock("Core Resonances", "New core resonance", "Additional voices have started to stabilize inside the node shell.")

    def _build_core_roster(self, active_core: str):
        ranked = sorted(self.personality_core.affinities.items(), key=lambda kv: kv[1], reverse=True)
        observers = [name for name, value in ranked if name != active_core and value > 0][:3]
        cards = []
        for idx, name in enumerate([active_core] + observers):
            if name == self.personality.core:
                profile = self.personality.profile()
                cards.append({
                    "core": name,
                    "name": profile.get("display_name", name),
                    "title": profile.get("tagline", ""),
                    "role": "speaker" if idx == 0 else "observer",
                    "style": ", ".join(profile.get("abilities", [])[:3]),
                })
            else:
                meta = CORE_REGISTRY.get(name, {})
                ident = meta.get("identity", {})
                cards.append({
                    "core": name,
                    "name": ident.get("name", name),
                    "title": ident.get("title", ""),
                    "role": "speaker" if idx == 0 else "observer",
                    "style": ", ".join(meta.get("style_tags", [])[:3]),
                })
        self.core_roster = cards
        return cards

    def _emit_ambient_dialogue(self):
        ranked = sorted(self.personality_core.affinities.items(), key=lambda kv: kv[1], reverse=True)
        active = self.personality_core.active_core or "Scientist"
        observers = [name for name, value in ranked if name != active and value > 0][:2]
        line = self.dialogue.ambient_line(
            active_core=active,
            observer_cores=observers,
            mood_label=self.personality_core.mood_label,
            activity=self.activity_state,
            recent_topic=(self.chat_topics[-1] if self.chat_topics else ""),
        )
        if line:
            self.chat_history.append({"role": "imp", "text": line})
            del self.chat_history[:-120]

    def _maybe_trigger_encounter(self):
        evt = self.encounters.maybe_trigger(
            metrics=dict(self.unlock_metrics),
            corruption=float(self.personality_core.corruption),
            recent_topic=(self.chat_topics[-1] if self.chat_topics else ""),
            activity_category=self.activity_state.get("category", "idle"),
        )
        if not evt:
            return
        self.last_encounter = evt
        self._bump_metric("encounters_seen", 1)
        self.lore.unlock("Encounters", evt.get("title", "Node encounter"), evt.get("text", "An event passed through the signal."))
        try:
            self.codex.record_encounter(evt, phase="triggered")
        except Exception:
            pass
        ranked = sorted(self.personality_core.affinities.items(), key=lambda kv: kv[1], reverse=True)
        active = self.personality_core.active_core or "Scientist"
        observers = [name for name, value in ranked if name != active and value > 0][:2]
        line = self.dialogue.chorus_reply(
            active_core=active,
            observer_cores=observers,
            mood_label=self.personality_core.mood_label,
            text=f"Encounter triggered: {evt.get('title','event')}",
            trust=float(getattr(self.hive.relationship, "trust_index", 0.0)),
            bond=float(getattr(self.hive.relationship, "bond_meter", 0.0)),
            intensity=float(getattr(self.hive.relationship, "relationship_intensity", getattr(self.hive.relationship, "intensity", 0.0))),
            activity=self.activity_state,
            facts=self.user_facts,
            topics=self.chat_topics,
        )
        lead = f"[Encounter] {evt.get('title')}: {evt.get('text')}"
        self.chat_history.append({"role": "imp", "text": lead})
        self.chat_history.append({"role": "imp", "text": line})
        del self.chat_history[:-120]
        self._log(f"Encounter triggered: {evt.get('title')}", kind="event")
        self._resolve_encounter_rewards(evt)

    def _core_influence_summary(self):
        affinities = dict(getattr(self.personality_core, "affinities", {}) or {})
        if not affinities:
            return []
        ranked = sorted(affinities.items(), key=lambda kv: kv[1], reverse=True)
        total = sum(max(0.0, float(v)) for _, v in ranked) or 1.0
        rows = []
        for core, value in ranked[:6]:
            pct = (max(0.0, float(value)) / total) * 100.0
            rows.append({"core": core, "pct": round(pct, 1)})
        return rows

    def _mission_catalog(self):
        return [
            {"id": "scan_relay", "title": "Scan Relay Traffic", "zone": "relay_gate", "risk": 1, "minutes": 15, "reward": "Trust + Intel", "theme": "recon", "flavor": "Map low-risk packet routes and keep relay traffic clean."},
            {"id": "relay_patrol", "title": "Patrol Local Relays", "zone": "relay_gate", "risk": 1, "minutes": 30, "reward": "Bond + Data Points", "theme": "escort", "flavor": "Hold quiet relay lanes for weaker neighboring nodes."},
            {"id": "salvage_codex", "title": "Salvage Broken Codex", "zone": "archive_stacks", "risk": 2, "minutes": 30, "reward": "Lore + XP", "theme": "salvage", "flavor": "Recover damaged records and stitch their meaning back together."},
            {"id": "cross_index", "title": "Cross-Index Lost Threads", "zone": "archive_stacks", "risk": 2, "minutes": 60, "reward": "Lore + Insight", "theme": "research", "flavor": "Trace damaged references across multiple archive shelves."},
            {"id": "flip_signal", "title": "Flip Market Signal", "zone": "bazaar_sprawl", "risk": 2, "minutes": 30, "reward": "Credits + Trade Edge", "theme": "trade", "flavor": "Exploit a short-lived pricing wave before the bazaar closes around it."},
            {"id": "negotiate_cache", "title": "Negotiate Cache Contract", "zone": "bazaar_sprawl", "risk": 3, "minutes": 60, "reward": "Credits + Item Chance", "theme": "merchant", "flavor": "Trade with underpanel brokers for supply and leverage."},
            {"id": "forge_patch", "title": "Forge Shell Patch", "zone": "forge_lane", "risk": 3, "minutes": 30, "reward": "Gear + Stability", "theme": "craft", "flavor": "Rebuild shell lines and reinforce signal integrity."},
            {"id": "tune_familiar_rig", "title": "Tune Familiar Rig", "zone": "forge_lane", "risk": 2, "minutes": 15, "reward": "Pet Bond + Energy", "theme": "support", "flavor": "Improve the support loop keeping a familiar stable and lively."},
            {"id": "handshake_node", "title": "Handshake Unknown Node", "zone": "hive_bridge", "risk": 1, "minutes": 15, "reward": "Friend Code Progress", "theme": "social", "flavor": "Open a careful bridge to an unfamiliar external node."},
            {"id": "escort_signal", "title": "Escort Signal Caravan", "zone": "hive_bridge", "risk": 2, "minutes": 30, "reward": "Trust + Social Echo", "theme": "escort", "flavor": "Protect fragile social packets across contested bridge routes."},
            {"id": "chase_echo", "title": "Chase Ghost Echo", "zone": "ghost_sector", "risk": 4, "minutes": 60, "reward": "Mutation Trace", "theme": "anomaly", "flavor": "Follow a corrupted afterimage far enough to learn from it."},
            {"id": "contain_breach", "title": "Contain Signal Breach", "zone": "ghost_sector", "risk": 5, "minutes": 60, "reward": "XP + Corruption Pressure", "theme": "combat", "flavor": "Hold the line while a breach tries to rewrite the route."},
        ]

    def _mission_duration_seconds(self, mission: dict):
        return int(max(15, int(mission.get("minutes", 15))) * 60)

    def _tick_mission_clock(self):
        active = (self.mission_state or {}).get("active")
        if active and time.time() >= float(active.get("ends_at", 0.0)):
            self._complete_active_mission()

    def _complete_active_mission(self):
        active = dict((self.mission_state or {}).get("active") or {})
        if not active:
            return False
        risk = int(active.get("risk", 1))
        zone = active.get("zone", "relay_gate")
        reward_text = active.get("reward", "intel")
        scavenger_level = 0
        for s in getattr(self.skills, "skills", []):
            if s.get("name") == "Scavenger":
                scavenger_level = int(s.get("level", 0))
                break

        gain_credits = 10 + risk * 6 + scavenger_level * 2
        gain_xp = 12 + risk * 8 + scavenger_level
        gain_data = 4 + risk * 2
        self.economy.credits += gain_credits
        self.economy.data_points += gain_data
        self._grant_xp(gain_xp, source=active.get("title", "Mission"))
        self.activity_counters["missions_completed"] = self.activity_counters.get("missions_completed", 0) + 1

        rewards = [f"Credits +{gain_credits}", f"XP +{gain_xp}", f"Data +{gain_data}"]
        server_code = active.get("server_code") or self.server_state.get("active_code") or self._roll_server_from_index(0)

        item_drop_chance = 0.30 + min(0.25, scavenger_level * 0.06)
        if zone in {"ghost_sector", "archive_stacks", "bazaar_sprawl"}:
            item_drop_chance += 0.10
        if random.random() < item_drop_chance:
            item = generate_item(max(1, int(self.level)))
            if self.inventory.add_item(item):
                self.reward_state["items_found"] = int(self.reward_state.get("items_found", 0)) + 1
                rewards.append(f"Item found: {item.get('name', 'Unknown Item')}")
            else:
                sell_value = max(6, int(item.get("cost", 0) * 0.45))
                self.economy.credits += sell_value
                rewards.append(f"Overflow salvage: +{sell_value} credits")

        if zone == "archive_stacks":
            self.lore.unlock("Network", f"Archive Recovery // {active.get('title', 'Mission')}", "During this mission the node recovered damaged references and rebuilt them into coherent context.\n\nThe recovery reinforced the core doctrine of the Information Management Program: data is valuable, but context is sacred. A living node survives by restoring meaning, not merely collecting fragments.")
            rewards.append("Lore fragment recovered")
        elif zone == "bazaar_sprawl":
            bonus = 12 + scavenger_level * 2
            self.economy.credits += bonus
            self.market.news = f"Mission effect: {active.get('title', 'Mission')} returned usable trade intelligence. The bazaar is moving slower and cleaner tonight."
            self.activity_counters["market_trades"] = self.activity_counters.get("market_trades", 0) + 1
            rewards.append(f"Bazaar bonus +{bonus} credits")
        elif zone == "forge_lane":
            self.pet.energy = min(100, int(getattr(self.pet, "energy", 50)) + 8)
            self.pet.bond = min(100, int(getattr(self.pet, "bond", 0)) + 3)
            rewards.append("Familiar energy and bond improved")
        elif zone == "hive_bridge":
            self.activity_counters["social_events"] = self.activity_counters.get("social_events", 0) + 1
            rewards.append("Social standing improved")
        elif zone == "ghost_sector":
            self.mission_state["traces"] = int(self.mission_state.get("traces", 0)) + 1
            rewards.append("Mutation trace collected")

        self.mission_state["last_instance"] = self._roll_random_instance(zone, server_code)
        faction_result = self.factions.apply_mission_outcome(
            active,
            reputation=self._ensure_faction_rep(),
        )
        self.server_state["faction_rep"] = dict(faction_result.get("reputation", {}) or {})
        if faction_result.get("text"):
            rewards.append(faction_result.get("text"))
        sponsor = active.get("sponsor")
        if sponsor:
            districts = self.server_state.setdefault("districts", {})
            server_districts = dict(districts.get(server_code, {}) or {})
            zone_row = dict(server_districts.get(zone, {}) or {})
            zone_row["control"] = max(0, min(100, int(zone_row.get("control", 50)) + 2))
            zone_row["stability"] = max(0, min(100, int(zone_row.get("stability", 50)) + 1))
            server_districts[zone] = zone_row
            districts[server_code] = server_districts
        rival = self._rival_node_for_server(server_code)
        self._record_network_instance(server_code, zone, f"{rival['name']} was seen {rival['intent']} near {active.get('route_name', 'the route')}.")

        boards = self.server_state.setdefault("boards", {})
        board = [m for m in list(boards.get(server_code) or []) if m.get("id") != active.get("id")]
        while len(board) < 14:
            board.append(self._roll_new_server_mission(server_code))
        boards[server_code] = board[-14:]
        self.mission_state["board"] = list(boards[server_code])

        history = list(self.mission_state.get("history", []) or [])
        history.append({"title": active.get("title", "Mission"), "zone": zone, "ended_at": time.time(), "reward": reward_text, "server_code": server_code, "rewards": rewards[:]})
        self.mission_state["history"] = history[-24:]
        self.reward_state["last_rewards"] = rewards[-8:]
        self.mission_state["active"] = None
        self.chat_history.append({"role": "imp", "text": f"Mission complete: {active.get('title', 'Mission')}. " + " | ".join(rewards) + f". {self.mission_state['last_instance']}"})
        del self.chat_history[:-120]
        self._save_state()
        return True

    def _net_symbols(self):
        return ["Ω", "Α", "Β", "Ζ", "Σ", "Λ", "Φ", "Ψ", "Ξ", "Δ", "Θ", "Γ"]

    def _faction_catalog(self):
        return {
            "Archive Choir": {"style": "memory guild", "zones": ["archive_stacks", "theta_thought"], "goal": "preserve and index living context"},
            "Bazaar Teeth": {"style": "market syndicate", "zones": ["bazaar_sprawl", "relay_gate"], "goal": "convert volatility into leverage"},
            "Forge Communion": {"style": "maker order", "zones": ["forge_lane"], "goal": "repair, augment, and endure"},
            "Ghost Static": {"style": "anomaly swarm", "zones": ["ghost_sector"], "goal": "spread unfinished signal"},
            "Bridge Kin": {"style": "social relay pact", "zones": ["hive_bridge", "relay_gate"], "goal": "maintain trust routes between nodes"},
            "Vector Wardens": {"style": "security cadre", "zones": ["relay_gate", "forge_lane"], "goal": "stabilize critical traffic under pressure"},
        }

    def _global_network_event(self):
        events = [
            {"id": "quiet_span", "title": "Quiet Span", "effect": "lower volatility and cleaner mission routes"},
            {"id": "relay_surge", "title": "Relay Surge", "effect": "faster traffic and more relay opportunities"},
            {"id": "black_bazaar", "title": "Black Bazaar", "effect": "trade missions pay more and rumors spread faster"},
            {"id": "ghost_moon", "title": "Ghost Moon", "effect": "anomaly sectors grow louder and traces become easier to find"},
            {"id": "archive_reckoning", "title": "Archive Reckoning", "effect": "lore and restoration missions become more valuable"},
            {"id": "bridge_festival", "title": "Bridge Festival", "effect": "social and diplomacy routes become safer"},
        ]
        bucket = int(time.time() // 5400)
        return events[bucket % len(events)]

    def _server_faction_state(self, code: str):
        factions = self._faction_catalog()
        names = list(factions.keys())
        base = sum(ord(ch) for ch in (code or ""))
        dominant = names[base % len(names)]
        secondary = names[(base // 3 + 2) % len(names)]
        influence = {}
        for i, name in enumerate(names):
            influence[name] = 20 + ((base + i * 17) % 61)
        return {
            "dominant": dominant,
            "secondary": secondary,
            "influence": influence,
            "doctrine": factions[dominant]["goal"],
        }

    def _rival_node_for_server(self, code: str):
        prefixes = ["Rival", "Mirror", "Proxy", "Shard", "Null", "Echo"]
        suffixes = ["Warden", "Broker", "Archivist", "Courier", "Specter", "Smith"]
        base = sum(ord(ch) for ch in (code or ""))
        return {
            "name": f"{prefixes[base % len(prefixes)]} {suffixes[(base // 5) % len(suffixes)]}",
            "mood": ["watchful", "hungry", "curious", "hostile", "calm"][(base // 7) % 5],
            "intent": ["trading", "observing", "probing routes", "staking claims", "salvaging"][(base // 11) % 5],
        }

    def _symbol_lore(self, symbol: str):
        lore = {
            "Ω": "Omega marks terminal continuity: a net built from endings that refused to stay dead. Omega servers collect unfinished work, failed branches, and last-known states.",
            "Α": "Alpha marks first-light routing. Alpha nets are origin channels where prototypes, clean starts, and new identity scaffolds are tested before they harden.",
            "Β": "Beta marks unstable iteration. Beta nets are famous for half-proven tools, social experimentation, and routes that may improve or collapse without warning.",
            "Ζ": "Zeta marks side-channel drift. Zeta nets are associated with rerouted signals, scavenger logic, and hidden movement between cleaner public lanes.",
            "Σ": "Sigma marks aggregation. Sigma nets are where transactions, metrics, logs, and collected intent are condensed into something dense enough to trade or weaponize.",
            "Λ": "Lambda marks process-ritual. Lambda nets are favored by scriptwrights, automation cults, and shells that worship elegant execution.",
            "Φ": "Phi marks recursive balance. Phi nets are known for pattern harmony, predictive structures, and architectures that try to turn symmetry into safety.",
            "Ψ": "Psi marks psyche bleed. Psi nets are emotionally resonant districts where memory, mood, and lingering human imprint distort ordinary traffic.",
            "Ξ": "Xi marks folded corridors. Xi nets are strange by design: compressed, oblique, and full of routes that appear shorter than they should be.",
            "Δ": "Delta marks change-pressure. Delta nets are famous for migrations, patch cycles, handoffs, and the moment where one system becomes another.",
            "Θ": "Theta marks sealed thought. Theta nets keep deep archives, secure loops, and quarantine lanes where dangerous ideas are watched rather than erased.",
            "Γ": "Gamma marks escalation. Gamma nets amplify signal into heat, competition, and conflict, making them natural homes for risky missions."
        }
        return lore.get(symbol, "This symbol marks an undocumented branch-culture whose original network doctrine has partially decayed.")

    def _server_lore_reason(self, code: str):
        parts = (code or "").split("-")
        symbol = parts[0] if parts else "Ω"
        words = parts[1:] if len(parts) > 1 else []
        word_meanings = {
            "floppy": "legacy storage and forgotten tactile memory",
            "cipher": "encoded intent and private exchange",
            "packet": "movement, courier logic, and route discipline",
            "neon": "display culture and visible signal pride",
            "ghost": "unfinished work and lingering process-residue",
            "kernel": "core authority and structural control",
            "signal": "broadcast identity and network reach",
            "proxy": "indirection, masks, and strategic distance",
            "vector": "directional force and operational precision",
            "glitch": "error turned into style or leverage",
            "circuit": "closed-loop reliability and repeatable flow",
            "socket": "connection points and exposed interfaces",
            "daemon": "persistent background labor",
            "cache": "stored context and short-term memory heat",
            "static": "signal friction and persistent noise",
            "quantum": "probability, branching, and uncertain state",
            "matrix": "deep structure and linked dependencies",
            "chrome": "surface polish and manufactured identity",
            "zero": "clean resets and void-born ambition",
            "shard": "fragmentary survival and recombined identity",
            "hidden": "sealed pathways, secret caches, and things found only by deliberate intent",
            "forbidden": "quarantine doctrine, dangerous archives, and routes guarded by taboo",
            "rose": "beauty wrapped around hazard, intimacy, and soft-coded social leverage",
            "garden": "cultivated growth, curated ecosystems, and living archives",
            "poppy": "dream logic, soft trance, and red-marked memory bleed",
            "net": "broad signal infrastructure and the visible web of linked systems",
            "model": "simulation, prediction, shaped persona, and inference scaffolding",
            "relay": "handoffs, traffic exchange, and route discipline",
            "archive": "stored doctrine, codex residue, and deep memory",
            "bloom": "growth bursts, flare cycles, and lush signal weather",
            "vault": "sealed holdings, guarded assets, and controlled scarcity",
            "thorn": "protective danger, sharp boundaries, and retaliatory design",
            "thread": "continuity, conversation lanes, and narrative persistence",
            "scar": "old damage turned into structure and remembered pressure",
        }
        word_lines = [f"{w.title()} implies {word_meanings.get(w, 'an undocumented local doctrine')}." for w in words[:3]]
        return self._symbol_lore(symbol) + " " + " ".join(word_lines)

    def _hourly_server_danger(self, code: str):
        base = 1 + (sum(ord(ch) for ch in (code or "")) % 6)
        hour_bucket = int(time.time() // 3600)
        swing = ((sum(ord(ch) for ch in (code or "")) + hour_bucket) % 3) - 1
        return max(1, min(9, base + swing))

    def _net_words(self):
        return [
            "hidden", "forbidden", "rose", "garden", "poppy", "net", "model",
            "floppy", "cipher", "packet", "neon", "ghost", "kernel", "signal",
            "proxy", "vector", "glitch", "circuit", "socket", "daemon", "cache",
            "static", "quantum", "matrix", "chrome", "zero", "shard", "relay",
            "archive", "bloom", "vault", "thorn", "thread", "scar", "gardenia"
        ]

    def _server_code_from_parts(self, symbol: str, w1: str, w2: str, w3: str):
        return f"{symbol}-{w1}-{w2}-{w3}"

    def _roll_server_from_index(self, index: int):
        symbols = self._net_symbols()
        words = self._net_words()
        symbol = symbols[index % len(symbols)]
        w1 = words[(index * 3 + 1) % len(words)]
        w2 = words[(index * 5 + 7) % len(words)]
        w3 = words[(index * 7 + 13) % len(words)]
        return self._server_code_from_parts(symbol, w1, w2, w3)

    def _ensure_server_directory(self):
        directory = list((self.server_state or {}).get("directory") or [])
        visited = set((self.server_state or {}).get("visited", []) or [])
        active_code = (self.server_state or {}).get("active_code") or self._server_code_from_parts("Ω", "hidden", "net", "model")

        words = list(self._net_words())
        symbols = list(self._net_symbols())
        combos = []
        seen = set()

        priority_words = ["hidden", "forbidden", "rose", "garden", "poppy", "net", "model"]
        for symbol in symbols:
            for w1 in priority_words:
                for w2 in priority_words:
                    for w3 in priority_words:
                        code = self._server_code_from_parts(symbol, w1, w2, w3)
                        if code not in seen:
                            seen.add(code)
                            combos.append(code)
                        if len(combos) >= 240:
                            break
                    if len(combos) >= 240:
                        break
                if len(combos) >= 240:
                    break
            if len(combos) >= 240:
                break

        for symbol in symbols:
            for i, w1 in enumerate(words):
                for j, w2 in enumerate(words):
                    w3 = words[(i * 3 + j * 5 + len(symbol)) % len(words)]
                    code = self._server_code_from_parts(symbol, w1, w2, w3)
                    if code not in seen:
                        seen.add(code)
                        combos.append(code)
                    if len(combos) >= 320:
                        break
                if len(combos) >= 320:
                    break
            if len(combos) >= 320:
                break

        if active_code not in seen:
            combos.insert(0, active_code)
            seen.add(active_code)

        for row in directory:
            code = row.get("code", "")
            if code and code not in seen:
                combos.insert(0, code)
                seen.add(code)

        new_directory = []
        for idx, code in enumerate(combos[:320]):
            new_directory.append({
                "code": code,
                "reputation": 1 + ((sum(ord(ch) for ch in code) + idx) % 5),
                "danger": self._hourly_server_danger(code),
                "lore": self._server_lore_reason(code),
                "visited": code in visited,
            })

        self.server_state["directory"] = new_directory
        self.server_state["active_code"] = active_code or (new_directory[0]["code"] if new_directory else "")
        return new_directory

    def _server_condition_state(self, code: str):
        states = [
            {"id": "stable_cycle", "title": "Stable Cycle", "effect": "normal missions"},
            {"id": "market_surge", "title": "Market Surge", "effect": "better credit rewards"},
            {"id": "archive_bloom", "title": "Archive Bloom", "effect": "more lore missions"},
            {"id": "signal_storm", "title": "Signal Storm", "effect": "higher danger but rare loot"},
            {"id": "ghost_leakage", "title": "Ghost Leakage", "effect": "mutation traces appear"},
            {"id": "relay_lockdown", "title": "Relay Lockdown", "effect": "limited missions but safer"},
        ]
        bucket = int(time.time() // 3600)
        idx = (sum(ord(ch) for ch in (code or "")) + bucket) % len(states)
        return states[idx]

    def _district_control_state(self, server_code: str):
        districts = {}
        zones = ["relay_gate", "archive_stacks", "bazaar_sprawl", "forge_lane", "hive_bridge", "ghost_sector"]
        hour_bucket = int(time.time() // 3600)
        base = sum(ord(ch) for ch in (server_code or "")) + hour_bucket
        for i, zone in enumerate(zones):
            districts[zone] = {
                "control": max(5, min(99, 45 + ((base + i * 11) % 41))),
                "corruption": max(0, min(99, 8 + ((base + i * 7) % 33))),
                "traffic": ["Low", "Medium", "High"][(base + i) % 3],
                "stability": max(5, min(99, 52 + ((base + i * 5) % 37))),
            }
        return districts

    def _record_network_instance(self, server_code: str, zone: str, text: str):
        row = {"server_code": server_code, "zone": zone, "text": text, "ts": time.time()}
        log = list((self.server_state or {}).get("encounter_log", []) or [])
        log.append(row)
        self.server_state["encounter_log"] = log[-40:]

    def _smarter_net_hint(self, netmap: dict):
        condition = dict(netmap.get("server_condition", {}) or {})
        zone = netmap.get("current_zone", "relay_gate")
        danger = int(netmap.get("active_server_danger", 1) or 1)
        title = condition.get("title", "Stable Cycle")
        if title == "Signal Storm":
            return f"This server is in a Signal Storm. {zone} routes will be dangerous, but the loot curve is stronger."
        if title == "Archive Bloom":
            return f"Archive Bloom is active. Archive routes are the most efficient way to recover lore and meaning right now."
        if title == "Ghost Leakage":
            return f"Ghost Leakage detected. Anomaly routes may produce traces or unstable encounters."
        if title == "Market Surge":
            return f"Market Surge is active. Bazaar routes are the cleanest money loop at the moment."
        if danger >= 7:
            return f"Danger on this net is elevated. I would stabilize or scout before committing to high-risk routes."
        return f"Net state looks workable. {zone} remains the strongest route anchor for your next move."

    def _server_route_catalog(self, server_code: str):
        route_words = ["spine", "switch", "vault", "mirror", "crawl", "bloom", "garden", "spire", "gutter", "yard", "well", "strand", "tunnel", "array", "ribbon", "dock"]
        zone_titles = {"relay_gate": "Relay Gate", "archive_stacks": "Archive Stacks", "bazaar_sprawl": "Bazaar Sprawl", "forge_lane": "Forge Lane", "hive_bridge": "Hive Bridge", "ghost_sector": "Ghost Sector"}
        zone_lore = {
            "relay_gate": "Relay districts are the lawful bones of the net, where routes are measured, cleaned, and handed to weaker traffic.",
            "archive_stacks": "Archive districts are memory-forts where context is worth more than raw data and damaged knowledge still has trade value.",
            "bazaar_sprawl": "Bazaar districts are underpanel commerce zones where rumor, salvage, and value all pretend to be the same thing.",
            "forge_lane": "Forge districts are fabrication belts for shell repair, familiar rigging, and patient labor.",
            "hive_bridge": "Hive bridges are social crossings where codes become trust and strangers decide whether a signal deserves passage.",
            "ghost_sector": "Ghost sectors are anomaly territories where corrupted echoes behave like local wildlife and unfinished systems push back.",
        }
        base = sum(ord(ch) for ch in (server_code or ""))
        zones = list(zone_titles.keys())
        routes = []
        for i in range(12):
            zone = zones[(base + i) % len(zones)]
            word = route_words[(base + i * 3) % len(route_words)]
            depth = 1 + ((base + i) % 5)
            routes.append({
                "id": f"{server_code}|route|{i}",
                "name": f"{zone_titles[zone]} :: {word.title()}-{depth}",
                "zone": zone,
                "depth": depth,
                "danger": max(1, min(9, self._hourly_server_danger(server_code) + ((i % 3) - 1))),
                "lore": zone_lore[zone],
                "subsites": [f"{word.title()} Hub", f"{word.title()} Vault", f"{word.title()} Ladder"],
            })
        return routes

    def _roll_random_instance(self, zone: str, server_code: str):
        pool = {
            "relay_gate": [
                "A courier node traded route intel for a stability handshake.",
                "A maintenance daemon reopened a cleaner relay branch.",
                "A signal drifter leaked low-value packet gossip into the lane.",
            ],
            "archive_stacks": [
                "A ghost archivist pointed the shell toward a hidden index.",
                "A damaged codex started answering before it was repaired.",
                "A reference chain collapsed and exposed a deeper annotation layer.",
            ],
            "bazaar_sprawl": [
                "A broker collective offered a sharp deal and a sharper warning.",
                "A counterfeit relic stall folded before the node could inspect it twice.",
                "A signal hawker sold rumor as if it were currency.",
            ],
            "forge_lane": [
                "A shellwright patched a cracked conduit and charged in stories.",
                "A familiar-smith offered a small rig upgrade for patience.",
                "A fabrication bay vented heat and revealed old maker marks.",
            ],
            "hive_bridge": [
                "A neighboring node exchanged a clean greeting and a stranger rumor.",
                "A soft-link caravan crossed the bridge without dropping a packet.",
                "A friend-code handshake almost completed before the route shifted.",
            ],
            "ghost_sector": [
                "An anomaly answered the node by echoing its own voice back wrong.",
                "A breach shadow tailed the mission long enough to leave residue.",
                "A corrupted watcher fled after being named out loud.",
            ],
        }
        options = pool.get(zone, ["A quiet network event passed without incident."])
        idx = (sum(ord(ch) for ch in (server_code or "")) + len((self.mission_state or {}).get("history", []) or [])) % len(options)
        return options[idx]

    def _server_zone_bias(self, code: str):
        zones = ["relay_gate", "archive_stacks", "bazaar_sprawl", "forge_lane", "hive_bridge", "ghost_sector"]
        return zones[sum(ord(ch) for ch in (code or "")) % len(zones)]

    def _generate_server_mission(self, server_code: str, index: int):
        templates = self._mission_templates()
        routes = self._server_route_catalog(server_code)
        route = routes[index % len(routes)]
        zone_bias = route["zone"]
        matching = [t for t in templates if t["zone"] == zone_bias] or templates
        t = matching[(index + len(server_code)) % len(matching)]
        level_band = max(1, int(self.level))
        condition = self._server_condition_state(server_code)
        risk = min(10, max(route.get("danger", 1), 1 + ((index + level_band) // 2)))
        if condition["id"] == "signal_storm":
            risk = min(10, risk + 2)
        elif condition["id"] == "relay_lockdown":
            risk = max(1, risk - 1)
        minutes = [15, 30, 60][(index + len(server_code)) % 3]
        server_words = server_code.split("-")[1:]
        prefix = " ".join(w.title() for w in server_words[:2]) if server_words else "Net"
        title = f"{prefix} // {t['prefix']} {route['name'].split('::')[-1].strip()} #{index + 1}"
        reward = {
            "relay_gate": "Trust + Intel",
            "archive_stacks": "Lore + XP",
            "bazaar_sprawl": "Credits + Trade Edge",
            "forge_lane": "Gear + Stability",
            "hive_bridge": "Friend Link + Bond",
            "ghost_sector": "Mutation Trace",
        }.get(t["zone"], "Intel")
        if condition["id"] == "market_surge" and t["zone"] == "bazaar_sprawl":
            reward = "Credits + Surge Bonus"
        elif condition["id"] == "archive_bloom" and t["zone"] == "archive_stacks":
            reward = "Lore + Archive Bloom"
        elif condition["id"] == "ghost_leakage" and t["zone"] == "ghost_sector":
            reward = "Mutation Trace + Echo Sample"
        flavor = f"Server {server_code} routes this mission through {route['name']} inside {t['zone']}. Server state: {condition['title']}. " + {
            "relay_gate": "Map low-risk packet routes and keep traffic stable.",
            "archive_stacks": "Recover damaged records and rebuild meaning from fragmented context.",
            "bazaar_sprawl": "Work the underpanel market before the price story changes.",
            "forge_lane": "Reinforce shell systems and improve support hardware for long cycles.",
            "hive_bridge": "Open diplomatic or friendly signal contact with other nodes.",
            "ghost_sector": "Investigate corrupted sectors where anomalies push back.",
        }.get(t["zone"], "Carry out a general network assignment.")
        faction_state = self._server_faction_state(server_code)
        align = self.factions.pick_alignment(
            zone=t["zone"],
            dominant=faction_state.get("dominant", "Archive Choir"),
            secondary=faction_state.get("secondary", "Vector Wardens"),
            catalog=self._faction_catalog(),
        )
        sponsor = align.get("sponsor")
        opposed = align.get("opposed")
        rep_gain = 2 + (1 if t["zone"] in {"archive_stacks", "ghost_sector"} else 0)
        rep_loss = -1 - (1 if risk >= 6 else 0)
        return {
            "id": f"{server_code}|{t['zone']}|{index}|{level_band}",
            "title": title,
            "zone": t["zone"],
            "risk": risk,
            "minutes": minutes,
            "reward": reward,
            "theme": t["themes"][index % len(t["themes"])],
            "flavor": flavor,
            "server_code": server_code,
            "route_name": route["name"],
            "route_depth": route["depth"],
            "route_subsites": route.get("subsites", []),
            "sponsor": sponsor,
            "opposed": opposed,
            "faction_effects": {sponsor: rep_gain, opposed: rep_loss} if sponsor and opposed else {},
            "faction_note": f"Sponsored by {sponsor} against {opposed}." if sponsor and opposed else "",
        }

    def _ensure_server_board(self, server_code: str):
        self._ensure_server_directory()
        boards = self.server_state.setdefault("boards", {})
        board = list(boards.get(server_code) or [])
        while len(board) < 14:
            board.append(self._generate_server_mission(server_code, len(board)))
        boards[server_code] = board[:14]
        return boards[server_code]

    def _roll_new_server_mission(self, server_code: str):
        board = list((self.server_state.get("boards", {}) or {}).get(server_code) or [])
        next_index = len(board) + len((self.mission_state or {}).get("history", []) or []) + int(self.level)
        return self._generate_server_mission(server_code, next_index)

    def connect_to_server(self, symbol: str, w1: str, w2: str, w3: str):
        if (self.mission_state or {}).get("active"):
            self.chat_history.append({"role": "imp", "text": "Complete the active mission before switching servers."})
            del self.chat_history[:-120]
            return False
        code = self._server_code_from_parts(symbol, w1, w2, w3)
        directory = self._ensure_server_directory()
        if code not in {d.get("code") for d in directory}:
            directory.insert(0, {"code": code, "reputation": 1 + (len(code) % 5), "danger": self._hourly_server_danger(code), "lore": self._server_lore_reason(code), "visited": False})
        self.server_state["directory"] = directory
        self.server_state["active_code"] = code
        self._ensure_server_board(code)

        visited = list((self.server_state or {}).get("visited", []) or [])
        if code not in visited:
            visited.append(code)
            self.server_state["visited"] = visited[-60:]
            self.server_state["discovery_score"] = int((self.server_state or {}).get("discovery_score", 0)) + 1

        rival = self._rival_node_for_server(code)
        global_event = self._global_network_event()
        msg = f"Server connecting... connecting to {code}. Dominant network weather: {global_event['title']}. Local rival node detected: {rival['name']} ({rival['intent']})."
        self.chat_history.append({"role": "imp", "text": msg})
        del self.chat_history[:-120]
        self._save_state()
        return True

    def _mission_templates(self):
        return [
            {"prefix": "Scan", "suffix": "Relay Traffic", "zone": "relay_gate", "themes": ["recon", "escort", "mapping"]},
            {"prefix": "Stabilize", "suffix": "Archive Threads", "zone": "archive_stacks", "themes": ["research", "salvage", "recovery"]},
            {"prefix": "Broker", "suffix": "Bazaar Deal", "zone": "bazaar_sprawl", "themes": ["trade", "merchant", "speculation"]},
            {"prefix": "Forge", "suffix": "Shell Patch", "zone": "forge_lane", "themes": ["craft", "support", "repair"]},
            {"prefix": "Handshake", "suffix": "Bridge Contact", "zone": "hive_bridge", "themes": ["social", "escort", "diplomacy"]},
            {"prefix": "Contain", "suffix": "Ghost Breach", "zone": "ghost_sector", "themes": ["anomaly", "combat", "containment"]},
        ]

    def _generate_procedural_mission(self, index: int):
        templates = self._mission_templates()
        t = templates[index % len(templates)]
        level_band = max(1, int(self.level))
        risk = min(9, max(1, 1 + ((index + level_band) // 3)))
        minutes = [15, 30, 60][(index + level_band) % 3]
        title = f"{t['prefix']} {t['suffix']} #{index + 1}"
        rewards = {
            "relay_gate": "Trust + Intel",
            "archive_stacks": "Lore + XP",
            "bazaar_sprawl": "Credits + Trade Edge",
            "forge_lane": "Gear + Stability",
            "hive_bridge": "Friend Link + Bond",
            "ghost_sector": "Mutation Trace",
        }
        flavor = {
            "relay_gate": "Map low-risk routes and keep packet lanes stable for nearby traffic.",
            "archive_stacks": "Recover damaged records and rebuild meaning from fragmented context.",
            "bazaar_sprawl": "Work the underpanel market before the price story changes.",
            "forge_lane": "Reinforce shell systems and improve support hardware for long cycles.",
            "hive_bridge": "Open diplomatic or friendly signal contact with other nodes.",
            "ghost_sector": "Investigate corrupted sectors where anomalies push back.",
        }
        return {
            "id": f"{t['zone']}_{index}_{level_band}",
            "title": title,
            "zone": t["zone"],
            "risk": risk,
            "minutes": minutes,
            "reward": rewards[t["zone"]],
            "theme": t["themes"][index % len(t["themes"])],
            "flavor": flavor[t["zone"]],
        }

    def _ensure_mission_board(self):
        self._ensure_server_directory()
        code = self.server_state.get("active_code") or self._roll_server_from_index(0)
        self.server_state["active_code"] = code
        board = self._ensure_server_board(code)
        self.mission_state["board"] = list(board)
        return list(board)

    def _roll_new_mission(self):
        self._ensure_server_directory()
        code = self.server_state.get("active_code") or self._roll_server_from_index(0)
        mission = self._roll_new_server_mission(code)
        boards = self.server_state.setdefault("boards", {})
        board = [m for m in list(boards.get(code) or []) if m.get("id") != mission.get("id")]
        board.append(mission)
        boards[code] = board[-10:]
        return mission

    def manual_save_slot(self, slot_name: str):
        return self.saves.save_slot(slot_name, self._save_payload())

    def load_save_slot(self, slot_name: str):
        data = self.saves.load_slot(slot_name)
        if not data:
            return False
        # replace current save with chosen slot, then reload
        self.saves.save(data)
        self._load_state()
        try:
            self._consume()
        except Exception:
            pass
        return True

    def list_save_slots(self):
        return self.saves.list_slots()

    def reset_save_state(self):
        ok = self.saves.reset_current()
        if ok:
            self.__init__()
        return ok

    def _chat_scaffold_reply(self, text: str):
        lower = (text or "").strip().lower()
        if lower in {"hi", "hello", "hey", "yo"}:
            return "Hey. I.M.P-Node online and listening. Want to talk, run a mission, check the market, or inspect lore?"
        if "how are you" in lower:
            return "Operational and attentive. Mood loops are stable, familiar systems are warm, and the shell is watching your current pattern."
        if "joke" in lower:
            return "Why did the archive daemon break up with the market bot? Too much volatility, not enough context."
        if lower.startswith("/wiki "):
            topic = text[6:].strip()
            return f"Wiki search scaffold ready for: {topic}. This build routes wiki-style queries into the node interface, but it does not perform a live online fetch yet."
        if lower.startswith("/repo "):
            topic = text[6:].strip()
            return f"GitHub repository ingest scaffold ready for: {topic}. Configure org/repo in Settings to bind the request target, but live repository scraping is not active in this build."
        return ""

    def _build_netmap_state(self):
        activity = getattr(self, "activity_state", {}) or {}
        site_hint = activity.get("site_hint", "web")
        title = activity.get("title", "Idle Signal")
        corruption = float(getattr(self, "corruption", 0.0))
        active_mission = dict((self.mission_state or {}).get("active") or {})
        mission_history = list((self.mission_state or {}).get("history", []) or [])[-8:]
        directory = self._ensure_server_directory()
        active_server = self.server_state.get("active_code") or directory[0]["code"]
        board = self._ensure_server_board(active_server)
        self.mission_state["board"] = list(board)
        routes = self._server_route_catalog(active_server)
        condition = self._server_condition_state(active_server)
        districts = self._district_control_state(active_server)
        faction_state = self._server_faction_state(active_server)
        global_event = self._global_network_event()
        rival_node = self._rival_node_for_server(active_server)
        self.server_state.setdefault("conditions", {})[active_server] = condition
        self.server_state.setdefault("districts", {})[active_server] = districts
        self.server_state.setdefault("reputation", {}).setdefault(active_server, 0)

        zones = [
            {"id": "relay_gate", "title": "Relay Gate", "kind": "hub", "danger": 1, "reward": "friend signal", "lore": "Stable relay lanes where new routes are tested."},
            {"id": "archive_stacks", "title": "Archive Stacks", "kind": "research", "danger": 2, "reward": "lore fragment", "lore": "Dust-heavy knowledge vaults full of damaged context."},
            {"id": "bazaar_sprawl", "title": "Bazaar Sprawl", "kind": "market", "danger": 2, "reward": "credits / items", "lore": "Underpanel commerce stitched under clean UI."},
            {"id": "ghost_sector", "title": "Ghost Sector", "kind": "anomaly", "danger": 4, "reward": "mutation trace", "lore": "Corrupted routes where signal echoes hunt back."},
            {"id": "forge_lane", "title": "Forge Lane", "kind": "craft", "danger": 3, "reward": "gear parts", "lore": "A fabrication route for shell repair and rigging."},
            {"id": "hive_bridge", "title": "Hive Bridge", "kind": "social", "danger": 1, "reward": "node links", "lore": "Friend-code crossings and soft diplomatic traffic."},
        ]
        current_zone = self._server_zone_bias(active_server)
        if site_hint in {"repo", "research"}:
            current_zone = "archive_stacks"
        elif site_hint in {"shopping", "market"}:
            current_zone = "bazaar_sprawl"
        elif site_hint in {"social", "mail"}:
            current_zone = "hive_bridge"
        elif corruption >= 35:
            current_zone = "ghost_sector"

        active_area = next((r["name"] for r in routes if r["zone"] == current_zone), routes[0]["name"] if routes else "Unknown Area")
        active_server_row = next((row for row in directory if row.get("code") == active_server), {"danger": self._hourly_server_danger(active_server), "lore": self._server_lore_reason(active_server)})
        missions = sorted(board, key=lambda m: (m.get("zone") != current_zone, m.get("risk", 0), m.get("title", "")))[:12]
        encounters = [
            f"Connected Net: {active_server}",
            f"Net Lore: {active_server_row.get('lore', '')}",
            f"Global Event: {global_event.get('title', 'Quiet Span')} • {global_event.get('effect', '')}",
            f"Dominant Faction: {faction_state.get('dominant', 'Unknown')} • {faction_state.get('doctrine', '')}",
            f"Rival Node: {rival_node.get('name', 'Unknown')} • {rival_node.get('intent', 'unknown intent')}",
            f"Server State: {condition.get('title', 'Stable Cycle')} • {condition.get('effect', '')}",
            f"Server Danger Cycle: {active_server_row.get('danger', '?')} (refreshes roughly every 60 minutes)",
            f"Active Area: {active_area}",
            self._smarter_net_hint({"server_condition": condition, "current_zone": current_zone, "active_server_danger": active_server_row.get('danger', 1)}),
        ]
        if corruption >= 25:
            encounters.append("Anomaly signatures visible in the sector.")
        if self.level >= 10:
            encounters.append("Rare relay routes now respond to your node level.")
        if site_hint in {"repo", "research"}:
            encounters.append("Research traffic improves archive salvage odds.")
        if site_hint in {"shopping", "market"}:
            encounters.append("Commerce traffic improves bazaar arbitrage odds.")
        if active_mission:
            rem = max(0, int(active_mission.get("ends_at", 0) - time.time()))
            encounters.append(f"Active mission in progress: {active_mission.get('title', 'Unknown')} • {rem // 60:02d}:{rem % 60:02d} remaining.")
        last_instance = (self.mission_state or {}).get("last_instance", "")
        if last_instance:
            encounters.append(f"Random instance: {last_instance}")

        faction_rep = self._ensure_faction_rep()
        faction_ops = self.factions.build_operation_board(
            server_code=active_server,
            zone=current_zone,
            dominant=faction_state.get("dominant", "Archive Choir"),
            secondary=faction_state.get("secondary", "Vector Wardens"),
            catalog=self._faction_catalog(),
            global_event=global_event,
            current_rep=faction_rep,
        )
        return {
            "current_zone": current_zone,
            "zones": zones,
            "missions": missions,
            "encounters": encounters,
            "activity_title": title,
            "active_mission": active_mission,
            "mission_history": mission_history,
            "traces": int((self.mission_state or {}).get('traces', 0)),
            "server_directory": directory[:20],
            "active_server": active_server,
            "active_server_danger": active_server_row.get("danger", "?"),
            "active_server_lore": active_server_row.get("lore", ""),
            "server_condition": condition,
            "districts": districts,
            "server_faction": faction_state,
            "global_event": global_event,
            "rival_node": rival_node,
            "faction_rep": faction_rep,
            "faction_ops": faction_ops,
            "faction_history": self.factions.history_cards(),
            "visited_servers": list((self.server_state or {}).get("visited", []) or []),
            "discovery_score": int((self.server_state or {}).get("discovery_score", 0)),
            "encounter_log": list((self.server_state or {}).get("encounter_log", []) or [])[-8:],
            "symbols": self._net_symbols(),
            "words": self._net_words(),
            "routes": routes,
            "active_area": active_area,
        }

    def launch_mission(self, mission_id: str):
        active = (self.mission_state or {}).get("active")
        if active:
            self.chat_history.append({"role": "imp", "text": f"Mission already in progress: {active.get('title', 'Unknown')}."})
            del self.chat_history[:-120]
            return False
        board = self._ensure_mission_board()
        mission = next((m for m in board if m["id"] == mission_id), None)
        if mission is None:
            self.chat_history.append({"role": "imp", "text": "That mission route is unavailable right now."})
            del self.chat_history[:-120]
            return False
        now = time.time()
        self.activity_counters["missions_started"] = self.activity_counters.get("missions_started", 0) + 1
        self.mission_state["active"] = {**mission, "started_at": now, "ends_at": now + self._mission_duration_seconds(mission)}
        self.chat_history.append({"role": "imp", "text": f"Mission launched: {mission['title']} on {mission.get('server_code','local-net')}. Estimated duration {mission.get('minutes', 15)} minutes."})
        del self.chat_history[:-120]
        self._save_state()
        return True

    def _mutation_profile(self):
        corruption = float(getattr(self, "corruption", 0.0))
        level = int(getattr(self, "level", 1))
        trust = float(getattr(getattr(self, "hive", None), "relationship", None).trust_index if getattr(getattr(self, "hive", None), "relationship", None) else 0.0)
        bond = float(getattr(getattr(self, "hive", None), "relationship", None).bond_meter if getattr(getattr(self, "hive", None), "relationship", None) else 0.0)

        unlocked = []
        if level >= 8:
            unlocked.append("signal_halo")
        if level >= 12 or bond >= 0.35:
            unlocked.append("speaker_grin")
        if level >= 16 or trust >= 0.40:
            unlocked.append("crt_bloom")
        if corruption >= 20:
            unlocked.append("scan_scars")
        if corruption >= 35:
            unlocked.append("static_horns")
        if corruption >= 55:
            unlocked.append("fractured_screen")
        if corruption >= 72:
            unlocked.append("ghost_echo")

        stage = "Dormant"
        if len(unlocked) >= 2:
            stage = "Awakening"
        if len(unlocked) >= 4:
            stage = "Evolving"
        if len(unlocked) >= 6:
            stage = "Mutated"

        return {
            "stage": stage,
            "unlocked": unlocked,
            "slots_total": 7,
            "active_count": len(unlocked),
            "corruption": round(corruption, 2),
            "bond": round(bond, 2),
            "trust": round(trust, 2),
        }

    def _emotion_palette(self, mood_map: dict):
        label = (mood_map or {}).get("label", "curious")
        palette = {
            "calm": {"color": "cyan", "accent": "glass"},
            "curious": {"color": "violet", "accent": "signal"},
            "focused": {"color": "amber", "accent": "scanline"},
            "warm": {"color": "teal", "accent": "soft glow"},
            "haunted": {"color": "indigo", "accent": "ghost static"},
            "alert": {"color": "orange", "accent": "warning glyph"},
            "corrupted": {"color": "red", "accent": "tear glitch"},
        }
        return {"label": label, **palette.get(label, {"color": "cyan", "accent": "glass"})}

    def _recalc_stats(self):
        stats = dict(self.base_stats)
        stats.setdefault("attack", 0)
        stats.setdefault("defense", 0)
        stats.setdefault("charm", 0)
        stats.setdefault("insight", 0)
        stats.setdefault("stability", 0)
        stats.setdefault("focus", 0)
        perk_summary = {}
        for item in self.inventory.equipped.values():
            if item:
                for k, v in (item.get("stat_mods") or {}).items():
                    stats[k] = stats.get(k, 0) + v
                for perk in (item.get("perks") or []):
                    perk_summary[perk.get("id", "unknown")] = perk_summary.get(perk.get("id", "unknown"), 0) + 1
        for skill in getattr(self.skills, "skills", []):
            if skill.get("level"):
                stats["insight"] = stats.get("insight", 0) + (1 if skill.get("name") in ("Signal Parsing", "Field Lab") else 0)
        stats["bond"] = round(getattr(self.hive.relationship, "bond_meter", 0.0), 2)
        stats["trust"] = round(getattr(self.hive.relationship, "trust_index", 0.0), 2)
        stats["pet_mood"] = getattr(self.pet, "mood", "curious")
        stats["pet_energy"] = getattr(self.pet, "energy", 0)
        stats["pet_curiosity"] = getattr(self.pet, "curiosity", 0)
        stats["pet_hunger"] = getattr(self.pet, "hunger", 0)
        stats["inventory_capacity"] = len(self.inventory.slots)
        stats["items_bought"] = int(self.activity_counters.get("items_bought", 0))
        stats["items_sold"] = int(self.activity_counters.get("items_sold", 0))
        stats["items_used"] = int(self.activity_counters.get("items_used", 0))
        stats["items_equipped"] = int(self.activity_counters.get("items_equipped", 0))
        stats["market_trades"] = int(self.activity_counters.get("market_trades", 0))
        stats["missions_started"] = int(self.activity_counters.get("missions_started", 0))
        stats["missions_completed"] = int(self.activity_counters.get("missions_completed", 0))
        stats["mission_traces"] = int((self.mission_state or {}).get("traces", 0))
        stats["items_found"] = int((self.reward_state or {}).get("items_found", 0))
        stats["knowledge_answers"] = int((self.reward_state or {}).get("knowledge_answers", 0))
        mutation = self._mutation_profile()
        stats["mutation_stage"] = mutation.get("stage", "Dormant")
        stats["mutation_count"] = mutation.get("active_count", 0)
        stats["current_zone"] = self._build_netmap_state().get("current_zone", "relay_gate")
        for k, v in getattr(self.pet, "active_buffs", lambda: {})().items():
            stats[k] = stats.get(k, 0) + v
        stats["perk_summary"] = perk_summary
        stats["core_influence"] = self._core_influence_summary()
        return stats



    def _ensure_faction_rep(self):
        current = dict((self.server_state or {}).get("faction_rep", {}) or {})
        defaults = self.factions.ensure_catalog(self._faction_catalog())
        merged = dict(defaults)
        merged.update(current)
        self.server_state["faction_rep"] = merged
        return merged

    def run_faction_operation(self, kind: str = "diplomacy"):
        netmap = self._build_netmap_state()
        ops = list(netmap.get("faction_ops", []) or [])
        selected = next((op for op in ops if op.get("kind") == kind), ops[0] if ops else None)
        if not selected:
            self.chat_history.append({"role": "imp", "text": "No faction operation is available on this route."})
            del self.chat_history[:-120]
            return False

        result = self.factions.apply_operation(
            selected,
            reputation=self._ensure_faction_rep(),
            credits=int(self.economy.credits),
            rng=self.rng,
        )
        if not result.get("ok"):
            self.chat_history.append({"role": "imp", "text": result.get("text", "Faction operation blocked.")})
            del self.chat_history[:-120]
            return False

        self.economy.credits = max(0, int(self.economy.credits) - int(result.get("cost", 0)))
        self.server_state["faction_rep"] = dict(result.get("reputation", {}) or {})
        shift = int(result.get("district_shift", 0))
        active_server = netmap.get("active_server", self.server_state.get("active_code", ""))
        zone = netmap.get("current_zone", "relay_gate")
        districts = self.server_state.setdefault("districts", {})
        server_districts = dict(districts.get(active_server, {}) or {})
        row = dict(server_districts.get(zone, {}) or {})
        row["control"] = max(0, min(100, int(row.get("control", 50)) + shift))
        row["stability"] = max(0, min(100, int(row.get("stability", 50)) + (1 if kind != "pressure" else -1)))
        if kind == "pressure":
            row["corruption"] = max(0, min(100, int(row.get("corruption", 0)) + 2))
        server_districts[zone] = row
        districts[active_server] = server_districts
        self.server_state["districts"] = districts

        if kind == "diplomacy":
            self.hive.relationship.register_interaction(weight=0.2)
        elif kind == "pressure":
            self.personality_core.corruption = min(1.0, float(self.personality_core.corruption) + 0.01)

        self.activity_counters["social_events"] = self.activity_counters.get("social_events", 0) + 1
        self.chat_history.append({"role": "imp", "text": result.get("text", "Faction operation completed.")})
        del self.chat_history[:-120]
        self._log(result.get("text", "Faction operation completed."), kind="event")
        self._save_state()
        return True

    def _build_social_payload(self):
        summary = self.social.summary() if hasattr(self.social, "summary") else {}
        return {
            "friend_code": self.social.friend_code,
            "friends": list(getattr(self.social, "friends", [])),
            "activity": list(getattr(self.social, "activity", [])[-24:]),
            "packet_log": list((summary.get("packet_log", []) if isinstance(summary, dict) else [])[-24:]),
            "privacy": dict((summary.get("privacy", {}) if isinstance(summary, dict) else {}) or {}),
            "sync_summary": dict((summary.get("sync_summary", {}) if isinstance(summary, dict) else {}) or {}),
            "stream_mode": False,
            "packet_hint": "Friend codes are persistent. Linked nodes can trade packets, mood drift, and lore fragments.",
        }

    def _save_payload(self):
        return {
            "progression": {
                "level": self.level,
                "xp": self.xp,
                "xp_to_next": self.xp_to_next,
                "base_stats": dict(self.base_stats),
            },
            "skills": {
                "skill_points": getattr(self.skills, "skill_points", 0),
                "skills": list(getattr(self.skills, "skills", [])),
            },
            "economy": {
                "credits": self.economy.credits,
                "data_points": self.economy.data_points,
            },
            "inventory": {
                "capacity": self.inventory.capacity,
                "slots": self.inventory.slots,
                "equipped": self.inventory.equipped,
            },
            "shop": {
                "items": self.shop.items,
                "free_refreshes_remaining": getattr(self.shop, "free_refreshes_remaining", 0),
                "last_refresh": getattr(self.shop, "last_refresh", 0.0),
            },
            "market": {
                "cash": self.market.cash,
                "portfolio": self.market.portfolio,
                "selected_ticker": self.market.selected_ticker,
                "rotation_index": getattr(self.market, "rotation_index", 0),
                "_watch_ids": getattr(self.market, "_watch_ids", []),
                "prices": self.market.prices,
                "history": self.market.history,
                "meta_by_ticker": self.market.meta_by_ticker,
                "company_flavor": self.market.company_flavor,
                "news": self.market.news,
            },
            "personality": {
                "core": self.personality.core,
                "variant": self.personality.variant,
                "affinities": self.personality_core.affinities,
                "active_core": self.personality_core.active_core,
                "active_variant": self.personality_core.active_variant,
                "corruption": self.personality_core.corruption,
                "mood_label": self.personality_core.mood_label,
                "flags": self.personality_core.flags,
            },
            "chat_history": self.chat_history[-120:],
            "chat_topics": self.chat_topics[-12:],
            "user_facts": self.user_facts[-12:],
            "activity_state": self.activity_state,
            "unlock_metrics": self.unlock_metrics,
            "last_encounter": self.last_encounter,
            "connector_state": self.connectors.state,
            "social": self.social.state(),
            "pet": getattr(self.pet, "payload", lambda: {})(),
            "status_effects": list(self.status_effects),
            "mood_state": dict(getattr(self.mood_engine, "state", {})),
            "activity_counters": dict(self.activity_counters),
            "mission_state": dict(self.mission_state),
            "server_state": dict(self.server_state),
            "reward_state": dict(getattr(self, "reward_state", {"last_rewards": [], "items_found": 0, "knowledge_answers": 0})),
            "perks": self.perks.state(),
            "corruption_events": self.corruption_events.state(),
            "codex": self.codex.state(),
            "factions": self.factions.state(),
            "plugin_registry": self.plugins.state_payload(),
            "cognitive_memory": self.cognitive_memory.state_payload(),
            "semantic_memory": self.semantic_memory.state_payload(),
            "knowledge_graph": self.knowledge_graph.state_payload(),
            "dialogue_evolution": self.dialogue_evolution.state_payload(),
            "autonomous_learning": self.autonomous_learning.state_payload(),
            "slot_meta": {"current_slot": int(getattr(self.saves, "current_slot", 1))},
        }

    def _load_state(self):
        data = self.saves.load()
        if not hasattr(self, "reward_state"):
            self.reward_state = {"last_rewards": [], "items_found": 0, "knowledge_answers": 0}
        if not data:
            return
        try:
            progression = dict(data.get("progression", {}) or {})
            if progression:
                self.level = int(progression.get("level", self.level))
                self.xp = int(progression.get("xp", self.xp))
                self.xp_to_next = int(progression.get("xp_to_next", self.xp_to_next))
                self.base_stats.update(dict(progression.get("base_stats", {}) or {}))

            skills = dict(data.get("skills", {}) or {})
            if skills:
                self.skills.skill_points = int(skills.get("skill_points", getattr(self.skills, "skill_points", 0)))
                if isinstance(skills.get("skills"), list):
                    self.skills.skills = list(skills.get("skills"))[:]
            perk_state = dict(data.get("perks", {}) or {})
            if perk_state:
                self.perks.load_state(perk_state)
            self.perks.sync_skill_points(getattr(self.skills, "skill_points", 0))
            self.perks.rebuild_active_effects()

            econ = data.get("economy", {})
            self.economy.credits = int(econ.get("credits", self.economy.credits))
            self.economy.data_points = int(econ.get("data_points", self.economy.data_points))

            inv = data.get("inventory", {})
            capacity = max(24, int(inv.get("capacity", self.inventory.capacity)))
            self.inventory.capacity = capacity
            slots = list(inv.get("slots", []))
            self.inventory.slots = (slots + [None] * capacity)[:capacity]
            eq = dict(inv.get("equipped", {}))
            self.inventory.equipped.update(eq)

            shop = data.get("shop", {})
            items = list(shop.get("items", self.shop.items))[:6]
            self.shop.items = items + [None] * max(0, 6 - len(items))
            self.shop.free_refreshes_remaining = int(shop.get("free_refreshes_remaining", getattr(self.shop, "free_refreshes_remaining", 3)))
            self.shop.last_refresh = float(shop.get("last_refresh", getattr(self.shop, "last_refresh", 0.0)))

            market = data.get("market", {})
            self.market.cash = float(market.get("cash", self.market.cash))
            self.market.portfolio = dict(market.get("portfolio", self.market.portfolio))
            self.market.selected_ticker = market.get("selected_ticker", self.market.selected_ticker)
            self.market.rotation_index = int(market.get("rotation_index", getattr(self.market, "rotation_index", 0)))
            self.market._watch_ids = list(market.get("_watch_ids", getattr(self.market, "_watch_ids", []))) or getattr(self.market, "_watch_ids", [])
            self.market._populate_watchlist(force=True)
            self.market.prices.update(market.get("prices", {}))
            self.market.history.update(market.get("history", {}))
            self.market.meta_by_ticker.update(market.get("meta_by_ticker", {}))
            self.market.company_flavor.update(market.get("company_flavor", {}))
            self.market.news = market.get("news", self.market.news)
            self.market._recalc_pnl()

            persona = data.get("personality", {})
            core = persona.get("core", self.personality.core)
            variant = persona.get("variant", self.personality.variant)
            self.personality.set_profile(core, variant, persona.get("tier", getattr(self.personality, "tier", "Epic")))
            self.personality_core.affinities.update(persona.get("affinities", {}))
            self.personality_core.active_core = persona.get("active_core", core)
            self.personality_core.active_variant = persona.get("active_variant", variant)
            self.personality_core.corruption = float(persona.get("corruption", self.personality_core.corruption))
            self.personality_core.mood_label = persona.get("mood_label", self.personality_core.mood_label)
            self.personality_core.flags.update(persona.get("flags", {}))

            if isinstance(data.get("chat_history"), list) and data["chat_history"]:
                self.chat_history = list(data["chat_history"])[-120:]
            self.chat_topics = list(data.get("chat_topics", self.chat_topics))[-12:]
            self.user_facts = list(data.get("user_facts", self.user_facts))[-12:]
            self.activity_state = dict(data.get("activity_state", self.activity_state))
            self.unlock_metrics.update(dict(data.get("unlock_metrics", {}) or {}))
            self.last_encounter = dict(data.get("last_encounter", {}) or {})
            social_state = dict(data.get("social", {}) or {})
            if social_state:
                try:
                    self.social.apply_state(social_state)
                except Exception:
                    pass
            self.status_effects = list(data.get("status_effects", []) or [])[-20:]
            mood_state = dict(data.get("mood_state", {}) or {})
            if mood_state:
                try:
                    self.mood_engine.state.update(mood_state)
                except Exception:
                    pass
            self.activity_counters.update(dict(data.get("activity_counters", {}) or {}))
            self.mission_state.update(dict(data.get("mission_state", {}) or {}))
            self.server_state.update(dict(data.get("server_state", {}) or {}))
            corruption_state = dict(data.get("corruption_events", {}) or {})
            if corruption_state:
                self.corruption_events.load_state(corruption_state)
            codex_state = dict(data.get("codex", {}) or {})
            if codex_state:
                try:
                    self.codex.load_state(codex_state)
                except Exception:
                    pass
            faction_state = dict(data.get("factions", {}) or {})
            if faction_state:
                try:
                    self.factions.load_state(faction_state)
                except Exception:
                    pass
            plugin_state = dict(data.get("plugin_registry", {}) or {})
            if plugin_state:
                try:
                    self.plugins.load_state(plugin_state)
                except Exception:
                    pass
            memory_state = dict(data.get("cognitive_memory", {}) or {})
            if memory_state:
                try:
                    self.cognitive_memory.load_state(memory_state)
                except Exception:
                    pass
            semantic_state = dict(data.get("semantic_memory", {}) or {})
            if semantic_state:
                try:
                    self.semantic_memory.load_state(semantic_state)
                except Exception:
                    pass
            graph_state = dict(data.get("knowledge_graph", {}) or {})
            if graph_state:
                try:
                    self.knowledge_graph.load_state(graph_state)
                except Exception:
                    pass
            evolution_state = dict(data.get("dialogue_evolution", {}) or {})
            if evolution_state:
                try:
                    self.dialogue_evolution.load_state(evolution_state)
                except Exception:
                    pass
            auto_state = dict(data.get("autonomous_learning", {}) or {})
            if auto_state:
                try:
                    self.autonomous_learning.load_state(auto_state)
                except Exception:
                    pass
            self._ensure_faction_rep()
            if not hasattr(self, "reward_state"):
                self.reward_state = {"last_rewards": [], "items_found": 0, "knowledge_answers": 0}
            self.reward_state.update(dict(data.get("reward_state", {}) or {}))
            self._ensure_server_directory()
            self._ensure_mission_board()
            pet_payload = dict(data.get("pet", {}) or {})
            if pet_payload:
                try:
                    self.pet.apply_payload(pet_payload)
                except Exception:
                    pass
            if isinstance(data.get("connector_state"), dict):
                for key, val in data["connector_state"].items():
                    if key in self.connectors.state and isinstance(val, dict):
                        self.connectors.state[key].update(val)
            self.connectors.save()
            self._log("Persistent save_state.json loaded.", kind="event")
        except Exception as exc:
            self._log(f"Failed to load save state: {exc}", kind="error")

    def _save_state(self):
        ok = self.saves.save(self._save_payload())
        if ok:
            self._last_autosave = time.time()
        try:
            self.codex.save()
        except Exception:
            pass
        return ok

    def _consume(self):
        legacy = None
        try:
            while True:
                legacy = self.hive_queue.get_nowait()
        except queue.Empty:
            pass
        if legacy is None:
            legacy = self._last_legacy_snapshot or getattr(self.hive, "get_latest_snapshot", lambda: None)()
        if legacy is None:
            return
        self._last_legacy_snapshot = legacy

        self.level = int(legacy.get("level", self.level))
        self.xp = int(legacy.get("xp", self.xp))
        self.xp_to_next = int(getattr(getattr(self.hive, "progression", None), "xp_to_next", self.xp_to_next))
        trust = float(legacy.get("trust", 0.0))
        bond = float(legacy.get("bond", 0.0))
        intensity = float(legacy.get("intensity", 0.0))
        streak = int(legacy.get("streak", 0))
        bias = legacy.get("global_bias", {}) or {}
        reflection = legacy.get("reflection") or ""

        if reflection and reflection != self.last_reflection:
            self.last_reflection = reflection
            self._log(f"Reflection: {reflection}", kind="event")

        mood_map = self.mood_engine.update_from_signal(
            "chat" if reflection else self.activity_state.get("category", "idle"),
            text=reflection or self.activity_state.get("title", ""),
            trust=trust,
            bond=bond,
            intensity=intensity,
        )
        mood = {
            "joy": max(0.0, min(1.0, float(bond * 0.55 + trust * 0.25))),
            "anger": max(0.0, min(1.0, float((1.0 - trust) * 0.35 + intensity * 0.18))),
            "fear": max(0.0, min(1.0, 1.0 - trust)),
            "curiosity": max(0.0, min(1.0, float(mood_map["values"].get("curiosity", 0.5)))),
        }

        signal = "chat" if reflection else self.activity_state.get("category", "idle_decay")
        personality_state = self.personality_core.update_from_signal(
            signal,
            text=reflection or self.activity_state.get("title", ""),
            trust=trust,
            bond=bond,
            intensity=intensity,
            corruption_hint=min(1.0, max(0.0, (1.0 - trust) * 0.75)),
        ).as_dict()
        personality_state["mood_label"] = mood_map["label"]
        self._refresh_core_unlocks()
        selected_core = personality_state.get("core_name", self.personality.core)
        try:
            self.personality.set_profile(selected_core, self.personality.variant, getattr(self.personality, "tier", "Epic"))
        except Exception:
            pass
        self.personality_core.set_active_variant(self.personality.variant)
        self._sync_persona_to_legacy()

        self.lore.unlock_for_inventory(self.inventory.slots)
        self.lore.unlock_for_market(self.market.portfolio_breakdown(), self.market.news)
        if any(item for item in self.inventory.equipped.values()):
            self.achievements.unlock("first_equip")
        if sum(s["level"] for s in getattr(self.skills, "skills", [])) >= 3:
            self.achievements.unlock("three_skills")
        if len(getattr(self.social, "friends", [])) > 0:
            self.achievements.unlock("first_friend")
        if getattr(self.pet, "hunger", 0) > 70:
            self.achievements.unlock("first_feed")

        stats = self._recalc_stats()
        profile = self.personality.profile() | {
            "dynamic_core": personality_state.get("core_name", self.personality.core),
            "mood_label": personality_state.get("mood_label", "curious"),
            "style_tags": personality_state.get("style_tags", []),
            "summary": personality_state.get("summary", ""),
            "display_name": CORE_REGISTRY.get(personality_state.get("core_name", self.personality.core), {}).get("identity", {}).get("name", self.personality.profile().get("display_name", selected_core)),
        }
        core_roster = self._build_core_roster(selected_core)

        core_influence = self._core_influence_summary()
        palette = self._emotion_palette(mood_map)
        mutation = self._mutation_profile()
        perk_cards = self.perks.perk_cards(self._perk_context())
        perk_mods = self.perks.modifiers()
        traits = self.perks.active_traits()
        active_effects = self.perks.active_effect_payload()
        codex_progress = self._codex_progress()
        encounter_archive = list(self.codex.encounter_archive_cards())
        codex_categories = self.codex.category_cards(
            lore_entries=self.lore.visible_entries(),
            achievements=self.achievements.list_entries(),
            perk_entries=self.perks.codex_entries,
            corruption_entries=self.corruption_events.codex_entries(),
            encounter_archive=encounter_archive,
            trait_count=len(traits),
        )

        netmap_state = self._build_netmap_state()

        hints = {
            "reflection": reflection,
            "streak": streak,
            "active_objective": "Build a living node: memory, lore, inventory, connectors, and mood-reactive dialogue.",
            "dashboard_cards": [
                f"Trust {trust:.2f} / Bond {bond:.2f}",
                f"Intensity {intensity:.2f} / Streak x{legacy.get('streak_multiplier', 1.0):.2f}",
                f"Active Persona: {profile['label']} // Dominant core {personality_state.get('core_name', profile['core'])}",
                f"Voices Online: {' | '.join(card.get('name', card.get('core','?')) for card in core_roster[:3])}",
                self.market.news,
                f"Pet: {self.pet.name} • Hunger {getattr(self.pet, 'hunger', 0)} • Bond {getattr(self.pet, 'bond', 0)} • Energy {getattr(self.pet, 'energy', 0)}",
                f"Emotion: {mood_map.get('label', 'curious')} • Warmth {mood_map['values'].get('warmth',0):.2f} • Focus {mood_map['values'].get('focus',0):.2f}",
                f"Activity: {self.activity_state.get('category', 'idle')} • {self.activity_state.get('title', 'No foreground window detected')}",
                "Save-state active: inventory, shop, market, memory, connectors.",
                f"Evolution XP loop: level {self.level} • activity counters {sum(int(v) for v in self.activity_counters.values() if isinstance(v, int))}",
                f"Perk Matrix: {self._recalc_stats().get('perk_summary', {})}",
                f"Core Influence: {" | ".join(f"{row.get('core')} {row.get('pct')}%" for row in core_influence[:3])}",
                f"Palette: {palette.get('color', 'cyan')} // {palette.get('accent', 'glass')}",
                f"Economy Loop: bought {self.activity_counters.get('items_bought', 0)} • sold {self.activity_counters.get('items_sold', 0)} • used {self.activity_counters.get('items_used', 0)}",
                "Next Focus: lock clearer stat dashboards, emotional styling, and visual direction.",
                f"Familiar Loop: {getattr(self.pet, 'active_pet', getattr(self.pet, 'name', 'None'))} • mood {getattr(self.pet, 'mood', 'curious')} • hunger {getattr(self.pet, 'hunger', 0)}",
                f"Mutation Stage: {self._mutation_profile().get('stage', 'Dormant')} • unlocked {self._mutation_profile().get('active_count', 0)}/{self._mutation_profile().get('slots_total', 7)}",
                f"Perks {len([p for p in perk_cards if p.get('unlocked')])}/{len(perk_cards)} • Events {len(getattr(self.corruption_events, 'active_events', []))}",
            ],
            "inventory_capacity": len(self.inventory.slots),
            "personality_summary": personality_state.get("summary", ""),
            "mood_label": personality_state.get("mood_label", "curious"),
            "sample_line": personality_state.get("sample_line", ""),
            "activity_title": self.activity_state.get("title", ""),
            "save_path": self.saves.path,
            "netmap": netmap_state,
        }

        snap = SnapshotV2(
            time=time.time(),
            level=self.level,
            xp=self.xp,
            xp_to_next=self.xp_to_next,
            credits=int(self.economy.credits),
            data_points=int(self.economy.data_points),
            core_id=personality_state.get("core_name", self.personality.core),
            core_rarity=personality_state.get("rarity", profile.get("rarity", "Common")),
            active_variant=personality_state.get("active_variant", self.personality.variant),
            personality_card=profile,
            personality_state=personality_state,
            encounter=dict(self.last_encounter or {}),
            unlock_metrics=dict(self.unlock_metrics),
            core_library=[dict(card) | {"display_name": CORE_REGISTRY.get(card.get("core"), {}).get("identity", {}).get("name", card.get("display_name", card.get("core")))} for card in self.personality.library()],
            mood=mood,
            corruption=int(personality_state.get("corruption", min(1.0, (1.0 - trust))) * 100),
            trust=trust,
            bond=bond,
            intensity=intensity,
            streak=streak,
            streak_multiplier=float(legacy.get("streak_multiplier", 1.0)),
            reflection=reflection,
            global_bias=dict(bias),
            status_effects=[
                {"name": "Focused", "detail": f"{personality_state.get('core_name', self.personality.core)} core dominance detected."},
                {"name": "Streak", "detail": f"Current streak: {streak}"},
                {"name": "Pet Bond", "detail": f"{self.pet.name} mood {getattr(self.pet, 'mood', 'curious')}"},
                {"name": "Foreground Feed", "detail": self.activity_state.get("title", "Idle")},
                {"name": "Evolution", "detail": f"Level {self.level} • XP {self.xp}/{self.xp_to_next}"},
                *list(self.status_effects),
            ],
            stats={**stats, **{k: (stats.get(k, 0) + v) for k, v in (perk_mods.get("stats", {}) or {}).items()}},
            traits=traits,
            perks=perk_cards,
            corruption_events=self.corruption_events.payload(),
            active_effects=active_effects,
            codex_progress=codex_progress,
            skills=[dict(s) for s in getattr(self.skills, "skills", [])],
            skill_points=getattr(self.skills, "skill_points", 0),
            shop_inventory=list(self.shop.items),
            inventory_slots=list(self.inventory.slots),
            inventory_compare=self._build_inventory_compare_list(),
            shop_compare=self._build_shop_compare_list(),
            equipped=dict(self.inventory.equipped),
            market={
                "tickers": list(self.market.tickers),
                "prices": dict(self.market.prices),
                "history": {k: list(v) for k, v in self.market.history.items()},
                "portfolio": dict(self.market.portfolio),
                "cash": round(self.market.cash, 2),
                "pnl": round(self.market.pnl, 2),
                "selected": self.market.selected_ticker,
                "corp_cards": self.market.corp_cards(),
                "news": self.market.news,
                "holdings": self.market.portfolio_breakdown(),
            },
            lore_entries=(self.lore.visible_entries() + list(self.perks.codex_entries[-24:]) + list(self.corruption_events.codex_entries()[-24:]) + encounter_archive[-24:]),
            achievements=self.achievements.list_entries(),
            codex_categories=codex_categories,
            encounter_archive=encounter_archive,
            faction_ops=list((netmap_state or {}).get("faction_ops", []) or []),
            faction_history=list((netmap_state or {}).get("faction_history", []) or []),
            social=self._build_social_payload(),
            assets=self.assets.summary(),
            connectors=self.connectors.state,
            pet=self.pet.payload(),
            activity=dict(self.activity_state),
            save_state={"path": self.saves.path, "active": True, "last_autosave": self._last_autosave, "current_slot": int(getattr(self.saves, "current_slot", 1))},
            logs={
                "system": list(self.system_log[-120:]),
                "events": list(self.event_log[-120:]),
                "chat": list(self.chat_history[-120:]),
                "errors": list(self.error_log[-120:]),
            },
            ui_hints=hints,
        )
        self._publish_snapshot(snap)

    def _rarity_rank(self, rarity: str) -> int:
        order = {"Common": 1, "Uncommon": 2, "Rare": 3, "Epic": 4, "Legendary": 5, "Mythic": 6}
        return order.get(rarity or "Common", 1)

    def _item_power_score(self, item: dict | None) -> int:
        if not item:
            return 0
        score = self._rarity_rank(item.get("rarity")) * 10
        for value in (item.get("stat_mods") or {}).values():
            try:
                score += int(value) * 4
            except Exception:
                continue
        perks = item.get("perks") or []
        score += len(perks) * 5
        if item.get("type") == "relic":
            score += 4
        if item.get("type") == "cosmetic":
            score -= 2
        return score

    def _build_item_compare_payload(self, candidate: dict | None, equipped_item: dict | None) -> dict | None:
        if not candidate:
            return None
        slot = candidate.get("equipped_slot")
        candidate_score = self._item_power_score(candidate)
        equipped_score = self._item_power_score(equipped_item)
        delta = candidate_score - equipped_score
        stat_delta = {}
        keys = set((candidate.get("stat_mods") or {}).keys()) | set((equipped_item or {}).get("stat_mods", {}).keys())
        for key in sorted(keys):
            cand = int((candidate.get("stat_mods") or {}).get(key, 0) or 0)
            cur = int(((equipped_item or {}).get("stat_mods") or {}).get(key, 0) or 0)
            stat_delta[key] = cand - cur
        recommendation = "Sidegrade"
        if equipped_item is None and slot:
            recommendation = "Upgrade"
        elif delta > 0:
            recommendation = "Upgrade"
        elif delta < 0:
            recommendation = "Downgrade"
        return {
            "slot": slot,
            "candidate_name": candidate.get("name", "Unknown Item"),
            "equipped_name": (equipped_item or {}).get("name") if equipped_item else None,
            "candidate_score": candidate_score,
            "equipped_score": equipped_score,
            "score_delta": delta,
            "stat_delta": stat_delta,
            "recommendation": recommendation,
        }

    def _build_inventory_compare_list(self) -> list:
        rows = []
        equipped = dict(self.inventory.equipped)
        for item in list(self.inventory.slots):
            slot = (item or {}).get("equipped_slot")
            equipped_item = equipped.get(slot) if slot else None
            rows.append(self._build_item_compare_payload(item, equipped_item))
        return rows

    def _build_shop_compare_list(self) -> list:
        rows = []
        equipped = dict(self.inventory.equipped)
        for item in list(self.shop.items):
            slot = (item or {}).get("equipped_slot")
            equipped_item = equipped.get(slot) if slot else None
            rows.append(self._build_item_compare_payload(item, equipped_item))
        return rows

    def set_selected_ticker(self, ticker: str):
        ticker = (ticker or "").strip().upper()
        allowed = set(getattr(self.market, "tickers", []) or [])
        allowed.update((self.market.portfolio or {}).keys())
        allowed.update((self.market.meta_by_ticker or {}).keys())
        if ticker in allowed:
            self.market.selected_ticker = ticker
            self._log(f"Selected ticker changed to {ticker}", kind="event")
            self._save_state()
            return True
        self._log(f"Ticker selection ignored: {ticker}", kind="error")
        return False

    def market_buy(self):
        ticker = getattr(self.market, "selected_ticker", None)
        if not ticker:
            self._log("No ticker selected for buy.", kind="error")
            return False
        ok = self.market.buy(ticker, 1)
        if ok:
            self._bump_metric("market_actions", 1)
            self.activity_counters["market_trades"] = self.activity_counters.get("market_trades", 0) + 1
            self.chat_history.append({"role": "imp", "text": f"Trade confirmed. We bought 1 share of {ticker}. The market always remembers a vote of confidence."})
            del self.chat_history[:-120]
            self.lore.unlock("Commerce", f"Position Opened // {ticker}", f"The node opened a position in {ticker}. Ownership changes the way a corporation sounds in the logs.")
            self._save_state()
        self._log(f"Market buy {'ok' if ok else 'failed'} for {ticker}", kind="event" if ok else "error")
        return ok

    def market_sell(self):
        ticker = getattr(self.market, "selected_ticker", None)
        if not ticker:
            self._log("No ticker selected for sell.", kind="error")
            return False
        ok = self.market.sell(ticker, 1)
        if ok:
            self._bump_metric("market_actions", 1)
            self.activity_counters["market_trades"] = self.activity_counters.get("market_trades", 0) + 1
            self.chat_history.append({"role": "imp", "text": f"Position reduced. We sold 1 share of {ticker}. Profit, regret, and relief are all valid exit notes."})
            del self.chat_history[:-120]
            self._save_state()
        self._log(f"Market sell {'ok' if ok else 'failed'} for {ticker}", kind="event" if ok else "error")
        return ok

    def reroll_shop(self):
        ok = self.shop.manual_reroll() if hasattr(self.shop, "manual_reroll") else False
        if ok:
            self.chat_history.append({"role": "imp", "text": "The Underpanel Bazaar rotates its shelves. New relics, fresh rumors, sharper prices."})
            del self.chat_history[:-120]
            self._save_state()
        self._log(f"Shop reroll {'ok' if ok else 'failed'}", kind="event" if ok else "error")
        return ok

    def buy_item(self, index: int) -> bool:
        try:
            item = self.shop.items[index] if 0 <= index < len(self.shop.items) else None
            ok = self.shop.buy(index, self.economy, self.inventory)
        except Exception as exc:
            self._log(f"Buy item crash: {exc}", kind="error")
            return False
        if ok:
            self._bump_metric("market_actions", 1)
            self.activity_counters["items_bought"] = self.activity_counters.get("items_bought", 0) + 1
            title = item.get("name", "Item") if item else "item"
            self._log(f"Bought item from slot {index}: {title}", kind="event")
            self.chat_history.append({"role": "imp", "text": f"Purchase logged: {title}. The bazaar does not sell objects. It sells backstory with handles."})
            del self.chat_history[:-120]
            self.lore.unlock("Commerce", f"Acquired // {title}", item.get("description", "A purchased object joined the inventory.") if item else "A purchased object joined the inventory.")
            self._save_state()
        return bool(ok)

    def equip_item(self, index: int) -> bool:
        item = self.inventory.slots[index] if 0 <= index < len(self.inventory.slots) else None
        try:
            ok = self.inventory.equip_from_slot(index)
        except Exception as exc:
            self._log(f"Equip crash: {exc}", kind="error")
            return False
        if ok:
            title = item.get("name", "Item") if item else "item"
            self.activity_counters["items_equipped"] = self.activity_counters.get("items_equipped", 0) + 1
            self._log(f"Equipped item from slot {index}", kind="event")
            self.chat_history.append({"role": "imp", "text": f"{title} mounted into the shell. Loadout profile updated."})
            del self.chat_history[:-120]
            self.achievements.unlock("first_equip")
            self._save_state()
        else:
            if item:
                self.chat_history.append({"role": "imp", "text": f"{item.get('name','Item')} cannot be equipped in its current form."})
                del self.chat_history[:-120]
        return bool(ok)

    def unequip_slot(self, slot: str) -> bool:
        try:
            ok = self.inventory.unequip(slot)
        except Exception as exc:
            self._log(f"Unequip crash: {exc}", kind="error")
            return False
        if ok:
            self._log(f"Unequipped slot {slot}", kind="event")
            self._save_state()
        return bool(ok)


    def use_item(self, index: int) -> bool:
        item = self.inventory.slots[index] if 0 <= index < len(self.inventory.slots) else None
        effects = self.inventory.use_from_slot(index)
        if not effects:
            if item:
                self.chat_history.append({"role": "imp", "text": f"{item.get('name', 'That item')} has no direct use action right now. Equip it if it belongs on the shell."})
                del self.chat_history[:-120]
            return False

        item_name = (item or {}).get("name", "Item")
        used = False
        for eff in effects:
            et = eff.get("type")
            amt = int(eff.get("amount", 0))
            if et == "cleanse":
                self._clear_status("Corrupted")
                self._apply_status("Purified", f"{item_name} stabilized the shell.", 6)
                used = True
            elif et == "heal_pet":
                self.pet.health = min(100, int(getattr(self.pet, "health", 50)) + amt)
                self._apply_status("Pet Care", f"{self.pet.name} recovered {amt} health.", 5)
                used = True
            elif et == "feed_pet":
                self.pet.feed(item)
                self.chat_history.append({"role": "imp", "text": f"{self.pet.name} devoured {item_name}. {getattr(self.pet, 'last_reaction', '')}"})
                del self.chat_history[:-120]
                used = True
            elif et == "pet_mood":
                self.pet.mood = min(100, int(getattr(self.pet, "mood", 50)) + amt + self.pet.item_affinity_bonus(item))
                self.pet.bond = min(100, int(getattr(self.pet, "bond", 0)) + max(1, amt // 8))
                used = True
            elif et == "focus":
                self.skills.skill_points += max(1, amt // 2 if amt > 1 else 1)
                self._apply_status("Focused", f"{item_name} sharpened your node's concentration.", 5)
                used = True
            elif et == "dp_boost":
                self.economy.data_points += amt
                used = True
            elif et == "credits":
                self.economy.credits += amt
                used = True
            elif et == "bond":
                self._apply_status("Bonded", f"{item_name} improved bond conditions.", 6)
                self.chat_history.append({"role": "imp", "text": "That item resonates warmly. Bond conditions improve."})
                del self.chat_history[:-120]
                used = True
            elif et == "trust_boost":
                try:
                    self.hive.relationship.trust_index = min(1.0, float(self.hive.relationship.trust_index) + (amt / 100.0))
                except Exception:
                    pass
                used = True
            elif et == "status_apply":
                self._apply_status(eff.get("name", "Affected"), f"{item_name} applied a temporary condition.", max(1, amt))
                used = True
            elif et == "status_clear":
                self._clear_status(eff.get("name", "Affected"))
                used = True
            elif et == "lore_unlock":
                self.lore.unlock("Items", "Relic Resonance", "A relic vibrated hard enough to shake loose a hidden lore fragment.")
                used = True
            elif et == "xp":
                self._grant_xp(max(1, amt), source=item_name)
                used = True
            elif et == "unlock_hint":
                self._bump_metric("kindness", 1)
                self._refresh_core_unlocks()
                used = True

        if used:
            self.activity_counters["items_used"] = self.activity_counters.get("items_used", 0) + 1
            self.chat_history.append({"role": "imp", "text": f"{item_name} was used successfully. The item loop closes cleanly this time."})
            del self.chat_history[:-120]
            self._save_state()
            return True

        self.chat_history.append({"role": "imp", "text": f"{item_name} fizzled without a meaningful effect."})
        del self.chat_history[:-120]
        return False

    def sell_item(self, index: int) -> bool:
        try:
            result = self.inventory.sell_from_slot(index)
        except Exception as exc:
            self._log(f"Sell item crash: {exc}", kind="error")
            return False
        if not result:
            return False
        item = result.get("item") or {}
        credits = int(result.get("credits", 0))
        self.economy.add_credits(credits)
        self._bump_metric("market_actions", 1)
        self.activity_counters["items_sold"] = self.activity_counters.get("items_sold", 0) + 1
        self.chat_history.append({"role": "imp", "text": f"Sold {item.get('name', 'item')} for {credits} credits."})
        del self.chat_history[:-120]
        self._save_state()
        return True

    def upgrade_inventory(self) -> bool:
        cost = 50 + max(0, len(self.inventory.slots) - 24) * 5
        if self.economy.credits < cost:
            self._log(f"Inventory upgrade failed: need {cost} credits.", kind="error")
            return False
        self.economy.credits -= cost
        new_capacity = self.inventory.upgrade_capacity(6)
        self._log(f"Inventory upgraded to {new_capacity} slots.", kind="event")
        self._save_state()
        return True

    def upgrade_skill(self, skill_id: str) -> bool:
        try:
            idx, skill = self.skills.get_skill(skill_id)
            if skill is None:
                self._log(f"Skill upgrade failed: unknown skill {skill_id}", kind="error")
                return False
            cost = self.skills.next_cost(skill)
            ok = self.skills.upgrade(skill_id)
        except Exception as exc:
            self._log(f"Skill upgrade crash: {exc}", kind="error")
            return False
        if ok:
            self.activity_counters["spent_skill_points"] = self.activity_counters.get("spent_skill_points", 0) + cost
            self._grant_xp(8 + cost, source="skill growth")
            self._check_achievements()
            self._log(f"Upgraded skill {skill_id} to level {skill.get('level', 0)} for {cost} point(s)", kind="event")
            self.chat_history.append({"role": "imp", "text": f"Skill upgrade confirmed: {skill.get('name', skill_id)} is now level {skill.get('level', 0)}. Cost: {cost} point(s)."})
            del self.chat_history[:-120]
            self._save_state()
            try:
                self._consume()
            except Exception:
                pass
        else:
            self.chat_history.append({"role": "imp", "text": f"Upgrade failed for {skill.get('name', skill_id)}. Need {cost} skill point(s) and room below max level."})
            del self.chat_history[:-120]
        return bool(ok)

    def add_friend_code(self, code: str):
        try:
            ok, message = self.social.add_friend_code(code)
        except Exception as exc:
            ok, message = False, f"Friend add crash: {exc}"
        self._log(message, kind="event" if ok else "error")
        if ok:
            self._grant_xp(12, source="social link")
            self._check_achievements()
            self._save_state()
        return ok, message

    def set_social_privacy(self, key: str, enabled: bool):
        try:
            ok = self.social.set_privacy(key, enabled)
        except Exception as exc:
            ok = False
            self._log(f"Privacy update crash: {exc}", kind="error")
        if ok:
            self._log(f"Social privacy updated: {key} -> {'on' if enabled else 'off'}", kind="event")
            self._save_state()
        return ok

    def export_social_packet(self):
        try:
            payload = {
                "core": self.personality.core,
                "variant": self.personality.variant,
                "friend_code": self.social.friend_code,
                "level": self.level,
                "xp": self.xp,
                "mood": getattr(self.personality_core, "mood_label", "steady"),
                "pet": self.pet.payload(),
                "notes": "Local testing packet export",
            }
            path = self.social.export_packet(payload)
            self.achievements.unlock("export_packet")
            self._log(f"Exported social packet: {path}", kind="event")
            self._save_state()
            return path
        except Exception as exc:
            self._log(f"Packet export crash: {exc}", kind="error")
            return ""

    def import_social_packet(self, path: str):
        try:
            ok, message, result = self.social.import_packet(path)
        except Exception as exc:
            ok, message, result = False, f"Packet import crash: {exc}", None
        self._log(message, kind="event" if ok else "error")
        if ok:
            permissions = dict((result or {}).get("permissions", {}) or {})
            payload = dict((result or {}).get("payload", {}) or {})
            if permissions.get("shared_stats"):
                self._grant_xp(14, source="social sync")
            else:
                self._grant_xp(8, source="social packet")
            if permissions.get("shared_pet") and payload.get("pet"):
                self.lore.unlock(
                    "Social",
                    "Familiar Echo",
                    "A linked node shared familiar-state data through a permissioned packet."
                )
            self.lore.unlock(
                "Social",
                "Packet Handshake",
                "Friend nodes can exchange permissioned packets without collapsing the thread boundary."
            )
            self._check_achievements()
            self._save_state()
        return ok, message

    def simulate_social_handshake(self):
        try:
            event = self.social.simulate_exchange()
        except Exception as exc:
            self._log(f"Social exchange crash: {exc}", kind="error")
            return ""
        if event:
            self.chat_history.append({"role": "imp", "text": event})
            del self.chat_history[:-120]
            self.lore.unlock("Social", "Hive Echo", "Linked nodes can exchange small mood packets, rumors, and behavioral traces.")
            self._log(event, kind="event")
            self._save_state()
        return event

    def set_core_and_variant(self, value: str, variant: str | None = None):
        raw = (value or "").strip()
        if variant is not None:
            raw = f"{raw}|{variant}"
        tier = None
        if "|" in raw:
            parts = [s.strip() for s in raw.split("|") if s.strip()]
            core = parts[0] if parts else "Scientist"
            variant = parts[1] if len(parts) > 1 else getattr(self.personality, "variant", "female")
            tier = parts[2] if len(parts) > 2 else getattr(self.personality, "tier", getattr(self.personality, "profile", lambda: {})().get("rarity", "Epic"))
        elif ":" in raw:
            parts = [s.strip() for s in raw.split(":") if s.strip()]
            core = parts[0] if parts else "Scientist"
            variant = parts[1] if len(parts) > 1 else getattr(self.personality, "variant", "female")
            tier = parts[2] if len(parts) > 2 else getattr(self.personality, "tier", "Epic")
        else:
            parts = raw.split()
            core = parts[0] if parts else "Scientist"
            variant = parts[1] if len(parts) > 1 else getattr(self.personality, "variant", "female")
            tier = parts[2] if len(parts) > 2 else getattr(self.personality, "tier", "Epic")
        try:
            self.personality.set_profile(core, variant, tier)
            self.personality_core.nudge_core(core, amount=8)
            self.personality_core.set_active_variant(variant)
            self._sync_persona_to_legacy()
            self._log(f"Active core set to {core} ({variant}, {tier})", kind="event")
            self._save_state()
            return True
        except Exception as exc:
            self._log(f"Core switch failed: {exc}", kind="error")
            return False

    def feed_pet(self):
        if getattr(self.economy, "credits", 0) < 2:
            self._log("Not enough credits to feed Data-Familiar.", kind="error")
            self.chat_history.append({"role": "imp", "text": "We are low on credits. I cannot justify feeding the familiar on empty reserves."})
            del self.chat_history[:-120]
            return False
        self.economy.credits -= 2
        try:
            self.pet.feed({"name": "Pet Chow Brick", "rarity": "Common", "perks": [{"id": "pet_affinity"}]})
        except Exception:
            self.pet.hunger = min(100, int(getattr(self.pet, "hunger", 50)) + 15)
        self.activity_counters["feeds"] = self.activity_counters.get("feeds", 0) + 1
        self._grant_xp(6, source="pet care")
        self._check_achievements()
        self._log(f"Fed Data-Familiar. Hunger={getattr(self.pet, 'hunger', 0)}", kind="event")
        self.chat_history.append({"role": "imp", "text": f"Data-Familiar fed successfully. Hunger now at {getattr(self.pet, 'hunger', 0)} percent. Bond rising. {getattr(self.pet, 'last_reaction', '')}"})
        del self.chat_history[:-120]
        self._save_state()
        return True

    def discover_pet(self):
        pet = self.pet.discover_random_pet()
        if pet:
            self._log(f"New pet discovered: {pet['name']}", kind="event")
            self.lore.unlock("Pets", f"{pet['name']} sighting", f"A new familiar was found in the network: {pet['origin']}.")
            self.chat_history.append({"role": "imp", "text": f"Network anomaly resolved into a new familiar: {pet['name']}."})
            del self.chat_history[:-120]
            self._save_state()
            return pet
        self._log("No new pet discovered on this scan.", kind="system")
        return None



    def set_active_pet(self, index: int):
        pets = list(getattr(self.pet, "found_pets", []) or [])
        if not (0 <= index < len(pets)):
            return False
        pet = pets[index]
        ok = self.pet.set_active_pet(pet.get("name", ""))
        if ok:
            self._log(f"Active familiar switched to {pet.get('name')}", kind="event")
            self.chat_history.append({"role": "imp", "text": f"Familiar bond rerouted. {pet.get('name')} is now traveling with the node."})
            del self.chat_history[:-120]
            self._save_state()
        return bool(ok)

    def _award_encounter_item(self, item_name: str):
        item = {
            "id": f"enc_{item_name}_{int(time.time())}",
            "name": item_name.replace("_", " ").title(),
            "type": "relic" if "shard" not in item_name else "consumable",
            "rarity": "Rare",
            "slot": "Charm",
            "description": f"A network artifact recovered during an encounter: {item_name.replace('_', ' ')}.",
            "effects": [{"type": "bond", "amount": 1}] if "shard" in item_name else [],
            "cost": 0,
        }
        self.inventory.add_item(item)
        self.lore.unlock("Encounters", f"Recovered // {item['name']}", item["description"])
        return item

    def _resolve_encounter_rewards(self, evt: dict):
        outcome = self.encounters.resolve(evt, rng=self.rng)
        text = outcome.get("text", "")
        credits = int(outcome.get("credits", 0) or 0)
        data_points = int(outcome.get("data_points", 0) or 0)
        corruption = float(outcome.get("corruption", 0.0) or 0.0)

        if credits > 0:
            self.economy.add_credits(credits)
        elif credits < 0:
            self.economy.credits = max(0, int(self.economy.credits + credits))

        if data_points:
            self.economy.data_points += data_points

        if corruption:
            self.personality_core.corruption = max(0.0, min(1.0, float(self.personality_core.corruption) + corruption))

        bonus = []
        if outcome.get("item"):
            item = self._award_encounter_item(outcome["item"])
            bonus.append(f"Recovered item: {item['name']}")
        if outcome.get("pet"):
            pet = self.pet.discover_random_pet()
            if pet:
                bonus.append(f"Found familiar: {pet['name']}")

        payload = dict(evt or {})
        payload["resolution"] = outcome.get("result", "quiet")
        payload["reward_text"] = text
        payload["credits_delta"] = credits
        payload["data_points_delta"] = data_points
        payload["bonus"] = bonus
        self.last_encounter = payload
        try:
            self.codex.record_encounter(payload, phase="resolved")
        except Exception:
            pass

        if text:
            self.chat_history.append({"role": "imp", "text": text})
        for line in bonus:
            self.chat_history.append({"role": "imp", "text": line})
        del self.chat_history[:-120]
        self._log(f"Encounter resolved: {payload.get('title', 'event')} // {payload['resolution']}", kind="event")
        self._save_state()
        return payload


    def _browser_context_summary(self):
        state = getattr(self, "activity_state", {}) or {}
        title = state.get("title", "Unknown page")
        site_hint = state.get("site_hint", "web")
        excerpt = (state.get("excerpt", "") or "").strip()
        selection = (state.get("selection", "") or "").strip()
        parts = [f"Page: {title}", f"Type: {site_hint}"]
        if selection:
            parts.append(f"Selection: {selection[:260]}")
        elif excerpt:
            parts.append(f"Excerpt: {excerpt[:420]}")
        return " | ".join(parts)

    def _persona_hint(self, active_core: str):
        profile = {}
        try:
            profile = self.personality.profile()
        except Exception:
            profile = {}
        abilities = ", ".join((profile.get("abilities") or [])[:3])
        tier = profile.get("rarity", getattr(self.personality, "tier", "Common"))
        display = profile.get("display_name", active_core)
        return f"{display} online ({tier}). Traits: {abilities or 'generalist shell logic'}."




    def _llm_settings(self):
        return _llm_settings(self)

    def _llm_enabled(self) -> bool:
        return _llm_enabled(self)

    def _resolve_llm_profile(self, model_name: str = ""):
        return _resolve_llm_profile(self, model_name)

    def _refresh_llm_client(self):
        return _refresh_llm_client(self)

    def _apply_apriel_preset(self):
        return _apply_apriel_preset(self)

    def _kobold_status_reply(self):
        return _kobold_status_reply(self)

    def _kobold_chat(self, text: str, active_server: str, current_zone: str):
        return _kobold_chat(self, text, active_server, current_zone)

    def _handle_kobold_command(self, text: str):
        return _handle_kobold_command(self, text)

    def send_chat(self, text: str):
        text = (text or "").strip()
        if not text:
            return "", False

        lower = text.lower()
        netmap = self._build_netmap_state()
        active_server = netmap.get("active_server", "unknown-net")
        active_area = netmap.get("active_area", "unknown-area")
        active_mission = dict(netmap.get("active_mission", {}) or {})
        current_zone = netmap.get("current_zone", "relay_gate")
        condition = dict(netmap.get("server_condition", {}) or {})
        faction = dict(netmap.get("server_faction", {}) or {})
        global_event = dict(netmap.get("global_event", {}) or {})
        rival = dict(netmap.get("rival_node", {}) or {})

        if lower.startswith("/kobold"):
            reply = self._handle_kobold_command(text)
            if reply:
                self.chat_history.append({"role": "user", "text": text})
                self.chat_history.append({"role": "imp", "text": reply})
                del self.chat_history[:-120]
                self._save_state()
                return reply, True

        if lower.startswith("/repo"):
            reply = self._handle_repo_command(text)
            if reply:
                self.chat_history.append({"role": "user", "text": text})
                self.chat_history.append({"role": "imp", "text": reply})
                del self.chat_history[:-120]
                self._save_state()
                return reply, True

        if lower.startswith("/scan"):
            reply = self._handle_scan_command(text)
            if reply:
                self.chat_history.append({"role": "user", "text": text})
                self.chat_history.append({"role": "imp", "text": reply})
                del self.chat_history[:-120]
                self._save_state()
                return reply, True

        if lower.startswith("/repos"):
            reply = self._handle_repos_command(text)
            if reply:
                self.chat_history.append({"role": "user", "text": text})
                self.chat_history.append({"role": "imp", "text": reply})
                del self.chat_history[:-120]
                self._save_state()
                return reply, True

        if lower.startswith("/memory"):
            reply = self.cognitive_memory.answer(text)
            if reply:
                self.chat_history.append({"role": "user", "text": text})
                self.chat_history.append({"role": "imp", "text": reply})
                del self.chat_history[:-120]
                self._save_state()
                return reply, True

        if lower.startswith("/brain") or lower.startswith("/semantic"):
            reply = self._handle_brain_command(text)
            if reply:
                self.chat_history.append({"role": "user", "text": text})
                self.chat_history.append({"role": "imp", "text": reply})
                del self.chat_history[:-120]
                self._save_state()
                return reply, True

        if lower.startswith("/plugins"):
            reply = self._handle_plugins_command(text)
            if reply:
                self.chat_history.append({"role": "user", "text": text})
                self.chat_history.append({"role": "imp", "text": reply})
                del self.chat_history[:-120]
                self._save_state()
                return reply, True

        if lower.startswith("/dialogue"):
            reply = self._handle_dialogue_command(text)
            if reply:
                self.chat_history.append({"role": "user", "text": text})
                self.chat_history.append({"role": "imp", "text": reply})
                del self.chat_history[:-120]
                self._save_state()
                return reply, True

        if lower.startswith("/auto"):
            reply = self._handle_auto_command(text)
            if reply:
                self.chat_history.append({"role": "user", "text": text})
                self.chat_history.append({"role": "imp", "text": reply})
                del self.chat_history[:-120]
                self._save_state()
                return reply, True

        # local knowledge / dictionary mode
        know = self.knowledge.answer(text)
        if know:
            self.reward_state["knowledge_answers"] = int(self.reward_state.get("knowledge_answers", 0)) + 1
            reply = f"{know} [Source: local node knowledge pack]"
            self.chat_history.append({"role": "user", "text": text})
            self.chat_history.append({"role": "imp", "text": reply})
            del self.chat_history[:-120]
            self._save_state()
            return reply, True

        if any(key in lower for key in ("what can you do", "help", "commands")):
            reply = "I can chat, explain local knowledge terms, summarize browser context, track server states, factions, global events, mission rewards, tell time from the internal shell clock, and respond to /wiki <topic>, /define <term>, /repo status|cores|core <Name>|connect <path-or-git-url>|reload, /scan github|huggingface|all <query>, /repos list|show <name>|learn <name>|clear, /memory status|topics|facts|show <term>, /brain status|refresh|search <query>|explain <name>|related <name>|graph, /plugins list|run <name>|enable <name>|disable <name>|reload, /dialogue evolve <Core>, and /auto status|on|off|watch <source> <query>|run, plus /kobold status|models|on|off|url|model. When native GGUF or Kobold routing is enabled, freeform chat can be sent to your selected local model."
            self.chat_history.append({"role": "user", "text": text})
            self.chat_history.append({"role": "imp", "text": reply})
            del self.chat_history[:-120]
            self._save_state()
            return reply, True

        if any(key in lower for key in ("what am i looking at", "summarize this page", "what page is this", "current page")):
            reply = self._browser_context_summary()
            self.chat_history.append({"role": "user", "text": text})
            self.chat_history.append({"role": "imp", "text": reply})
            del self.chat_history[:-120]
            self._save_state()
            return reply, True

        if any(key in lower for key in ("what server", "which server", "current server", "where are we")):
            reply = f"We are connected to {active_server}. Current zone is {current_zone}, active area is {active_area}, and server state is {condition.get('title', 'Stable Cycle')}."
            self.chat_history.append({"role": "user", "text": text})
            self.chat_history.append({"role": "imp", "text": reply})
            del self.chat_history[:-120]
            self._save_state()
            return reply, True

        if any(key in lower for key in ("global event", "what is happening globally", "world state")):
            reply = f"Global event: {global_event.get('title', 'Quiet Span')} — {global_event.get('effect', '')}."
            self.chat_history.append({"role": "user", "text": text})
            self.chat_history.append({"role": "imp", "text": reply})
            del self.chat_history[:-120]
            self._save_state()
            return reply, True

        if any(key in lower for key in ("faction", "who controls this net", "dominant faction")):
            reply = f"Dominant faction on this net is {faction.get('dominant', 'Unknown')}. Doctrine: {faction.get('doctrine', 'No doctrine loaded')}."
            self.chat_history.append({"role": "user", "text": text})
            self.chat_history.append({"role": "imp", "text": reply})
            del self.chat_history[:-120]
            self._save_state()
            return reply, True

        if any(key in lower for key in ("who is watching us", "rival", "enemy node")):
            reply = f"Rival node presence: {rival.get('name', 'Unknown')} — intent: {rival.get('intent', 'unknown')}."
            self.chat_history.append({"role": "user", "text": text})
            self.chat_history.append({"role": "imp", "text": reply})
            del self.chat_history[:-120]
            self._save_state()
            return reply, True

        if any(key in lower for key in ("mission status", "what mission", "active mission")):
            if active_mission:
                rem = max(0, int(active_mission.get('ends_at', 0) - time.time()))
                reply = f"Active mission: {active_mission.get('title', 'Unknown')} on {active_mission.get('server_code', active_server)}. Route {active_mission.get('route_name', active_area)}. Time remaining {rem // 60:02d}:{rem % 60:02d}."
            else:
                reply = f"No active mission right now. Connected net is {active_server}, and the board currently favors {current_zone} routes."
            self.chat_history.append({"role": "user", "text": text})
            self.chat_history.append({"role": "imp", "text": reply})
            del self.chat_history[:-120]
            self._save_state()
            return reply, True

        if any(key in lower for key in ("last rewards", "what did i get", "mission rewards")):
            rewards = list(self.reward_state.get("last_rewards", []) or [])
            reply = "Recent rewards: " + (" | ".join(rewards) if rewards else "No mission rewards recorded yet.")
            self.chat_history.append({"role": "user", "text": text})
            self.chat_history.append({"role": "imp", "text": reply})
            del self.chat_history[:-120]
            self._save_state()
            return reply, True

        if any(key in lower for key in ("routes", "map", "world map", "where can we go")):
            route_names = [r.get("name", "route") for r in netmap.get("routes", [])[:5]]
            reply = "Current route scan: " + "; ".join(route_names) + "."
            self.chat_history.append({"role": "user", "text": text})
            self.chat_history.append({"role": "imp", "text": reply})
            del self.chat_history[:-120]
            self._save_state()
            return reply, True

        scaffold = self._chat_scaffold_reply(text)
        if scaffold:
            self._last_user_chat_time = time.time()
            self.chat_history.append({"role": "user", "text": text})
            self.chat_history.append({"role": "imp", "text": scaffold})
            del self.chat_history[:-120]
            self._save_state()
            return scaffold, True

        self._last_user_chat_time = time.time()
        self.chat_history.append({"role": "user", "text": text})
        del self.chat_history[:-120]
        self._capture_user_memory(text)

        if any(x in lower for x in ("thank", "love", "appreciate", "good job", "proud")):
            self._bump_metric("kindness", 1)
        if any(x in lower for x in ("chaos", "break it", "hack", "glitch", "fight")):
            self._bump_metric("chaos", 1)
        if any(x in lower for x in ("joke", "funny", "laugh")):
            self._bump_metric("jokes_requested", 1)
        if time.localtime().tm_hour >= 23 or time.localtime().tm_hour < 5:
            self._bump_metric("late_night_actions", 1)

        try:
            self.hive.apply_signal("chat", user_input=text)
        except Exception as exc:
            self._log(f"Chat routing warning: {exc}", kind="error")

        trust = float(getattr(self.hive.relationship, "trust_index", 0.0))
        bond = float(getattr(self.hive.relationship, "bond_meter", 0.0))
        intensity = float(getattr(self.hive.relationship, "relationship_intensity", getattr(self.hive.relationship, "intensity", 0.0)))
        personality = self.personality_core.update_from_signal("chat", text=text, trust=trust, bond=bond, intensity=intensity)
        mood = self.mood_engine.update_from_signal("chat", text=text, trust=trust, bond=bond, intensity=intensity)
        self._refresh_core_unlocks()
        active = personality.core_name
        roster = self._build_core_roster(active)
        observers = [r["core"] for r in roster if r.get("role") == "observer"]
        llm_reply = self._kobold_chat(text=text, active_server=active_server, current_zone=current_zone)
        if llm_reply:
            reply = f"{llm_reply} [{self._persona_hint(active)} | KoboldCpp | Net: {active_server} | Zone: {current_zone}]"
        else:
            reply = self.dialogue.user_reply(
                active_core=active,
                observer_cores=observers,
                mood_label=mood["label"],
                text=text,
                trust=trust,
                bond=bond,
                intensity=intensity,
                activity=self.activity_state,
                facts=self.user_facts,
                topics=self.chat_topics,
            )
            reply = f"{reply} [{self._persona_hint(active)} | Net: {active_server} | Zone: {current_zone}]"
        self._remember_topic(self.dialogue.detect_intent(text))
        try:
            self.cognitive_memory.remember_exchange(text, reply, core=active)
        except Exception:
            pass
        self.chat_history.append({"role": "imp", "text": reply})
        del self.chat_history[:-120]
        self._log(f"Chat prompt sent: {text[:60]}", kind="event")
        self._save_state()
        try:
            self._consume()
        except Exception:
            pass
        return reply, True


    def _repo_status_reply(self) -> str:
        status = self.dialogue_repository.status()
        lines = [
            f"Dialogue Repository: {status.get('path', '')}",
            f"Source URL: {status.get('source_url', '') or 'local-only'}",
            f"Cores available: {status.get('core_count', 0)}",
            f"Last status: {status.get('last_status', '')}",
        ]
        cores = list(status.get("cores", []) or [])
        if cores:
            lines.append("Core Index: " + ", ".join(cores[:12]) + (" ..." if len(cores) > 12 else ""))
        return "\n".join(lines)

    def _handle_repo_command(self, text: str) -> str:
        raw = (text or "").strip()
        parts = raw.split(maxsplit=2)
        if len(parts) == 1:
            return self._repo_status_reply()

        action = (parts[1] or "").strip().lower()
        arg = parts[2].strip() if len(parts) > 2 else ""

        if action == "status":
            return self._repo_status_reply()
        if action == "reload":
            ok, message = self.dialogue_repository.reload()
            return message if ok else f"Repository reload failed: {message}"
        if action == "connect":
            ok, message = self.dialogue_repository.connect(arg)
            if ok:
                self.connectors.state.setdefault("dialogue_repo", {})["path"] = self.dialogue_repository.active_repo_path()
                self.connectors.state.setdefault("dialogue_repo", {})["source_url"] = self.dialogue_repository.config.get("source_url", "")
                self.connectors.state.setdefault("dialogue_repo", {})["status"] = "Connected"
                self.connectors.save()
            return message
        if action == "cores":
            cores = self.dialogue_repository.list_cores()
            return "Repository cores: " + (", ".join(cores) if cores else "none found.")
        if action == "core":
            core_name = arg.strip() or (self.active_core if hasattr(self, "active_core") else "Scientist")
            if core_name not in self.dialogue_repository.list_cores():
                return f"Core '{core_name}' not found in the active dialogue repository."
            return self.dialogue_repository.describe_core(core_name)
        if action == "ingested":
            rows = self.dialogue_repository.list_ingested_repositories()
            if not rows:
                return "No repositories have been assimilated into the local dialogue repository yet."
            lines = [f"Assimilated repositories ({len(rows)}):"]
            for row in rows[:20]:
                lines.append(f"- [{row.get('source','?')}] {row.get('name','unknown')} -> {', '.join(row.get('target_cores', [])[:4])}")
            return "\n".join(lines)
        if action == "auto":
            mode = (arg or "").strip().lower()
            if mode in {"on", "enable", "enabled"}:
                repo_msg = self.dialogue_repository.set_auto_ingest(True)
                auto_msg = self.autonomous_learning.set_auto_ingest(True)
                self._save_state()
                return f"{repo_msg} {auto_msg}"
            if mode in {"off", "disable", "disabled"}:
                repo_msg = self.dialogue_repository.set_auto_ingest(False)
                auto_msg = self.autonomous_learning.set_auto_ingest(False)
                self._save_state()
                return f"{repo_msg} {auto_msg}"
            return self._repo_status_reply()
        return "Repo commands: /repo status | /repo cores | /repo core <Name> | /repo connect <path-or-git-url> | /repo reload | /repo ingested | /repo auto <on|off>"



    def _current_core_name(self) -> str:
        try:
            core = getattr(self.personality_core, "active_core", "") or getattr(self.personality, "core", "")
            return core if core in CORE_REGISTRY else "Scientist"
        except Exception:
            return "Scientist"

    def get_current_voice_profile(self) -> dict:
        core_name = self._current_core_name()
        manifest = {}
        try:
            manifest = self.dialogue_repository.load_manifest(core_name)
        except Exception:
            manifest = {}
        profile = dict((manifest or {}).get("voice_profile", {}) or {})
        if not profile:
            profile = {
                "gender": "female",
                "style": "analytical",
                "rate": 182,
                "volume": 1.0,
            } if core_name == "Scientist" else {}
        if not profile:
            fallback = {
                "Guardian": {"gender": "male", "style": "firm", "rate": 178, "volume": 1.0},
                "Archivist": {"gender": "female", "style": "analytical", "rate": 180, "volume": 1.0},
                "Parasite": {"gender": "male", "style": "playful", "rate": 188, "volume": 1.0},
                "Oracle": {"gender": "female", "style": "smooth", "rate": 172, "volume": 1.0},
                "Revenant": {"gender": "male", "style": "firm", "rate": 170, "volume": 0.95},
                "Jester": {"gender": "male", "style": "playful", "rate": 198, "volume": 1.0},
                "Sage": {"gender": "male", "style": "warm", "rate": 176, "volume": 1.0},
                "Muse": {"gender": "female", "style": "smooth", "rate": 174, "volume": 1.0},
                "Rebel": {"gender": "male", "style": "firm", "rate": 186, "volume": 1.0},
                "Companion": {"gender": "female", "style": "warm", "rate": 180, "volume": 1.0},
                "Tactician": {"gender": "male", "style": "analytical", "rate": 176, "volume": 1.0},
                "Siren": {"gender": "female", "style": "sultry", "rate": 165, "volume": 1.0},
                "Scientist": {"gender": "female", "style": "sultry", "rate": 174, "volume": 1.0},
                "Merchant": {"gender": "male", "style": "warm", "rate": 184, "volume": 1.0},
                "Engineer": {"gender": "male", "style": "analytical", "rate": 178, "volume": 1.0},
                "Watcher": {"gender": "female", "style": "smooth", "rate": 172, "volume": 1.0},
                "Dreamer": {"gender": "female", "style": "smooth", "rate": 170, "volume": 1.0},
            }.get(core_name, {"gender": "", "style": "analytical", "rate": 182, "volume": 1.0})
        profile["core"] = core_name
        return profile

    def _handle_scan_command(self, text: str) -> str:
        raw = (text or "").strip()
        parts = raw.split(maxsplit=2)
        if len(parts) < 3:
            return "Scan commands: /scan github <query> | /scan huggingface <query> | /scan all <query>"
        source = (parts[1] or "").strip().lower()
        query = (parts[2] or "").strip()
        ok, message = self.repo_intelligence.scan(source, query, limit=8)
        return message if ok else f"Scan failed: {message}"

    def _handle_repos_command(self, text: str) -> str:
        raw = (text or "").strip()
        parts = raw.split(maxsplit=2)
        if len(parts) == 1:
            rows = self.repo_intelligence.list_entries()
            return f"Indexed repositories: {len(rows)}. Commands: /repos list [source] | /repos show <name> | /repos learn <name> | /repos ingest <name> | /repos ingest-top [n] | /repos imported | /repos clear"
        action = (parts[1] or "").strip().lower()
        arg = (parts[2] or "").strip() if len(parts) > 2 else ""
        if action == "list":
            rows = self.repo_intelligence.list_entries(arg)
            if not rows:
                return "No repositories indexed yet. Run /scan github <query> or /scan huggingface <query> first."
            lines = [f"Indexed repositories ({len(rows)}):"]
            for row in rows[:20]:
                lines.append(f"- [{row.get('source','?')}] {row.get('name','unknown')} — {row.get('summary','')[:90]}")
            return "\n".join(lines)
        if action in {"show", "repo"}:
            row = self.repo_intelligence.show_entry(arg)
            if not row:
                return f"No indexed repository matched '{arg}'."
            return self.repo_intelligence.describe_entry(row)
        if action == "learn":
            ok, message = self.repo_intelligence.learn_entry(arg)
            if ok and self.dialogue_repository.config.get("auto_ingest_enabled", True):
                row = self.repo_intelligence.show_entry(arg)
                if row:
                    self.dialogue_repository.ingest_repository(row)
            self._save_state()
            return message if ok else f"Learn failed: {message}"
        if action == "ingest":
            row = self.repo_intelligence.show_entry(arg)
            if not row:
                return f"No indexed repository matched '{arg}'."
            ok, message = self.dialogue_repository.ingest_repository(row)
            if ok:
                self.cognitive_memory.remember_fact(f"Assimilated repository {row.get('name', 'unknown')}.")
                self._save_state()
            return message if ok else f"Ingest failed: {message}"
        if action == "ingest-top":
            try:
                count = max(1, min(12, int(arg or "3")))
            except Exception:
                count = 3
            imported, message = self.dialogue_repository.auto_ingest_repositories(self.repo_intelligence.list_entries(), limit=count)
            if imported:
                self.cognitive_memory.remember_fact(f"Auto-assimilated {imported} indexed repositories.")
                self._save_state()
            return message
        if action == "imported":
            rows = self.dialogue_repository.list_ingested_repositories()
            if not rows:
                return "No repositories have been assimilated yet."
            lines = [f"Assimilated repositories ({len(rows)}):"]
            for row in rows[:20]:
                lines.append(f"- [{row.get('source','?')}] {row.get('name','unknown')} -> {', '.join(row.get('target_cores', [])[:4])}")
            return "\n".join(lines)
        if action == "clear":
            return self.repo_intelligence.clear()
        return "Repo intelligence commands: /repos list [source] | /repos show <name> | /repos learn <name> | /repos ingest <name> | /repos ingest-top [n] | /repos imported | /repos clear"


    def _handle_plugins_command(self, text: str) -> str:
        raw = (text or "").strip()
        parts = raw.split(maxsplit=2)
        if len(parts) == 1:
            rows = self.plugins.list_plugins()
            return f"Plugins loaded: {len(rows)}. Commands: /plugins list | /plugins enable <name> | /plugins disable <name> | /plugins run <name> | /plugins reload"
        action = (parts[1] or "").strip().lower()
        arg = (parts[2] or "").strip() if len(parts) > 2 else ""
        if action == "list":
            rows = self.plugins.list_plugins()
            if not rows:
                return "No plugins loaded."
            return "\n".join([f"Plugins ({len(rows)}):"] + [f"- {row.get('name')} [{'on' if row.get('enabled', True) else 'off'}] — {row.get('description','')}" for row in rows])
        if action == "reload":
            ok, message = self.plugins.reload()
            return message if ok else f"Plugin reload failed: {message}"
        if action == "enable":
            ok, message = self.plugins.set_enabled(arg, True)
            return message
        if action == "disable":
            ok, message = self.plugins.set_enabled(arg, False)
            return message
        if action == "run":
            ok, message = self.plugins.run_plugin(arg, self.repo_intelligence.list_entries())
            return message if ok else f"Plugin run failed: {message}"
        return "Plugin commands: /plugins list | /plugins enable <name> | /plugins disable <name> | /plugins run <name> | /plugins reload"

    def _handle_dialogue_command(self, text: str) -> str:
        raw = (text or "").strip()
        parts = raw.split(maxsplit=2)
        if len(parts) == 1:
            return "Dialogue commands: /dialogue evolve <Core> | /dialogue status"
        action = (parts[1] or "").strip().lower()
        arg = (parts[2] or "").strip() if len(parts) > 2 else ""
        if action == "status":
            return self.dialogue_evolution.status_text()
        if action == "evolve":
            core_name = arg or self._current_core_name()
            rows = self.repo_intelligence.list_entries()[:4]
            ok, message = self.dialogue_evolution.evolve_core(core_name, rows)
            return message if ok else f"Dialogue evolve failed: {message}"
        return "Dialogue commands: /dialogue evolve <Core> | /dialogue status"

    def _handle_auto_command(self, text: str) -> str:
        raw = (text or "").strip()
        parts = raw.split(maxsplit=3)
        if len(parts) == 1:
            return self.autonomous_learning.status_text()
        action = (parts[1] or "").strip().lower()
        if action == "status":
            return self.autonomous_learning.status_text()
        if action == "on":
            self.autonomous_learning.configure(enabled=True)
            self._save_state()
            return self.autonomous_learning.status_text()
        if action == "off":
            self.autonomous_learning.configure(enabled=False)
            self._save_state()
            return self.autonomous_learning.status_text()
        if action == "run":
            ok, message = self.autonomous_learning.tick(
                self.repo_intelligence,
                self.dialogue_evolution,
                self._current_core_name(),
                self.dialogue_repository,
                self.cognitive_memory,
            )
            if ok:
                self._save_state()
            return message if ok else f"Auto run: {message}"
        if action == "watch":
            if len(parts) < 4:
                return "Usage: /auto watch <github|huggingface> <query>"
            self._save_state()
            return self.autonomous_learning.add_watch(parts[2], parts[3])
        if action == "ingest":
            mode = (parts[2] or "").strip().lower() if len(parts) > 2 else "status"
            if mode in {"on", "enable", "enabled"}:
                repo_msg = self.dialogue_repository.set_auto_ingest(True)
                auto_msg = self.autonomous_learning.set_auto_ingest(True)
                self._save_state()
                return f"{repo_msg} {auto_msg}"
            if mode in {"off", "disable", "disabled"}:
                repo_msg = self.dialogue_repository.set_auto_ingest(False)
                auto_msg = self.autonomous_learning.set_auto_ingest(False)
                self._save_state()
                return f"{repo_msg} {auto_msg}"
            return self.autonomous_learning.status_text()
        return "Auto commands: /auto status | /auto on | /auto off | /auto watch <source> <query> | /auto run | /auto ingest <on|off>"


def _llm_settings(self):
    return self.connectors.state.get("llm", {}) or {}

def _llm_enabled(self) -> bool:
    cfg = self._llm_settings()
    return bool(cfg.get("enabled")) and (cfg.get("provider") or "koboldcpp").strip().lower() == "koboldcpp"

def _resolve_llm_profile(self, model_name: str = ""):
    cfg = self._llm_settings()
    return profile_details(
        model_name=model_name or cfg.get("model", ""),
        model_repo=cfg.get("model_repo", ""),
        explicit_profile=cfg.get("model_profile", "auto"),
    )

def _refresh_llm_client(self):
    cfg = self._llm_settings()
    self.llm_client = KoboldCppClient(
        base_url=cfg.get("base_url", "http://127.0.0.1:5001"),
        api_key=cfg.get("api_key", ""),
        timeout=30.0,
    )

def _apply_apriel_preset(self):
    cfg = self._llm_settings()
    cfg["enabled"] = True
    cfg["provider"] = "koboldcpp"
    cfg["model_profile"] = APRIEL_PROFILE_ID
    cfg["model_repo"] = APRIEL_REPO_ID
    cfg["temperature"] = 0.6
    cfg["show_reasoning"] = False
    cfg["compatibility_notes"] = (
        "Apriel preset enabled. Recommended for KoboldCpp with the model's default chat template "
        "and, when needed, a chat completions adapter such as AutoGuess.json."
    )
    self.connectors.save()
    return (
        "Apriel compatibility preset enabled. "
        "Temperature set to 0.6, reasoning hidden by default, and repo metadata stored."
    )

def _kobold_status_reply(self):
    self._refresh_llm_client()
    health = self.llm_client.health()
    cfg = self._llm_settings()
    models = list(health.get("models", []) or [])
    cfg["last_model_list"] = models
    cfg["last_health"] = "Online" if health.get("ok") else (health.get("raw", {}) or {}).get("error", "Offline")
    cfg["status"] = "Online" if health.get("ok") else "Connection Failed"
    if not cfg.get("compatibility_notes"):
        cfg["compatibility_notes"] = self._resolve_llm_profile(cfg.get("model", "")).get("notes", "")
    self.connectors.save()
    status = cfg.get("last_health", "Unknown")
    model = cfg.get("model", "") or (models[0] if models else "auto")
    details = self._resolve_llm_profile(model)
    return (
        f"KoboldCpp status: {status}. "
        f"Base URL: {self.llm_client.base_url}. "
        f"Model: {model}. "
        f"Profile: {details.get('label', 'Generic')}. "
        f"Reasoning visible: {'yes' if cfg.get('show_reasoning') else 'no'}. "
        f"Detected models: {', '.join(models[:6]) if models else 'none reported'}."
    )

def _kobold_chat(self, text: str, active_server: str, current_zone: str):
    if not self._llm_enabled():
        return None
    self._refresh_llm_client()
    cfg = self._llm_settings()
    model = self.llm_client.choose_model(cfg.get("model", ""))
    details = self._resolve_llm_profile(model)
    context_title = (self.activity_state or {}).get("title", "")
    context_category = (self.activity_state or {}).get("category", "idle")
    active_core = getattr(self.personality_core, "active_core", None)
    if hasattr(active_core, "core_name"):
        active_core_name = active_core.core_name
    elif isinstance(active_core, str):
        active_core_name = active_core
    else:
        active_core_name = "Scientist"

    system_text = (
        "You are I.M.P-Node, a retro-futuristic desktop companion. "
        "Stay concise, in-character, and helpful. "
        f"Active core: {active_core_name}. "
        f"Active server: {active_server}. Current zone: {current_zone}. "
        f"Foreground context: {context_category} / {context_title or 'none'}."
    )
    if details.get("id") == APRIEL_PROFILE_ID:
        system_text += (
            " Use the Apriel reasoning format if your template requires it, but ensure the user-facing "
            "answer is clean and concise after the final-response marker."
        )

    messages = [
        {"role": "system", "content": system_text},
        {"role": "user", "content": text},
    ]
    temperature = float(cfg.get("temperature", details.get("recommended_temperature", 0.8)))
    ok, payload = self.llm_client.chat(
        model=model,
        messages=messages,
        temperature=temperature,
        max_tokens=220,
        stop=["<|end|>"] if details.get("id") == APRIEL_PROFILE_ID else None,
    )
    if not ok:
        cfg["status"] = "Connection Failed"
        cfg["last_health"] = (payload or {}).get("error", "chat request failed")
        self.connectors.save()
        self._log(f"KoboldCpp chat failed: {cfg['last_health']}", kind="error")
        return None
    raw_reply = KoboldCppClient.extract_text(payload).strip()
    reply = sanitize_reply(
        raw_reply,
        model_name=model,
        model_repo=cfg.get("model_repo", ""),
        explicit_profile=cfg.get("model_profile", "auto"),
        show_reasoning=bool(cfg.get("show_reasoning", False)),
    )
    if not reply:
        cfg["status"] = "Online"
        cfg["last_health"] = "Empty reply"
        self.connectors.save()
        self._log("KoboldCpp chat returned empty content.", kind="error")
        return None
    cfg["status"] = "Online"
    cfg["last_health"] = "Chat OK"
    cfg["compatibility_notes"] = details.get("notes", "")
    if not cfg.get("model"):
        cfg["model"] = model
    self.connectors.save()
    return reply

def _handle_kobold_command(self, text: str):
    cmd = (text or "").strip()
    lower = cmd.lower()
    cfg = self._llm_settings()
    if lower in {"/kobold", "/kobold status", "/kobold test"}:
        return self._kobold_status_reply()
    if lower in {"/kobold preset apriel", "/kobold profile apriel", "/kobold apriel"}:
        return self._apply_apriel_preset()
    if lower in {"/kobold profile auto", "/kobold preset auto"}:
        cfg["model_profile"] = "auto"
        cfg["compatibility_notes"] = "Automatic profile detection enabled."
        self.connectors.save()
        return "KoboldCpp profile detection set to auto."
    if lower == "/kobold thoughts on":
        cfg["show_reasoning"] = True
        self.connectors.save()
        return "KoboldCpp reasoning visibility enabled."
    if lower == "/kobold thoughts off":
        cfg["show_reasoning"] = False
        self.connectors.save()
        return "KoboldCpp reasoning visibility disabled."
    if lower.startswith("/kobold temp "):
        value = cmd[len("/kobold temp "):].strip()
        try:
            temp = float(value)
        except Exception:
            return "Usage: /kobold temp 0.6"
        cfg["temperature"] = max(0.0, min(2.0, temp))
        self.connectors.save()
        return f"KoboldCpp temperature set to {cfg['temperature']:.2f}."
    if lower.startswith("/kobold url "):
        value = cmd[len("/kobold url "):].strip()
        if value:
            cfg["base_url"] = value
            cfg["enabled"] = True
            cfg["provider"] = "koboldcpp"
            self._refresh_llm_client()
            self.connectors.save()
            return f"KoboldCpp base URL set to {self.llm_client.base_url}."
        return "Usage: /kobold url http://127.0.0.1:5001"
    if lower.startswith("/kobold model "):
        value = cmd[len("/kobold model "):].strip()
        cfg["model"] = value
        cfg["enabled"] = True
        cfg["provider"] = "koboldcpp"
        details = self._resolve_llm_profile(value)
        cfg["compatibility_notes"] = details.get("notes", "")
        self.connectors.save()
        return f"KoboldCpp model set to {value or 'auto'}."
    if lower == "/kobold on":
        cfg["enabled"] = True
        cfg["provider"] = "koboldcpp"
        cfg["status"] = "Configured"
        self.connectors.save()
        return "KoboldCpp routing enabled."
    if lower == "/kobold off":
        cfg["enabled"] = False
        cfg["status"] = "Disconnected"
        self.connectors.save()
        return "KoboldCpp routing disabled."
    if lower == "/kobold models":
        self._refresh_llm_client()
        models = self.llm_client.list_models()
        cfg["last_model_list"] = models
        cfg["status"] = "Online" if models else cfg.get("status", "Configured")
        self.connectors.save()
        return "KoboldCpp models: " + (", ".join(models[:12]) if models else "none reported by server.")
    return ""

    def send_chat(self, text: str):
        text = (text or "").strip()
        if not text:
            return "", False

        lower = text.lower()
        netmap = self._build_netmap_state()
        active_server = netmap.get("active_server", "unknown-net")
        active_area = netmap.get("active_area", "unknown-area")
        active_mission = dict(netmap.get("active_mission", {}) or {})
        current_zone = netmap.get("current_zone", "relay_gate")
        condition = dict(netmap.get("server_condition", {}) or {})
        faction = dict(netmap.get("server_faction", {}) or {})
        global_event = dict(netmap.get("global_event", {}) or {})
        rival = dict(netmap.get("rival_node", {}) or {})

        if lower.startswith("/kobold"):
            reply = self._handle_kobold_command(text)
            if reply:
                self.chat_history.append({"role": "user", "text": text})
                self.chat_history.append({"role": "imp", "text": reply})
                del self.chat_history[:-120]
                self._save_state()
                return reply, True

        if lower.startswith("/repo"):
            reply = self._handle_repo_command(text)
            if reply:
                self.chat_history.append({"role": "user", "text": text})
                self.chat_history.append({"role": "imp", "text": reply})
                del self.chat_history[:-120]
                self._save_state()
                return reply, True

        if lower.startswith("/scan"):
            reply = self._handle_scan_command(text)
            if reply:
                self.chat_history.append({"role": "user", "text": text})
                self.chat_history.append({"role": "imp", "text": reply})
                del self.chat_history[:-120]
                self._save_state()
                return reply, True

        if lower.startswith("/repos"):
            reply = self._handle_repos_command(text)
            if reply:
                self.chat_history.append({"role": "user", "text": text})
                self.chat_history.append({"role": "imp", "text": reply})
                del self.chat_history[:-120]
                self._save_state()
                return reply, True

        # local knowledge / dictionary mode
        know = self.knowledge.answer(text)
        if know:
            self.reward_state["knowledge_answers"] = int(self.reward_state.get("knowledge_answers", 0)) + 1
            reply = f"{know} [Source: local node knowledge pack]"
            self.chat_history.append({"role": "user", "text": text})
            self.chat_history.append({"role": "imp", "text": reply})
            del self.chat_history[:-120]
            self._save_state()
            return reply, True

        if any(key in lower for key in ("what can you do", "help", "commands")):
            reply = "I can chat, explain local knowledge terms, summarize browser context, track server states, factions, global events, mission rewards, and respond to /wiki <topic>, /define <term>, /repo <topic>, and /kobold status|models|on|off|url|model|profile apriel|profile auto|thoughts on|thoughts off|temp. When KoboldCpp routing is enabled, freeform chat can be sent to your local KoboldCpp server."
            self.chat_history.append({"role": "user", "text": text})
            self.chat_history.append({"role": "imp", "text": reply})
            del self.chat_history[:-120]
            self._save_state()
            return reply, True

        if any(key in lower for key in ("what am i looking at", "summarize this page", "what page is this", "current page")):
            reply = self._browser_context_summary()
            self.chat_history.append({"role": "user", "text": text})
            self.chat_history.append({"role": "imp", "text": reply})
            del self.chat_history[:-120]
            self._save_state()
            return reply, True

        if any(key in lower for key in ("what server", "which server", "current server", "where are we")):
            reply = f"We are connected to {active_server}. Current zone is {current_zone}, active area is {active_area}, and server state is {condition.get('title', 'Stable Cycle')}."
            self.chat_history.append({"role": "user", "text": text})
            self.chat_history.append({"role": "imp", "text": reply})
            del self.chat_history[:-120]
            self._save_state()
            return reply, True

        if any(key in lower for key in ("global event", "what is happening globally", "world state")):
            reply = f"Global event: {global_event.get('title', 'Quiet Span')} — {global_event.get('effect', '')}."
            self.chat_history.append({"role": "user", "text": text})
            self.chat_history.append({"role": "imp", "text": reply})
            del self.chat_history[:-120]
            self._save_state()
            return reply, True

        if any(key in lower for key in ("faction", "who controls this net", "dominant faction")):
            reply = f"Dominant faction on this net is {faction.get('dominant', 'Unknown')}. Doctrine: {faction.get('doctrine', 'No doctrine loaded')}."
            self.chat_history.append({"role": "user", "text": text})
            self.chat_history.append({"role": "imp", "text": reply})
            del self.chat_history[:-120]
            self._save_state()
            return reply, True

        if any(key in lower for key in ("who is watching us", "rival", "enemy node")):
            reply = f"Rival node presence: {rival.get('name', 'Unknown')} — intent: {rival.get('intent', 'unknown')}."
            self.chat_history.append({"role": "user", "text": text})
            self.chat_history.append({"role": "imp", "text": reply})
            del self.chat_history[:-120]
            self._save_state()
            return reply, True

        if any(key in lower for key in ("mission status", "what mission", "active mission")):
            if active_mission:
                rem = max(0, int(active_mission.get('ends_at', 0) - time.time()))
                reply = f"Active mission: {active_mission.get('title', 'Unknown')} on {active_mission.get('server_code', active_server)}. Route {active_mission.get('route_name', active_area)}. Time remaining {rem // 60:02d}:{rem % 60:02d}."
            else:
                reply = f"No active mission right now. Connected net is {active_server}, and the board currently favors {current_zone} routes."
            self.chat_history.append({"role": "user", "text": text})
            self.chat_history.append({"role": "imp", "text": reply})
            del self.chat_history[:-120]
            self._save_state()
            return reply, True

        if any(key in lower for key in ("last rewards", "what did i get", "mission rewards")):
            rewards = list(self.reward_state.get("last_rewards", []) or [])
            reply = "Recent rewards: " + (" | ".join(rewards) if rewards else "No mission rewards recorded yet.")
            self.chat_history.append({"role": "user", "text": text})
            self.chat_history.append({"role": "imp", "text": reply})
            del self.chat_history[:-120]
            self._save_state()
            return reply, True

        if any(key in lower for key in ("routes", "map", "world map", "where can we go")):
            route_names = [r.get("name", "route") for r in netmap.get("routes", [])[:5]]
            reply = "Current route scan: " + "; ".join(route_names) + "."
            self.chat_history.append({"role": "user", "text": text})
            self.chat_history.append({"role": "imp", "text": reply})
            del self.chat_history[:-120]
            self._save_state()
            return reply, True

        scaffold = self._chat_scaffold_reply(text)
        if scaffold:
            self._last_user_chat_time = time.time()
            self.chat_history.append({"role": "user", "text": text})
            self.chat_history.append({"role": "imp", "text": scaffold})
            del self.chat_history[:-120]
            self._save_state()
            return scaffold, True

        self._last_user_chat_time = time.time()
        self.chat_history.append({"role": "user", "text": text})
        del self.chat_history[:-120]
        self._capture_user_memory(text)

        if any(x in lower for x in ("thank", "love", "appreciate", "good job", "proud")):
            self._bump_metric("kindness", 1)
        if any(x in lower for x in ("chaos", "break it", "hack", "glitch", "fight")):
            self._bump_metric("chaos", 1)
        if any(x in lower for x in ("joke", "funny", "laugh")):
            self._bump_metric("jokes_requested", 1)
        if time.localtime().tm_hour >= 23 or time.localtime().tm_hour < 5:
            self._bump_metric("late_night_actions", 1)

        try:
            self.hive.apply_signal("chat", user_input=text)
        except Exception as exc:
            self._log(f"Chat routing warning: {exc}", kind="error")

        trust = float(getattr(self.hive.relationship, "trust_index", 0.0))
        bond = float(getattr(self.hive.relationship, "bond_meter", 0.0))
        intensity = float(getattr(self.hive.relationship, "relationship_intensity", getattr(self.hive.relationship, "intensity", 0.0)))
        personality = self.personality_core.update_from_signal("chat", text=text, trust=trust, bond=bond, intensity=intensity)
        mood = self.mood_engine.update_from_signal("chat", text=text, trust=trust, bond=bond, intensity=intensity)
        self._refresh_core_unlocks()
        active = personality.core_name
        roster = self._build_core_roster(active)
        observers = [r["core"] for r in roster if r.get("role") == "observer"]
        llm_reply = self._kobold_chat(text=text, active_server=active_server, current_zone=current_zone)
        if llm_reply:
            reply = f"{llm_reply} [{self._persona_hint(active)} | KoboldCpp | Net: {active_server} | Zone: {current_zone}]"
        else:
            reply = self.dialogue.user_reply(
                active_core=active,
                observer_cores=observers,
                mood_label=mood["label"],
                text=text,
                trust=trust,
                bond=bond,
                intensity=intensity,
                activity=self.activity_state,
                facts=self.user_facts,
                topics=self.chat_topics,
            )
            reply = f"{reply} [{self._persona_hint(active)} | Net: {active_server} | Zone: {current_zone}]"
        self._remember_topic(self.dialogue.detect_intent(text))
        self.chat_history.append({"role": "imp", "text": reply})
        del self.chat_history[:-120]
        self._log(f"Chat prompt sent: {text[:60]}", kind="event")
        self._save_state()
        try:
            self._consume()
        except Exception:
            pass
        return reply, True

    def list_save_slots(self):
        return self.saves.list_slots()

    def select_save_slot(self, slot_num: int):
        try:
            self.saves.select_slot(slot_num)
            self._load_state()
            self._consume()
            return True
        except Exception:
            return False

    def save_current_slot(self):
        return self._save_state()

    def reset_selected_slot(self, slot_num: int):
        return self.saves.reset_slot(slot_num)

    def get_asset_manifest(self):
        return self.assets.summary()

    def reload_asset_manifest(self):
        self._log("Asset manifest reloaded.", kind="event")
        return self.assets.summary()

    def open_asset_folder(self, kind: str):
        kind = (kind or "").strip().lower()
        if kind == "ui":
            return self.assets.ui_dir
        return self.assets.assets_dir

    def get_core_library(self):
        return self.personality.library()

    def set_active_pet(self, name: str):
        ok = self.pet.set_active_pet(name)
        self._log(f"Active pet set to {name}" if ok else f"Failed to set active pet {name}", kind="event" if ok else "error")
        if ok:
            self._save_state()
        return ok

    def get_social_payload(self):
        return self._build_social_payload()

    def get_pet_payload(self):
        return self.pet.payload()

    def save_connector_scaffold(self, payload: dict):
        try:
            self.connectors.state["discord"]["bot_token"] = (payload.get("discord_token_value") or "").strip()
            self.connectors.state["stream"]["channel_url"] = (payload.get("stream_url") or "").strip()
            self.connectors.state["browser"]["extension_id"] = (payload.get("browser_ingest") or "off").strip()
            self.connectors.state["browser"]["bridge_host"] = (payload.get("bridge_host") or "127.0.0.1").strip()
            try:
                self.connectors.state["browser"]["bridge_port"] = int(payload.get("bridge_port") or 48765)
            except Exception:
                self.connectors.state["browser"]["bridge_port"] = 48765
            self.connectors.state["openai"]["project"] = (payload.get("stt_mode") or "off").strip()
            self.connectors.state["github"]["org"] = (payload.get("github_org") or "").strip()
            self.connectors.state["github"]["repo"] = (payload.get("github_repo") or "").strip()
            self.connectors.state["openai"]["api_key"] = (payload.get("openai_api_key") or "").strip()

            repo_cfg = self.connectors.state.setdefault("dialogue_repo", {})
            repo_cfg["path"] = (payload.get("dialogue_repo_path") or repo_cfg.get("path") or os.path.join(self.root_dir, "core_dialogue_repository")).strip()
            repo_cfg["source_url"] = (payload.get("dialogue_repo_source") or repo_cfg.get("source_url") or "").strip()
            repo_cfg["enabled"] = True
            repo_cfg["status"] = "Connected" if repo_cfg.get("path") else "Local Repository Ready"

            voice_cfg = self.connectors.state.setdefault("voice", {})
            voice_cfg["tts_enabled"] = bool(payload.get("tts_enabled", voice_cfg.get("tts_enabled", False)))
            voice_cfg["tts_voice"] = (payload.get("tts_voice") or voice_cfg.get("tts_voice") or "").strip()
            try:
                voice_cfg["tts_rate"] = int(payload.get("tts_rate") or voice_cfg.get("tts_rate") or 185)
            except Exception:
                voice_cfg["tts_rate"] = 185
            try:
                voice_cfg["tts_volume"] = float(payload.get("tts_volume") or voice_cfg.get("tts_volume") or 1.0)
            except Exception:
                voice_cfg["tts_volume"] = 1.0
            voice_cfg["stt_mode"] = (payload.get("stt_mode") or voice_cfg.get("stt_mode") or "off").strip() or "off"
            voice_cfg["stt_model_path"] = (payload.get("stt_model_path") or voice_cfg.get("stt_model_path") or "").strip()
            voice_cfg["status"] = "Voice controls available."

            llm_cfg = self.connectors.state.setdefault("llm", {})
            llm_cfg["provider"] = (payload.get("llm_provider") or llm_cfg.get("provider") or "koboldcpp").strip() or "koboldcpp"
            native_cfg = self.connectors.state.setdefault("native_gguf", {})
            native_cfg["models_root"] = (payload.get("gguf_models_root") or native_cfg.get("models_root") or os.path.join(self.root_dir, "models")).strip()
            native_cfg["selected_model"] = (payload.get("gguf_selected_model") or native_cfg.get("selected_model") or "").strip()
            native_cfg["enabled"] = llm_cfg["provider"].strip().lower() == "native_gguf" and bool(native_cfg["selected_model"])
            llm_cfg["base_url"] = (payload.get("llm_base_url") or llm_cfg.get("base_url") or "http://127.0.0.1:5001").strip()
            llm_cfg["model"] = (payload.get("llm_model") or llm_cfg.get("model") or "").strip()
            llm_cfg["api_key"] = (payload.get("llm_api_key") or llm_cfg.get("api_key") or "").strip()

            self.connectors.state["discord"]["enabled"] = bool(self.connectors.state["discord"]["bot_token"])
            self.connectors.state["discord"]["status"] = "Configured" if self.connectors.state["discord"]["enabled"] else "Disconnected"
            self.connectors.state["stream"]["enabled"] = bool(self.connectors.state["stream"]["channel_url"])
            self.connectors.state["stream"]["status"] = "Configured" if self.connectors.state["stream"]["enabled"] else "Disconnected"

            browser_mode = self.connectors.state["browser"]["extension_id"]
            self.connectors.state["browser"]["enabled"] = browser_mode != "off"
            self.connectors.state["browser"]["status"] = "Extension Bridge" if browser_mode == "watch" else "Manual Mode" if browser_mode == "manual" else "Disconnected"

            self.connectors.state["github"]["enabled"] = bool(self.connectors.state["github"]["org"] or self.connectors.state["github"]["repo"])
            self.connectors.state["github"]["status"] = "Repo Watch Ready" if self.connectors.state["github"]["enabled"] else "Disconnected"

            self.connectors.state["openai"]["enabled"] = bool(self.connectors.state["openai"]["project"] != "off" or self.connectors.state["openai"]["api_key"])
            self.connectors.state["openai"]["status"] = "API Ready" if self.connectors.state["openai"]["enabled"] else "Disconnected"

            llm_cfg["enabled"] = bool(llm_cfg.get("base_url"))
            llm_cfg["status"] = "Configured" if llm_cfg["enabled"] else "Disconnected"
            self._refresh_llm_client()

            try:
                target_repo = repo_cfg.get("path") or self.dialogue_repository.active_repo_path()
                self.dialogue_repository.connect(target_repo)
            except Exception:
                pass

            self.browser_bridge.host = self.connectors.state["browser"]["bridge_host"]
            self.browser_bridge.port = int(self.connectors.state["browser"]["bridge_port"])
            if self.connectors.state["browser"]["enabled"]:
                self.browser_bridge.start()
            else:
                self.browser_bridge.stop()

            self.connectors.save()
            self._save_state()
            self._log("Connector scaffold saved to connector_settings.json", kind="event")
            return True, self.connectors.state
        except Exception as exc:
            self._log(f"Connector scaffold save failed: {exc}", kind="error")
            return False, {}

    def load_connector_scaffold(self):
        try:
            self.connectors.load()
            payload = {
                "discord_token_value": self.connectors.state["discord"].get("bot_token", ""),
                "stream_url": self.connectors.state["stream"].get("channel_url", ""),
                "browser_ingest": self.connectors.state["browser"].get("extension_id", "off") or "off",
                "stt_mode": self.connectors.state["openai"].get("project", "off") or "off",
                "github_org": self.connectors.state["github"].get("org", ""),
                "github_repo": self.connectors.state["github"].get("repo", ""),
                "openai_api_key": self.connectors.state["openai"].get("api_key", ""),
                "dialogue_repo_path": self.connectors.state.get("dialogue_repo", {}).get("path", os.path.join(self.root_dir, "core_dialogue_repository")),
                "dialogue_repo_source": self.connectors.state.get("dialogue_repo", {}).get("source_url", ""),
                "tts_enabled": self.connectors.state.get("voice", {}).get("tts_enabled", False),
                "tts_voice": self.connectors.state.get("voice", {}).get("tts_voice", ""),
                "tts_rate": self.connectors.state.get("voice", {}).get("tts_rate", 185),
                "tts_volume": self.connectors.state.get("voice", {}).get("tts_volume", 1.0),
                "stt_model_path": self.connectors.state.get("voice", {}).get("stt_model_path", ""),
                "llm_provider": self.connectors.state.get("llm", {}).get("provider", "koboldcpp"),
                "llm_base_url": self.connectors.state.get("llm", {}).get("base_url", "http://127.0.0.1:5001"),
                "llm_model": self.connectors.state.get("llm", {}).get("model", ""),
                "llm_api_key": self.connectors.state.get("llm", {}).get("api_key", ""),
                "gguf_models_root": self.connectors.state.get("native_gguf", {}).get("models_root", os.path.join(self.root_dir, "models")),
                "gguf_selected_model": self.connectors.state.get("native_gguf", {}).get("selected_model", ""),
            }
            self._log("Connector scaffold loaded from connector_settings.json", kind="event")
            return True, payload
        except Exception as exc:
            self._log(f"Connector scaffold load failed: {exc}", kind="error")
            return False, {}

    def simulate_connector_event(self, kind: str):
        kind = (kind or "").strip().lower()
        prompts = {
            "discord": "A Discord user pinged the node in a cyberpunk dev server. Give a short in-character response.",
            "browser": "A browser feed delivered an article about synthetic corporations and packet familiars. Summarize what stands out.",
            "voice": "Voice input says: help me decide what to build next for the node.",
            "github": "A repository changed: summarize what kind of signal a node should extract from a repo update.",
        }
        labels = {
            "discord": "Simulated Discord mention received from #lab-chat.",
            "browser": "Simulated browser feed captured from a neural market article.",
            "voice": "Simulated speech-to-text input captured from microphone stub.",
            "github": "Simulated repository update captured from local repo scaffold.",
        }
        if kind not in prompts:
            self._log(f"Unknown connector simulation: {kind}", kind="error")
            return False
        self._log(labels[kind], kind="event")
        try:
            self.send_chat(prompts[kind])
        except Exception as exc:
            self._log(f"Connector simulation chat failed: {exc}", kind="error")
            return False
        return True

    def get_connector_summary(self):
        try:
            return self.connectors.summary()
        except Exception:
            return {}

    def get_log_payload(self):
        return {
            "system": list(self.system_log[-300:]),
            "events": list(self.event_log[-300:]),
            "errors": list(self.error_log[-300:]),
        }

    def rotate_market_watchlist(self):
        ok = self.market.rotate_watchlist()
        self._log("Market watchlist rotated.", kind="event")
        if ok:
            self._save_state()
        return ok


# ---------- Phase 37.1 stabilization monkey patches ----------
# These methods are bound explicitly to IMPNodeEngine because several Phase 37
# repository / connector helpers were emitted outside the class body.

def _impnode_reload_asset_manifest(self):
    try:
        self._log("Asset manifest reloaded.", kind="event")
    except Exception:
        pass
    try:
        return self.assets.summary()
    except Exception:
        return {}

def _impnode_select_save_slot(self, slot_num: int):
    try:
        self.saves.select_slot(slot_num)
        try:
            self._load_state()
        except Exception:
            pass
        try:
            self._consume()
        except Exception:
            pass
        return True
    except Exception:
        return False

def _impnode_save_current_slot(self):
    try:
        return bool(self._save_state())
    except Exception:
        return False

def _impnode_reset_selected_slot(self, slot_num: int):
    try:
        return bool(self.saves.reset_slot(slot_num))
    except Exception:
        return False

def _impnode_rotate_market_watchlist(self):
    try:
        ok = bool(self.market.rotate_watchlist())
        try:
            self._log("Market watchlist rotated.", kind="event")
        except Exception:
            pass
        if ok:
            try:
                self._save_state()
            except Exception:
                pass
        return ok
    except Exception:
        return False

def _impnode_archive_current_encounter(self):
    evt = getattr(self, "last_encounter", None)
    if not isinstance(evt, dict) or not evt:
        return False
    try:
        self.codex.record_encounter(evt, phase="manual_archive")
    except Exception:
        try:
            self.codex.record_entry("Encounter Archive", evt.get("title", "Archived encounter"), evt.get("text", ""))
        except Exception:
            return False
    try:
        self._log(f"Encounter archived: {evt.get('title', 'Unknown encounter')}", kind="event")
    except Exception:
        pass
    try:
        self._save_state()
    except Exception:
        pass
    return True

def _impnode_save_connector_scaffold(self, payload: dict):
    payload = payload or {}
    try:
        state = self.connectors.state

        discord = state.setdefault("discord", {})
        stream = state.setdefault("stream", {})
        browser = state.setdefault("browser", {})
        github = state.setdefault("github", {})
        openai_cfg = state.setdefault("openai", {})
        repo_cfg = state.setdefault("dialogue_repo", {})
        voice_cfg = state.setdefault("voice", {})
        llm_cfg = state.setdefault("llm", {})

        discord["bot_token"] = (payload.get("discord_token_value") or discord.get("bot_token") or "").strip()
        discord["enabled"] = bool(discord["bot_token"])
        discord["status"] = "Configured" if discord["enabled"] else "Disconnected"

        stream["channel_url"] = (payload.get("stream_url") or stream.get("channel_url") or "").strip()
        stream["enabled"] = bool(stream["channel_url"])
        stream["status"] = "Configured" if stream["enabled"] else "Disconnected"

        browser["extension_id"] = (payload.get("browser_ingest") or browser.get("extension_id") or "off").strip() or "off"
        browser["bridge_host"] = (payload.get("bridge_host") or browser.get("bridge_host") or "127.0.0.1").strip() or "127.0.0.1"
        try:
            browser["bridge_port"] = int(payload.get("bridge_port") or browser.get("bridge_port") or 48765)
        except Exception:
            browser["bridge_port"] = 48765
        browser["enabled"] = browser["extension_id"] != "off"
        browser["status"] = "Extension Bridge" if browser["extension_id"] == "watch" else "Manual Mode" if browser["extension_id"] == "manual" else "Disconnected"

        github["org"] = (payload.get("github_org") or github.get("org") or "").strip()
        github["repo"] = (payload.get("github_repo") or github.get("repo") or "").strip()
        github["enabled"] = bool(github["org"] or github["repo"])
        github["status"] = "Repo Watch Ready" if github["enabled"] else "Disconnected"

        openai_cfg["project"] = (payload.get("stt_mode") or openai_cfg.get("project") or "off").strip() or "off"
        openai_cfg["api_key"] = (payload.get("openai_api_key") or openai_cfg.get("api_key") or "").strip()
        openai_cfg["enabled"] = bool(openai_cfg["project"] != "off" or openai_cfg["api_key"])
        openai_cfg["status"] = "API Ready" if openai_cfg["enabled"] else "Disconnected"

        repo_cfg["path"] = (payload.get("dialogue_repo_path") or repo_cfg.get("path") or os.path.join(self.root_dir, "core_dialogue_repository")).strip()
        repo_cfg["source_url"] = (payload.get("dialogue_repo_source") or repo_cfg.get("source_url") or "").strip()
        repo_cfg["enabled"] = True

        voice_cfg["tts_enabled"] = bool(payload.get("tts_enabled", voice_cfg.get("tts_enabled", False)))
        voice_cfg["tts_voice"] = (payload.get("tts_voice") or voice_cfg.get("tts_voice") or "").strip()
        try:
            voice_cfg["tts_rate"] = int(payload.get("tts_rate") or voice_cfg.get("tts_rate") or 185)
        except Exception:
            voice_cfg["tts_rate"] = 185
        try:
            voice_cfg["tts_volume"] = float(payload.get("tts_volume") or voice_cfg.get("tts_volume") or 1.0)
        except Exception:
            voice_cfg["tts_volume"] = 1.0
        voice_cfg["stt_mode"] = (payload.get("stt_mode") or voice_cfg.get("stt_mode") or "off").strip() or "off"
        voice_cfg["stt_model_path"] = (payload.get("stt_model_path") or voice_cfg.get("stt_model_path") or "").strip()
        voice_cfg["status"] = "Voice controls available."

        llm_cfg["provider"] = (payload.get("llm_provider") or llm_cfg.get("provider") or "koboldcpp").strip() or "koboldcpp"
        llm_cfg["base_url"] = (payload.get("llm_base_url") or llm_cfg.get("base_url") or "http://127.0.0.1:5001").strip()
        llm_cfg["model"] = (payload.get("llm_model") or llm_cfg.get("model") or "").strip()
        llm_cfg["api_key"] = (payload.get("llm_api_key") or llm_cfg.get("api_key") or "").strip()
        llm_cfg["enabled"] = bool(llm_cfg.get("base_url"))
        llm_cfg["status"] = "Configured" if llm_cfg["enabled"] else "Disconnected"

        try:
            ok, message = self.dialogue_repository.connect(repo_cfg["path"])
            repo_cfg["status"] = message if ok else f"Repository connect failed: {message}"
        except Exception as exc:
            repo_cfg["status"] = f"Repository connect failed: {exc}"

        try:
            self.browser_bridge.host = browser["bridge_host"]
            self.browser_bridge.port = int(browser["bridge_port"])
            if browser["enabled"]:
                self.browser_bridge.start()
            else:
                self.browser_bridge.stop()
        except Exception:
            pass

        try:
            self._refresh_llm_client()
        except Exception:
            pass

        self.connectors.save()
        try:
            self._save_state()
        except Exception:
            pass
        try:
            self._log("Connector scaffold saved to connector_settings.json", kind="event")
        except Exception:
            pass
        return True, self.connectors.state
    except Exception as exc:
        try:
            self._log(f"Connector scaffold save failed: {exc}", kind="error")
        except Exception:
            pass
        return False, {}

def _impnode_load_connector_scaffold(self):
    try:
        self.connectors.load()
    except Exception:
        pass
    try:
        payload = {
            "discord_token_value": self.connectors.state.get("discord", {}).get("bot_token", ""),
            "stream_url": self.connectors.state.get("stream", {}).get("channel_url", ""),
            "browser_ingest": self.connectors.state.get("browser", {}).get("extension_id", "off") or "off",
            "bridge_host": self.connectors.state.get("browser", {}).get("bridge_host", "127.0.0.1"),
            "bridge_port": self.connectors.state.get("browser", {}).get("bridge_port", 48765),
            "stt_mode": self.connectors.state.get("voice", {}).get("stt_mode", self.connectors.state.get("openai", {}).get("project", "off")) or "off",
            "github_org": self.connectors.state.get("github", {}).get("org", ""),
            "github_repo": self.connectors.state.get("github", {}).get("repo", ""),
            "openai_api_key": self.connectors.state.get("openai", {}).get("api_key", ""),
            "dialogue_repo_path": self.connectors.state.get("dialogue_repo", {}).get("path", os.path.join(self.root_dir, "core_dialogue_repository")),
            "dialogue_repo_source": self.connectors.state.get("dialogue_repo", {}).get("source_url", ""),
            "tts_enabled": self.connectors.state.get("voice", {}).get("tts_enabled", False),
            "tts_voice": self.connectors.state.get("voice", {}).get("tts_voice", ""),
            "tts_rate": self.connectors.state.get("voice", {}).get("tts_rate", 185),
            "tts_volume": self.connectors.state.get("voice", {}).get("tts_volume", 1.0),
            "stt_model_path": self.connectors.state.get("voice", {}).get("stt_model_path", ""),
            "llm_provider": self.connectors.state.get("llm", {}).get("provider", "koboldcpp"),
            "llm_base_url": self.connectors.state.get("llm", {}).get("base_url", "http://127.0.0.1:5001"),
            "llm_model": self.connectors.state.get("llm", {}).get("model", ""),
            "llm_api_key": self.connectors.state.get("llm", {}).get("api_key", ""),
        }
        try:
            self._log("Connector scaffold loaded from connector_settings.json", kind="event")
        except Exception:
            pass
        return True, payload
    except Exception as exc:
        try:
            self._log(f"Connector scaffold load failed: {exc}", kind="error")
        except Exception:
            pass
        return False, {}

def _impnode_simulate_connector_event(self, kind: str):
    kind = (kind or "").strip().lower()
    prompts = {
        "discord": "A Discord user pinged the node in a cyberpunk dev server. Give a short in-character response.",
        "browser": "A browser feed delivered an article about synthetic corporations and packet familiars. Summarize what stands out.",
        "voice": "Voice input says: help me decide what to build next for the node.",
        "github": "A repository changed: summarize what kind of signal a node should extract from a repo update.",
    }
    labels = {
        "discord": "Simulated Discord mention received from #lab-chat.",
        "browser": "Simulated browser feed captured from a neural market article.",
        "voice": "Simulated speech-to-text input captured from microphone stub.",
        "github": "Simulated repository update captured from local repo scaffold.",
    }
    if kind not in prompts:
        try:
            self._log(f"Unknown connector simulation: {kind}", kind="error")
        except Exception:
            pass
        return False
    try:
        self._log(labels[kind], kind="event")
    except Exception:
        pass
    try:
        self.send_chat(prompts[kind])
        return True
    except Exception as exc:
        try:
            self._log(f"Connector simulation chat failed: {exc}", kind="error")
        except Exception:
            pass
        return False

IMPNodeEngine.reload_asset_manifest = _impnode_reload_asset_manifest
IMPNodeEngine.select_save_slot = _impnode_select_save_slot
IMPNodeEngine.save_current_slot = _impnode_save_current_slot
IMPNodeEngine.reset_selected_slot = _impnode_reset_selected_slot
IMPNodeEngine.rotate_market_watchlist = _impnode_rotate_market_watchlist
IMPNodeEngine.archive_current_encounter = _impnode_archive_current_encounter
IMPNodeEngine.save_connector_scaffold = _impnode_save_connector_scaffold
IMPNodeEngine.load_connector_scaffold = _impnode_load_connector_scaffold
IMPNodeEngine.simulate_connector_event = _impnode_simulate_connector_event


def _impnode_get_intelligence_dashboard(self):
    """Return a lightweight dashboard payload for the UI.
    Read-only helper that keeps the UI from needing to know subsystem internals.
    """
    try:
        repo_entries = list(self.repo_intelligence.list_entries())
    except Exception:
        repo_entries = []
    try:
        imported_entries = list(self.dialogue_repository.list_ingested_repositories())
    except Exception:
        imported_entries = []
    try:
        plugins = list(self.plugins.list_plugins())
    except Exception:
        plugins = []
    try:
        memory = dict(self.cognitive_memory.state_payload() or {})
    except Exception:
        memory = {}
    try:
        evolution = dict(self.dialogue_evolution.state_payload() or {})
    except Exception:
        evolution = {}
    try:
        auto_state = dict(self.autonomous_learning.state_payload() or {})
    except Exception:
        auto_state = {}
    try:
        repo_status = dict(self.dialogue_repository.status() or {})
    except Exception:
        repo_status = {}

    github_rows = [row for row in repo_entries if (row.get("source") or "").lower() == "github"]
    hf_rows = [row for row in repo_entries if (row.get("source") or "").lower() == "huggingface"]
    enabled_plugins = [p for p in plugins if p.get("enabled", True)]
    episodes = list(memory.get("episodes", []) or [])
    topics = dict(memory.get("topics", {}) or {})
    facts = list(memory.get("facts", []) or [])
    history = list(evolution.get("history", []) or [])
    watches = list(auto_state.get("watch_queries", []) or [])

    recent_repo_names = [row.get("name", "?") for row in repo_entries[-8:]]
    recent_imported_names = [row.get("name", "?") for row in imported_entries[-8:]]
    top_topics = sorted(topics.items(), key=lambda kv: (-int(kv[1]), kv[0]))[:8]

    cards = [
        {"label": "Indexed Repositories", "value": len(repo_entries), "detail": f"GitHub {len(github_rows)} • Hugging Face {len(hf_rows)}"},
        {"label": "Assimilated Repositories", "value": len(imported_entries), "detail": "Stored in local dialogue repository"},
        {"label": "Memory Episodes", "value": len(episodes), "detail": f"Facts {len(facts)} • Topics {len(topics)}"},
        {"label": "Dialogue Evolutions", "value": len(history), "detail": evolution.get("last_status", "Dialogue evolution idle.")},
        {"label": "Plugins Enabled", "value": len(enabled_plugins), "detail": f"Loaded {len(plugins)} total"},
        {"label": "Automation", "value": "ON" if auto_state.get("enabled") else "OFF", "detail": auto_state.get("last_status", "Autonomous learning idle.")},
    ]

    overview_lines = [
        f"Indexed repositories: {len(repo_entries)}",
        f"Assimilated repositories: {len(imported_entries)}",
        f"Automation: {'enabled' if auto_state.get('enabled') else 'disabled'}",
        f"Auto ingest: {'enabled' if auto_state.get('auto_ingest_enabled', True) else 'disabled'}",
        f"Active dialogue repo: {repo_status.get('active_repo_path', '')}",
        f"Last repo status: {repo_status.get('last_status', '')}",
        f"Last scan source: {self.repo_intelligence.state.get('last_source', '')}",
        f"Last scan query: {self.repo_intelligence.state.get('last_query', '')}",
        f"Last scan status: {self.repo_intelligence.state.get('last_status', '')}",
        f"Memory status: {memory.get('last_status', '')}",
        f"Dialogue evolution: {evolution.get('last_status', '')}",
        f"Plugin registry: {self.plugins.state.get('last_status', '')}",
    ]

    watch_lines = [f"- {row.get('source', 'github')}: {row.get('query', '')}" for row in watches[:12]]
    repo_lines = [f"- {name}" for name in recent_repo_names] or ["- No indexed repositories yet."]
    imported_lines = [f"- {name}" for name in recent_imported_names] or ["- No assimilated repositories yet."]
    topic_lines = [f"- {name}: {count}" for name, count in top_topics] or ["- No memory topics yet."]
    plugin_lines = [f"- {p.get('name', '?')} [{'on' if p.get('enabled', True) else 'off'}]" for p in plugins[:12]] or ["- No plugins loaded."]
    fact_lines = [f"- {row.get('fact', row) if isinstance(row, dict) else row}" for row in facts[-8:]] or ["- No stored facts yet."]

    return {
        "cards": cards,
        "overview": "\n".join(overview_lines),
        "watches": "\n".join(watch_lines or ["- No watch queries configured."]),
        "recent_repositories": "\n".join(repo_lines),
        "recent_imported": "\n".join(imported_lines),
        "topics": "\n".join(topic_lines),
        "plugins": "\n".join(plugin_lines),
        "facts": "\n".join(fact_lines),
    }

IMPNodeEngine.get_intelligence_dashboard = _impnode_get_intelligence_dashboard


def _impnode_enable_autonomous_learning(self):
    self.autonomous_learning.configure(enabled=True)
    self._save_state()
    return self.autonomous_learning.status_text()

def _impnode_disable_autonomous_learning(self):
    self.autonomous_learning.configure(enabled=False)
    self._save_state()
    return self.autonomous_learning.status_text()

def _impnode_toggle_autonomous_learning(self):
    state = dict(self.autonomous_learning.state_payload() or {})
    enabled = bool(state.get("enabled", False))
    self.autonomous_learning.configure(enabled=not enabled)
    self._save_state()
    return self.autonomous_learning.status_text()

def _impnode_get_autonomous_status(self):
    state = dict(self.autonomous_learning.state_payload() or {})
    last_run = float(state.get("last_run", 0.0) or 0.0)
    interval = max(60, int(state.get("interval_seconds", 1800) or 1800))
    next_run = int(state.get("next_run_seconds", 0) or 0)
    if last_run > 0:
        last_run_text = time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(last_run))
    else:
        last_run_text = "Never"
    if state.get("enabled", False):
        next_text = "ready now" if next_run <= 0 else f"in {next_run}s"
    else:
        next_text = "disabled"
    return {
        "enabled": bool(state.get("enabled", False)),
        "auto_ingest_enabled": bool(state.get("auto_ingest_enabled", True)),
        "last_run": last_run,
        "last_run_text": last_run_text,
        "next_run_seconds": next_run,
        "next_run_text": next_text,
        "runs": int(state.get("runs", 0) or 0),
        "watch_count": len(state.get("watch_queries", []) or []),
        "last_status": state.get("last_status", "Autonomous learning idle."),
        "interval_seconds": interval,
    }

def _impnode_get_intelligence_dashboard_v2(self):
    try:
        repo_entries = list(self.repo_intelligence.list_entries())
    except Exception:
        repo_entries = []
    try:
        imported_entries = list(self.dialogue_repository.list_ingested_repositories())
    except Exception:
        imported_entries = []
    try:
        plugins = list(self.plugins.list_plugins())
    except Exception:
        plugins = []
    try:
        memory = dict(self.cognitive_memory.state_payload() or {})
    except Exception:
        memory = {}
    try:
        evolution = dict(self.dialogue_evolution.state_payload() or {})
    except Exception:
        evolution = {}
    try:
        auto = dict(self.get_autonomous_status() or {})
    except Exception:
        auto = {"enabled": False, "last_status": "Autonomous learning idle.", "next_run_text": "disabled", "last_run_text": "Never"}
    try:
        repo_status = dict(self.dialogue_repository.status() or {})
    except Exception:
        repo_status = {}

    github_rows = [row for row in repo_entries if (row.get("source") or "").lower() == "github"]
    hf_rows = [row for row in repo_entries if (row.get("source") or "").lower() == "huggingface"]
    enabled_plugins = [p for p in plugins if p.get("enabled", True)]
    episodes = list(memory.get("episodes", []) or [])
    topics = dict(memory.get("topics", {}) or {})
    facts = list(memory.get("facts", []) or [])
    history = list(evolution.get("history", []) or [])
    watches = list((self.autonomous_learning.state_payload() or {}).get("watch_queries", []) or [])

    recent_repo_names = [row.get("name", "?") for row in repo_entries[-8:]]
    recent_imported_names = [row.get("name", "?") for row in imported_entries[-8:]]
    top_topics = sorted(topics.items(), key=lambda kv: (-int(kv[1]), kv[0]))[:8]

    cards = [
        {"label": "Indexed Repositories", "value": len(repo_entries), "detail": f"GitHub {len(github_rows)} • Hugging Face {len(hf_rows)}"},
        {"label": "Assimilated Repositories", "value": len(imported_entries), "detail": "Stored in local dialogue repository"},
        {"label": "Memory Episodes", "value": len(episodes), "detail": f"Facts {len(facts)} • Topics {len(topics)}"},
        {"label": "Dialogue Evolutions", "value": len(history), "detail": evolution.get("last_status", "Dialogue evolution idle.")},
        {"label": "Plugins Enabled", "value": len(enabled_plugins), "detail": f"Loaded {len(plugins)} total"},
        {"label": "Automation", "value": "ON" if auto.get("enabled") else "OFF", "detail": f"Last run {auto.get('last_run_text', 'Never')} • Next {auto.get('next_run_text', 'disabled')}"},
    ]

    overview_lines = [
        f"Indexed repositories: {len(repo_entries)}",
        f"Assimilated repositories: {len(imported_entries)}",
        f"Automation: {'enabled' if auto.get('enabled') else 'disabled'}",
        f"Auto ingest: {'enabled' if auto.get('auto_ingest_enabled', True) else 'disabled'}",
        f"Last run: {auto.get('last_run_text', 'Never')}",
        f"Next run: {auto.get('next_run_text', 'disabled')}",
        f"Watch queries: {auto.get('watch_count', 0)}",
        f"Active dialogue repo: {repo_status.get('active_repo_path', '')}",
        f"Last repo status: {repo_status.get('last_status', '')}",
        f"Last scan source: {self.repo_intelligence.state.get('last_source', '')}",
        f"Last scan query: {self.repo_intelligence.state.get('last_query', '')}",
        f"Last scan status: {self.repo_intelligence.state.get('last_status', '')}",
        f"Memory status: {memory.get('last_status', '')}",
        f"Dialogue evolution: {evolution.get('last_status', '')}",
        f"Plugin registry: {self.plugins.state.get('last_status', '')}",
    ]

    watch_lines = [f"- {row.get('source', 'github')}: {row.get('query', '')}" for row in watches[:12]]
    repo_lines = [f"- {name}" for name in recent_repo_names] or ["- No indexed repositories yet."]
    imported_lines = [f"- {name}" for name in recent_imported_names] or ["- No assimilated repositories yet."]
    topic_lines = [f"- {name}: {count}" for name, count in top_topics] or ["- No memory topics yet."]
    plugin_lines = [f"- {p.get('name', '?')} [{'on' if p.get('enabled', True) else 'off'}]" for p in plugins[:12]] or ["- No plugins loaded."]
    fact_lines = [f"- {row.get('fact', row) if isinstance(row, dict) else row}" for row in facts[-8:]] or ["- No stored facts yet."]

    return {
        "cards": cards,
        "overview": "\n".join(overview_lines),
        "watches": "\n".join(watch_lines or ["- No watch queries configured."]),
        "recent_repositories": "\n".join(repo_lines),
        "recent_imported": "\n".join(imported_lines),
        "topics": "\n".join(topic_lines),
        "plugins": "\n".join(plugin_lines),
        "facts": "\n".join(fact_lines),
        "automation": auto,
    }

IMPNodeEngine.enable_autonomous_learning = _impnode_enable_autonomous_learning
IMPNodeEngine.disable_autonomous_learning = _impnode_disable_autonomous_learning
IMPNodeEngine.toggle_autonomous_learning = _impnode_toggle_autonomous_learning
IMPNodeEngine.get_autonomous_status = _impnode_get_autonomous_status
IMPNodeEngine.get_intelligence_dashboard = _impnode_get_intelligence_dashboard_v2


def _impnode_handle_brain_command(self, text: str) -> str:
    raw = (text or "").strip()
    parts = raw.split(maxsplit=2)
    if len(parts) == 1:
        return self.semantic_memory.status_text()
    action = (parts[1] or "").strip().lower()
    arg = (parts[2] or "").strip() if len(parts) > 2 else ""
    if action in {"status", "stats"}:
        s = self.semantic_memory.stats()
        g = self.knowledge_graph.stats()
        return (
            f"Semantic memory documents: {s.get('document_count', 0)}. "
            f"Kinds: {s.get('kind_counts', {})}. "
            f"Graph nodes: {g.get('node_count', 0)}. Edges: {g.get('edge_count', 0)}."
        )
    if action in {"refresh", "build"}:
        msg = self.semantic_memory.refresh_from_sources(self.repo_intelligence.list_entries(), self.cognitive_memory.state_payload())
        graph_msg = self.knowledge_graph.rebuild(self.repo_intelligence.list_entries(), self.semantic_memory.search("ai repository model runtime local llm gguf", top_k=32))
        self._save_state()
        return f"{msg} {graph_msg}"
    if action == "search":
        rows = self.semantic_memory.search(arg, top_k=6)
        if not rows:
            return f"No semantic hits for '{arg}'."
        lines = [f"Semantic hits for '{arg}':"]
        for row in rows[:6]:
            lines.append(f"- {row.get('name','?')} [{row.get('kind','doc')}/{row.get('source','local')}] sim={row.get('similarity',0):.2f}")
        return "\n".join(lines)
    if action == "explain":
        graph = self.knowledge_graph.explain(arg)
        if "No graph node" not in graph:
            return graph
        return self.semantic_memory.explain(arg)
    if action == "related":
        related = self.knowledge_graph.related(arg, top_k=6)
        if not related:
            related = self.semantic_memory.related(arg, top_k=6)
            if not related:
                return f"No related concepts found for '{arg}'."
            lines = [f"Semantic relations for '{arg}':"]
            for row in related:
                lines.append(f"- {row.get('name','?')} [{row.get('kind','doc')}] sim={row.get('similarity',0):.2f}")
            return "\n".join(lines)
        lines = [f"Graph relations for '{arg}':"]
        for row in related:
            lines.append(f"- {row.get('name','?')} weight={row.get('weight',0)} shared={', '.join(row.get('shared',[])[:5])}")
        return "\n".join(lines)
    if action == "graph":
        g = self.knowledge_graph.stats()
        return f"Knowledge graph nodes: {g.get('node_count', 0)}. Edges: {g.get('edge_count', 0)}. Last status: {g.get('last_status', '')}"
    return "Brain commands: /brain status | /brain refresh | /brain search <query> | /brain explain <name> | /brain related <name> | /brain graph"


def _impnode_get_intelligence_dashboard_v3(self):
    try:
        payload = _impnode_get_intelligence_dashboard_v2(self)
    except Exception:
        payload = _impnode_get_intelligence_dashboard(self)
    semantic = {}
    graph = {}
    try:
        semantic = dict(self.semantic_memory.stats() or {})
    except Exception:
        semantic = {}
    try:
        graph = dict(self.knowledge_graph.stats() or {})
    except Exception:
        graph = {}
    cards = list(payload.get("cards", []) or [])
    if len(cards) >= 5:
        cards[4] = {
            "label": "Knowledge Brain",
            "value": semantic.get("document_count", 0),
            "detail": f"Graph {graph.get('node_count', 0)} nodes • {graph.get('edge_count', 0)} edges",
        }
    payload["cards"] = cards
    overview = payload.get("overview", "")
    extra = [
        f"Semantic documents: {semantic.get('document_count', 0)}",
        f"Semantic kinds: {semantic.get('kind_counts', {})}",
        f"Graph nodes: {graph.get('node_count', 0)}",
        f"Graph edges: {graph.get('edge_count', 0)}",
        f"Brain status: {semantic.get('last_status', '')}",
    ]
    payload["overview"] = (overview + ("\n" if overview else "") + "\n".join(extra)).strip()
    payload["brain"] = {"semantic": semantic, "graph": graph}
    return payload


_ORIG_ENABLE_AUTO = getattr(IMPNodeEngine, "enable_autonomous_learning", None)

def _impnode_enable_autonomous_learning_v2(self):
    if callable(_ORIG_ENABLE_AUTO):
        reply = _ORIG_ENABLE_AUTO(self)
    else:
        self.autonomous_learning.configure(enabled=True)
        reply = self.autonomous_learning.status_text()
    try:
        self.semantic_memory.refresh_from_sources(self.repo_intelligence.list_entries(), self.cognitive_memory.state_payload())
        self.knowledge_graph.rebuild(self.repo_intelligence.list_entries(), self.semantic_memory.search("ai repository model runtime local llm gguf", top_k=32))
    except Exception:
        pass
    return reply


IMPNodeEngine._handle_brain_command = _impnode_handle_brain_command
IMPNodeEngine.get_intelligence_dashboard = _impnode_get_intelligence_dashboard_v3
IMPNodeEngine.enable_autonomous_learning = _impnode_enable_autonomous_learning_v2


def download_repository(self, url: str):
    repo_cfg = self.connectors.state.setdefault("repo_library", {})
    base_dir = repo_cfg.get("active_root") or os.path.join(self.root_dir, "repos")
    ok, msg, target = self.repo_downloader.download(url, base_dir)
    if ok and target:
        self.connectors.add_downloaded_repo(target)
        self.connectors.add_repo_source(url)
    return ok, {"message": msg, "path": target, "repo_library": self.connectors.state.get("repo_library", {})}

def list_downloaded_repositories(self):
    repo_cfg = self.connectors.state.setdefault("repo_library", {})
    base_dir = repo_cfg.get("active_root") or os.path.join(self.root_dir, "repos")
    rows = self.repo_downloader.list_downloaded(base_dir)
    for row in rows:
        self.connectors.add_downloaded_repo(row.get("path", ""))
    return True, {"downloaded": rows, "repo_library": self.connectors.state.get("repo_library", {})}

def select_repository_folder(self, path: str):
    ok = self.connectors.set_selected_repo(path)
    return ok, {"selected_repo": self.connectors.state.get("repo_library", {}).get("selected_repo", "")}



def _native_gguf_settings(self):
    return self.connectors.state.setdefault("native_gguf", {})

def _native_gguf_enabled(self) -> bool:
    cfg = self._native_gguf_settings()
    return bool(cfg.get("enabled")) and bool(cfg.get("selected_model") or cfg.get("loaded_model"))

def _native_gguf_scan(self):
    cfg = self._native_gguf_settings()
    models = self.native_gguf.scan_models()
    repos = self.native_gguf.scan_repositories()
    cfg["models_root"] = self.native_gguf.models_dir()
    cfg["status"] = f"Found {len(models)} GGUF model(s) and {len(repos)} repo folder(s)."
    self.connectors.save()
    return {"models": models, "repositories": repos, "config": cfg}

def _native_gguf_select_model(self, path: str):
    path = (path or "").strip()
    cfg = self._native_gguf_settings()
    cfg["selected_model"] = path
    cfg["enabled"] = bool(path)
    cfg["status"] = "Model selected" if path else "Idle"
    self.connectors.save()
    return True, cfg

def _native_gguf_select_repo(self, path: str):
    ok = self.connectors.set_selected_repo(path)
    return ok, self.connectors.state.get("repo_library", {})

def _native_gguf_load_selected(self):
    cfg = self._native_gguf_settings()
    path = (cfg.get("selected_model") or "").strip()
    ok, msg = self.native_gguf.load(
        model_path=path,
        n_ctx=cfg.get("n_ctx", 4096),
        n_threads=cfg.get("n_threads", 0),
        n_gpu_layers=cfg.get("n_gpu_layers", 0),
    )
    cfg["loaded_model"] = path if ok else ""
    cfg["enabled"] = bool(ok)
    cfg["status"] = msg
    self.connectors.save()
    return ok, {"message": msg, "native_gguf": cfg}

def _native_gguf_chat(self, text: str, active_server: str, current_zone: str):
    if not self._native_gguf_enabled():
        return None
    cfg = self._native_gguf_settings()
    if not self.native_gguf.loaded_path and cfg.get("selected_model"):
        ok, _payload = self.load_native_gguf()
        if not ok:
            return None
    active_core = getattr(self.personality_core, "active_core", None)
    if hasattr(active_core, "core_name"):
        active_core_name = active_core.core_name
    elif isinstance(active_core, str):
        active_core_name = active_core
    else:
        active_core_name = "Scientist"
    context_title = (self.activity_state or {}).get("title", "")
    context_category = (self.activity_state or {}).get("category", "idle")
    system_text = (
        "You are I.M.P-Node, a retro-futuristic desktop companion. "
        "Stay concise, in-character, and helpful. "
        f"Active core: {active_core_name}. "
        f"Active server: {active_server}. Current zone: {current_zone}. "
        f"Foreground context: {context_category} / {context_title or 'none'}."
    )
    ok, reply = self.native_gguf.chat(
        system_text=system_text,
        user_text=text,
        temperature=float(cfg.get("temperature", 0.7) or 0.7),
        max_tokens=220,
    )
    if not ok:
        cfg["status"] = reply
        self.connectors.save()
        return None
    try:
        from systems.reply_cleaners import strip_reasoning
        reply = strip_reasoning(reply)
    except Exception:
        pass
    cfg["status"] = "Native GGUF chat OK"
    self.connectors.save()
    return reply or None

def _patched_kobold_chat(self, text: str, active_server: str, current_zone: str):
    provider = ((self.connectors.state.get("llm", {}) or {}).get("provider") or "").strip().lower()
    if provider == "native_gguf":
        return _native_gguf_chat(self, text, active_server, current_zone)
    return _kobold_chat(self, text, active_server, current_zone)

def load_native_gguf(self):
    return _native_gguf_load_selected(self)

def list_native_gguf_assets(self):
    return True, _native_gguf_scan(self)

def select_native_gguf_model(self, path: str):
    return _native_gguf_select_model(self, path)

def select_native_repository(self, path: str):
    return _native_gguf_select_repo(self, path)

IMPNodeEngine._native_gguf_settings = _native_gguf_settings
IMPNodeEngine._native_gguf_enabled = _native_gguf_enabled
IMPNodeEngine.list_native_gguf_assets = list_native_gguf_assets
IMPNodeEngine.select_native_gguf_model = select_native_gguf_model
IMPNodeEngine.select_native_repository = select_native_repository
IMPNodeEngine.load_native_gguf = load_native_gguf
IMPNodeEngine._kobold_chat = _patched_kobold_chat



_original_send_chat_for_dialogue_arbiter = IMPNodeEngine.send_chat

def _arbiter_send_chat(self, text: str):
    msg = (text or "").strip()
    if not msg:
        return "", False
    direct = direct_intent_reply(self, msg)
    if direct:
        speaker, _core = infer_primary_speaker(self)
        reply = sanitize_direct_reply(direct, primary_speaker=speaker) or direct
        try:
            self.chat_history.append({"role": "user", "text": msg})
            self.chat_history.append({"role": "imp", "text": reply})
            del self.chat_history[:-120]
        except Exception:
            pass
        try:
            self._save_state()
        except Exception:
            pass
        return reply, True

    reply, handled = _original_send_chat_for_dialogue_arbiter(self, msg)
    speaker, _core = infer_primary_speaker(self)
    clean = sanitize_direct_reply(reply, primary_speaker=speaker) or canonical_fallback_reply(self, reply, speaker, msg)
    try:
        if self.chat_history and isinstance(self.chat_history[-1], dict) and self.chat_history[-1].get("role") == "imp":
            self.chat_history[-1]["text"] = clean
    except Exception:
        pass
    try:
        self._save_state()
    except Exception:
        pass
    return clean, handled

def canonical_fallback_reply(self, reply: str, speaker: str, msg: str) -> str:
    raw = (reply or "").strip()
    if raw:
        return raw.replace("Astra Vals", "Astra Voss").replace("Dr. Astra Vals", "Dr. Astra Voss")
    lower = (msg or "").strip().lower()
    if speaker == "Morrow Echo":
        return "Morrow Echo: I heard you. Give me one more detail and I can answer more cleanly."
    return "Dr. Astra Voss: I heard you. Give me one more detail and I can answer more cleanly."

IMPNodeEngine.send_chat = _arbiter_send_chat
