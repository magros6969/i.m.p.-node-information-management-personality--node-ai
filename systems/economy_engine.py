# systems/economy_engine.py

class EconomyEngine:
    def __init__(self):
        self.credits = 100
        self.data_points = 50

    def add_credits(self, amount: int) -> None:
        self.credits += int(amount)

    def spend_credits(self, amount: int) -> bool:
        amount = int(amount)
        if self.credits >= amount:
            self.credits -= amount
            return True
        return False
