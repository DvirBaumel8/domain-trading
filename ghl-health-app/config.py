"""Settings from env, read on every call. Every switch is OFF by default; with all of them off the app needs no key to start."""
import os
import _libpath  # noqa: F401
import opslog
opslog.configure("ghl-health-app")

VERSION = "0.1.0"
APP_NAME = "Email Domain Health"
NEUTRAL_NAME = "Your business"


def _s(name, default=""):
    return (os.environ.get(name) or default).strip()


def _int(name, default, minimum=0):
    try:
        v = int(_s(name) or default)
    except ValueError:
        return int(default)
    return v if v >= minimum else int(default)


def _flag(name):
    return _s(name, "0").lower() in ("1", "true", "yes")


def _ids(name):
    return {x.strip() for x in _s(name).split(",") if x.strip()}


def get():
    return {
        "DB_PATH": _s("HEALTH_DB", "health.db"),
        # The four switches. Nothing in phase 1a reads them for work; they are reported on /health and gate later phases.
        "LIVE_CHECKS": _flag("HEALTH_LIVE_CHECKS"),
        "DAILY": _flag("HEALTH_DAILY"),
        "TRIGGERS": _flag("HEALTH_TRIGGERS"),
        "SITE_CHECKS": _flag("HEALTH_SITE_CHECKS"),
        "MAX_DOMAINS_PER_TICK": _int("HEALTH_MAX_DOMAINS_PER_TICK", 50, 1),
        # Plans (HighLevel subscription plans; an unknown plan id changes nothing)
        "FREE_PLAN_IDS": _ids("HEALTH_FREE_PLAN_IDS"),
        "PAID_PLAN_IDS": _ids("HEALTH_PAID_PLAN_IDS"),
        # Install flow (unset = the install routes answer not_configured)
        "CLIENT_ID": _s("HEALTH_GHL_CLIENT_ID"),
        "CLIENT_SECRET": _s("HEALTH_GHL_CLIENT_SECRET"),
        "SHARED_SECRET": _s("HEALTH_SHARED_SECRET"),       # decrypts the signed Custom Page user context
        "TOKEN_KEY": _s("HEALTH_TOKEN_KEY"),               # encrypts tokens at rest; without it nothing is stored
        "TRIGGER_SECRET": _s("HEALTH_TRIGGER_SECRET"),
        "CRON_SECRET": _s("HEALTH_CRON_SECRET"),
        "BASE_URL": _s("HEALTH_BASE_URL", "http://localhost:8093").rstrip("/"),
        "WEBHOOK_KEYS": _s("HEALTH_WEBHOOK_ED25519_KEYS"),  # blank = the platform's published keys
        "WEBHOOK_MAX_AGE": _int("HEALTH_WEBHOOK_MAX_AGE", 300, 1),
        "REFRESH_AHEAD": _int("HEALTH_REFRESH_AHEAD", 86400, 1),
        "PORT": _int("PORT", 8093, 1),
    }


def switches(c=None):
    c = c or get()
    return {"live_checks": c["LIVE_CHECKS"], "daily": c["DAILY"], "triggers": c["TRIGGERS"], "site_checks": c["SITE_CHECKS"]}
