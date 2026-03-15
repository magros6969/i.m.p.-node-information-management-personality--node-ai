import os
from PIL import Image


class AssetLoader:

    def __init__(self, base_path="assets"):
        self.base_path = base_path
        self.cache = {}

    def load_core_assets(self, core_name):

        if core_name in self.cache:
            return self.cache[core_name]

        core_path = os.path.join(self.base_path, core_name)

        if not os.path.isdir(core_path):
            return None

        assets = {}

        def load_if_exists(key, filename):
            path = os.path.join(core_path, filename)
            if os.path.isfile(path):
                assets[key] = Image.open(path).convert("RGBA")

        # Eyes
        load_if_exists("eyes_base", "eyes/base.png")

        for part in ["open", "half", "closed", "squint"]:
            load_if_exists(f"eyelid_{part}", f"eyes/eyelid_{part}.png")

        for direction in ["center", "left", "right", "up", "down"]:
            load_if_exists(f"pupil_{direction}", f"eyes/pupil_{direction}.png")

        for brow in ["neutral", "angry", "sad", "raised_left", "raised_right"]:
            load_if_exists(f"brow_{brow}", f"eyes/brow_{brow}.png")

        # Mouth
        for mouth in ["neutral", "smile", "frown", "open", "smirk"]:
            load_if_exists(f"mouth_{mouth}", f"mouth/base_{mouth}.png")

        # Modifiers
        for mod in ["sleepy", "hyper", "corruption", "glitch"]:
            load_if_exists(f"mod_{mod}", f"modifiers/{mod}.png")

        self.cache[core_name] = assets
        return assets
