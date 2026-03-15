import requests

class ChubConnector:
    def __init__(self):
        self.url = ""
        self.key = ""

    def configure(self, url, key):
        self.url = url
        self.key = key

    def chat(self, text, history, card):
        headers = {"Content-Type": "application/json"}
        if self.key:
            headers["Authorization"] = "Bearer " + self.key

        system_prompt = card.get("system_prompt") or "Stay in character."
        description = card.get("description", "")
        scenario = card.get("scenario", "")
        post_history = card.get("post_history_instructions", "")

        system_blob = "\n\n".join([
            system_prompt,
            f"CHARACTER DESCRIPTION:\n{description}",
            f"SCENARIO:\n{scenario}",
            f"POST HISTORY INSTRUCTIONS:\n{post_history}",
        ]).strip()

        messages = [{"role": "system", "content": system_blob}] + history + [{"role": "user", "content": text}]
        payload = {"model": "mars", "messages": messages, "temperature": 0.8}

        try:
            r = requests.post(self.url, json=payload, headers=headers, timeout=60)
            data = r.json()
            reply = data["choices"][0]["message"]["content"]
            return True, reply
        except Exception as e:
            return False, str(e)
