"""aivis: AI-visibility audit engine (prototype).

Checks whether AI chatbots recommend a given US local business for the
questions its customers ask, and writes a short report.
"""
import os as _os
import sys as _sys

# The shared libraries (libs/py/aicore, libs/py/opslog): <repo>/libs/py in a checkout; /app/aicore and /app/opslog in the VM image (deploy/vm/Dockerfile copies them).
_app = _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))))          # .../ai-visibility-check  (or /app)
for _p in (_os.path.join(_os.path.dirname(_app), "libs", "py"), _app):
    if _os.path.isdir(_os.path.join(_p, "aicore")) and _os.path.isdir(_os.path.join(_p, "opslog")) and _p not in _sys.path:
        _sys.path.append(_p)

import opslog as _opslog  # noqa: E402
_opslog.configure("ai-visibility-check")

__version__ = "0.1.0"
USER_AGENT = f"AIVisibilityTracker/{__version__} (+https://answertrackerai.com)"
