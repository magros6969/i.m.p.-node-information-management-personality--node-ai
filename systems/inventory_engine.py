class InventoryEngine:
    def __init__(self):
        self.capacity = 24
        self.slots = [None] * self.capacity
        self.equipped = {"Head": None, "Body": None, "Hands": None, "Tool": None, "Charm": None}

    def add_item(self, item: dict) -> bool:
        if item and item.get("type") == "consumable":
            item.setdefault("stack", 1)
            for i in range(len(self.slots)):
                it = self.slots[i]
                if it and it.get("id") == item.get("id") and it.get("type") == "consumable":
                    it["stack"] = int(it.get("stack", 1)) + int(item.get("stack", 1))
                    return True
        for i in range(len(self.slots)):
            if self.slots[i] is None:
                self.slots[i] = item
                return True
        return False

    def remove_item(self, index: int) -> None:
        if 0 <= index < len(self.slots):
            self.slots[index] = None

    def equip_from_slot(self, index: int) -> bool:
        if not (0 <= index < len(self.slots)):
            return False
        item = self.slots[index]
        if not item or item.get("type") not in {"gear", "relic", "cosmetic"}:
            return False
        slot = item.get("equipped_slot")
        if slot not in self.equipped:
            return False
        existing = self.equipped.get(slot)
        if existing is not None and not self.add_item(existing):
            return False
        self.equipped[slot] = item
        self.slots[index] = None
        return True

    def unequip(self, slot: str) -> bool:
        if slot not in self.equipped:
            return False
        item = self.equipped.get(slot)
        if not item:
            return False
        if self.add_item(item):
            self.equipped[slot] = None
            return True
        return False

    def upgrade_capacity(self, amount: int = 6):
        amount = max(1, int(amount))
        self.capacity += amount
        self.slots.extend([None] * amount)
        return self.capacity

    def use_from_slot(self, index: int):
        if not (0 <= index < len(self.slots)):
            return None
        item = self.slots[index]
        if not item:
            return None
        if item.get("type") not in {"consumable", "core_shard"}:
            return None
        effects = list(item.get("effects", []))
        stack = int(item.get("stack", 1))
        if stack > 1:
            item["stack"] = stack - 1
        else:
            self.slots[index] = None
        return effects

    def sell_from_slot(self, index: int):
        if not (0 <= index < len(self.slots)):
            return None
        item = self.slots[index]
        if not item:
            return None
        value = int(item.get("value", item.get("cost", 0) // 2))
        stack = int(item.get("stack", 1)) if item.get("type") == "consumable" else 1
        sale_value = max(1, value * stack)
        self.slots[index] = None
        return {"item": item, "credits": sale_value}

    def payload(self):
        return {"capacity": self.capacity, "slots": self.slots, "equipped": self.equipped}
