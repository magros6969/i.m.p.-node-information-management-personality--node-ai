import os
import sys

def _patch_meipass_paths():
    if not getattr(sys, "frozen", False):
        return
    base = getattr(sys, "_MEIPASS", "")
    if not base:
        return
    os.chdir(base)

_patch_meipass_paths()
