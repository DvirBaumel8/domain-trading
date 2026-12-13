"""Puts the shared libraries (libs/py/opslog) on sys.path: <repo>/libs/py in a checkout, /app in the VM image (deploy/vm/Dockerfile copies /app/opslog).
The engine does the same for itself in engine/aivis/__init__.py."""
import os, sys

_app = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))          # .../ai-visibility-check  (or /app)
for _p in (os.path.join(os.path.dirname(_app), "libs", "py"), _app):
    if os.path.isdir(os.path.join(_p, "opslog")) and _p not in sys.path:
        sys.path.append(_p)
