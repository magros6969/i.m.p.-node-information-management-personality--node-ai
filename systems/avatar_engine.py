class AvatarEngine:
    def __init__(self):
        self.expression = "neutral"

    def set_expression(self, expression):
        self.expression = expression

    def set_from_character(self, card):
        tags = " ".join(card.get("tags", [])).lower()
        if "dominant" in tags or "sexy" in tags:
            self.expression = "flirty"
        else:
            self.expression = "neutral"

    def render_payload(self, card):
        name = card.get("name", "Unknown Character")
        tags = " ".join(card.get("tags", [])).lower()
        face = "#8fffd1"
        screen = "#071b16"
        if "female" in tags:
            face = "#ff9bda"
            screen = "#201027"
        if "dominant" in tags:
            face = "#ffb48f"
            screen = "#29150d"
        scenario = card.get("scenario", "")
        subtitle = scenario[:72].replace("\n", " ") + ("..." if len(scenario) > 72 else "")
        return {
            "expression": self.expression,
            "face_color": face,
            "screen_color": screen,
            "scanline": "#15352d",
            "label": name,
            "subtitle": subtitle or "No scenario loaded.",
        }
