# systems/shop_engine.py
import time

from systems.gear_generator import generate_item


class ShopEngine:
    def __init__(self, level: int = 1):
        self.level = level
        self.items = [None] * 6
        self.refresh_interval_sec = 5 * 60
        self.last_refresh = 0.0

        # daily free refreshes (simple, resets on app start for now)
        self.free_refreshes_remaining = 3
        self.refresh(force=True)

    def _should_refresh(self, now: float) -> bool:
        return (now - self.last_refresh) >= self.refresh_interval_sec

    def refresh(self, force: bool = False) -> None:
        now = time.time()
        if not force and not self._should_refresh(now):
            return

        self.last_refresh = now
        for i in range(6):
            # only fill empty slots so bought slots stay empty until refresh
            if self.items[i] is None:
                self.items[i] = generate_item(self.level)

    def manual_reroll(self) -> bool:
        # 3 free rerolls/day; after that it's a paid system (not implemented yet)
        if self.free_refreshes_remaining <= 0:
            return False
        self.free_refreshes_remaining -= 1
        self.items = [generate_item(self.level) for _ in range(6)]
        self.last_refresh = time.time()
        return True

    def buy(self, index: int, economy, inventory) -> bool:
        if not (0 <= index < len(self.items)):
            return False
        item = self.items[index]
        if not item:
            return False

        cost = int(item.get("cost", 0))
        if economy.spend_credits(cost):
            if inventory.add_item(item):
                self.items[index] = None
                return True
            # refund if inventory full
            economy.add_credits(cost)
        return False
