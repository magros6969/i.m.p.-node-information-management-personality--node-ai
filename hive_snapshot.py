def build_snapshot(engine):
    return {
        "trust": engine.relationship.trust_index,
        "bond": engine.relationship.bond_meter,
        "intensity": engine.relationship.relationship_intensity,
        "level": engine.progression.level,
        "xp": engine.progression.xp,
        "streak": engine.streak.current_streak,
        "streak_multiplier": engine.streak.multiplier,
        "reflection": engine._reflection_event,
        "global_bias": engine.global_bias
    }
