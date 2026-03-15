import os


class CoreRegistry:

    def __init__(self, assets_path="assets"):
        self.assets_path = assets_path
        self.available_cores = self._scan_available_cores()
        self.active_core = self.available_cores[0] if self.available_cores else None
        self.gender = "neutral"

    # --------------------------------------------------

    def _scan_available_cores(self):
        if not os.path.isdir(self.assets_path):
            return []

        cores = []
        for name in os.listdir(self.assets_path):
            full_path = os.path.join(self.assets_path, name)
            if os.path.isdir(full_path):
                cores.append(name)

        cores.sort()
        return cores

    # --------------------------------------------------

    def get_available_cores(self):
        return self.available_cores

    # --------------------------------------------------

    def set_core(self, core_name, gender="neutral"):
        if core_name in self.available_cores:
            self.active_core = core_name
            self.gender = gender
