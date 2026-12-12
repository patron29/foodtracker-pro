"""Vercel Flask entry (root).

Loads backend/app.py under a distinct module name: importing it as
plain `app` would collide with this entry module itself.
"""
import importlib.util
import os

_here = os.path.dirname(os.path.abspath(__file__))
_spec = importlib.util.spec_from_file_location(
    "foodtracker_backend", os.path.join(_here, "backend", "app.py")
)
_mod = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_mod)

app = _mod.app
