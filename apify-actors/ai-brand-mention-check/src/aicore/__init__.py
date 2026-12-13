"""aicore: the one AI client (client.py), its price table (models.json) and the spend meter (meter.py). Stdlib only.

Used by ghl-app, ghl-audit-app (via _libpath, the image copies this folder) and, vendored by actors.toml, by two Apify
actors (`src/aicore/`, written by apify-actors/tools/sync_shared.py). Edit only here."""
from . import client, meter

__all__ = ["client", "meter"]
