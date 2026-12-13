"""Plans and what each one gets. Pure functions; the only I/O is reading config.

effective_plan(loc, now) maps the stored plan to what the location really gets:

| stored `plan`                                    | effective                                  |
|--------------------------------------------------|--------------------------------------------|
| `pro`                                            | `pro`                                      |
| `paid` (legacy value, old tests and rows)        | `pro`                                      |
| `free`                                           | `free`                                     |
| `trial`, installed less than TRIAL_DAYS ago      | `trial` (Pro features)                     |
| `trial`, TRIAL_DAYS or more                      | `free` (downgrade, never an error)         |
| anything else or empty                           | `free` (fail closed: unknown never gets Pro) |

entitlements(plan) -> {"plan", "engines", "max_prompts", "every_weeks", "max_locations_per_agency"}
  free:          ("openai", "gemini"), GHL_FREE_MAX_PROMPTS (3), GHL_FREE_EVERY_WEEKS (2), GHL_FREE_MAX_LOCATIONS (1)
  pro and trial: all four engines, 10 prompts, weekly, no per-agency limit.
Engines are listed in the global order openai, gemini, anthropic, perplexity.
"""
from datetime import datetime, timedelta, timezone

import config

TRIAL_DAYS = 14
MAX_PROMPTS = 10
ALL_ENGINES = ("openai", "gemini", "anthropic", "perplexity")
FREE_ENGINES = ("openai", "gemini")
PRO_PLANS = ("pro", "paid")


def _parse_ts(s):
    d = datetime.fromisoformat(str(s).replace("Z", "+00:00"))
    return d if d.tzinfo else d.replace(tzinfo=timezone.utc)


def effective_plan(loc, now):
    """-> "free" | "pro" | "trial" for a location dict (store.get_location) at time now (UTC)."""
    plan = str((loc or {}).get("plan") or "").strip().lower()
    if plan in PRO_PLANS:
        return "pro"
    if plan == "trial":
        try:
            if now - _parse_ts(loc.get("installed_at")) < timedelta(days=TRIAL_DAYS):
                return "trial"
        except (ValueError, TypeError):
            pass                                  # unreadable install date: fail closed to free
    return "free"


def entitlements(plan):
    """What a plan name from effective_plan gets. Any other name is treated as free."""
    if plan in ("pro", "trial"):
        return {"plan": plan, "engines": ALL_ENGINES, "max_prompts": MAX_PROMPTS, "every_weeks": 1,
                "max_locations_per_agency": None}
    cfg = config.get()
    return {"plan": "free", "engines": FREE_ENGINES, "max_prompts": cfg["GHL_FREE_MAX_PROMPTS"],
            "every_weeks": cfg["GHL_FREE_EVERY_WEEKS"], "max_locations_per_agency": cfg["GHL_FREE_MAX_LOCATIONS"]}

