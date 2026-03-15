import os


class AssetsEngine:
    def __init__(self, root_dir: str = "."):
        self.root_dir = root_dir
        self.assets_dir = os.path.join(root_dir, "assets")
        self.ui_dir = os.path.join(root_dir, "ui_assets")

    def _scan_dir(self, base_dir):
        entries = {}
        if not os.path.isdir(base_dir):
            return entries
        for category in sorted(os.listdir(base_dir)):
            cpath = os.path.join(base_dir, category)
            if not os.path.isdir(cpath):
                continue
            items = []
            for root, _, files in os.walk(cpath):
                for f in sorted(files):
                    items.append(os.path.relpath(os.path.join(root, f), base_dir))
            entries[category] = items
        return entries

    def manifest(self):
        return {
            "core_assets": self._scan_dir(self.assets_dir),
            "ui_assets": self._scan_dir(self.ui_dir),
        }

    def summary(self):
        manifest = self.manifest()
        core_count = len(manifest.get("core_assets", {}))
        ui_count = len(manifest.get("ui_assets", {}))
        asset_count = sum(len(v) for v in manifest.get("core_assets", {}).values()) + sum(len(v) for v in manifest.get("ui_assets", {}).values())
        return {
            "core_count": core_count,
            "ui_categories": ui_count,
            "asset_count": asset_count,
            "manifest": manifest,
            "paths": {"core_assets": self.assets_dir, "ui_assets": self.ui_dir},
            "drop_hint": "Drop replacement PNG/JSON assets into assets/<Core>/... or ui_assets/<Category>/... and press Reload Manifest.",
        }

    def flat_manifest(self):
        manifest = self.manifest()
        flat = []
        for group_name, groups in manifest.items():
            base_dir = self.assets_dir if group_name == "core_assets" else self.ui_dir
            for category, files in groups.items():
                for rel in files:
                    flat.append({
                        "group": group_name,
                        "category": category,
                        "path": rel,
                        "absolute_path": os.path.join(base_dir, rel),
                        "display": f"{group_name} / {category} / {rel}",
                    })
        return flat

