
class CoreFaceRegistry:

    DEFAULT_CORES = {
        "Guardian":{"gender":"Male","rarity":"Rare"},
        "Archivist":{"gender":"Female","rarity":"Rare"},
        "Parasite":{"gender":"Male","rarity":"Epic"},
        "Oracle":{"gender":"Female","rarity":"Legendary"},
        "Revenant":{"gender":"Male","rarity":"Epic"},
        "Jester":{"gender":"Male","rarity":"Common"},
        "Sage":{"gender":"Male","rarity":"Rare"},
        "Muse":{"gender":"Female","rarity":"Rare"},
        "Rebel":{"gender":"Male","rarity":"Rare"},
        "Companion":{"gender":"Female","rarity":"Common"},
        "Tactician":{"gender":"Male","rarity":"Rare"},
        "Siren":{"gender":"Female","rarity":"Epic"},
        "Scientist":{"gender":"Female","rarity":"Rare"},
        "Merchant":{"gender":"Male","rarity":"Common"},
        "Engineer":{"gender":"Male","rarity":"Rare"},
        "Watcher":{"gender":"Female","rarity":"Epic"},
        "Dreamer":{"gender":"Female","rarity":"Legendary"},
    }

    MOODS=["calm","curious","happy","sad","angry","corrupted"]

    def meta(self,core):
        return self.DEFAULT_CORES.get(core,{"gender":"Unknown","rarity":"Unknown"})

registry=CoreFaceRegistry()
