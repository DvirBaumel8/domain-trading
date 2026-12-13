"""Puts the shared library on sys.path: <repo>/libs/py in a checkout, or this folder itself (the Docker image holds /app/ghl_common)."""
import os, sys

_here = os.path.dirname(os.path.abspath(__file__))
_lib = os.path.join(os.path.dirname(_here), "libs", "py")
for _p in (_lib, _here):
    if os.path.isdir(os.path.join(_p, "ghl_common")) and _p not in sys.path:
        sys.path.append(_p)
