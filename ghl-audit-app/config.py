"""Settings from env, read on every call. Safe defaults: no live AI, no live billing, small caps."""
import os

VERSION = "0.1.0"
APP_NAME = "AI Visibility Prospect Audit"


def _s(name, default=""):
    return (os.environ.get(name) or default).strip()


def _int(name, default, minimum=0):
    try:
        v = int(_s(name) or default)
    except ValueError:
        return int(default)
    return v if v >= minimum else int(default)


def _usd(name, default):
    try:
        v = float(_s(name) or default)
    except ValueError:
        return float(default)
    return float(default) if v != v or v < 0 or v == float("inf") else v


def _flag(name):
    return _s(name, "0").lower() in ("1", "true", "yes")


def get():
    return {
        "DB_PATH": _s("AUDIT_DB", "audit-app.db"),
        # Live switches stay off until Dvir approves them in writing. Nothing in this build can call a paid AI.
        "LIVE_AI": _flag("AUDIT_LIVE_AI"),
        "LIVE_BILLING": _flag("AUDIT_LIVE_BILLING"),
        "STORED_ANSWERS": _s("AUDIT_STORED_ANSWERS", os.path.join(os.path.dirname(os.path.abspath(__file__)), "fixtures", "stored_answers.json")),
        # Billing (configurable, never charged in tests)
        "APP_ID": _s("AUDIT_APP_ID"),
        "METER_ID": _s("AUDIT_METER_ID"),
        "PRICE_USD": _usd("AUDIT_PRICE_USD", 0) or None,      # None = the meter's own price applies
        # Limits
        "IP_DAILY": _int("AUDIT_IP_DAILY", 5, 1),
        "VISITOR_DAILY": _int("AUDIT_VISITOR_DAILY", 3, 1),
        "DEFAULT_DAY_CAP": _int("AUDIT_DEFAULT_DAY_CAP", 50, 1),
        "DEFAULT_MONTH_CAP": _int("AUDIT_DEFAULT_MONTH_CAP", 500, 1),
        "MAX_DAY_CAP": _int("AUDIT_MAX_DAY_CAP", 200, 1),          # an installer's own cap cannot go above these
        "MAX_MONTH_CAP": _int("AUDIT_MAX_MONTH_CAP", 2000, 1),
        "GLOBAL_SPEND_CAP_USD": _usd("AUDIT_GLOBAL_SPEND_CAP_USD", 20),   # per UTC month, all installers
        "COST_PER_SCAN_USD": _usd("AUDIT_COST_PER_SCAN_USD", 0.04),       # reserved before work, settled after
        "FORM_SECRET": _s("AUDIT_FORM_SECRET"),
        "TRUST_PROXY": _flag("AUDIT_TRUST_PROXY"),
        "BASE_URL": _s("AUDIT_BASE_URL", "http://localhost:8090").rstrip("/"),
        "ACTION_SECRET": _s("AUDIT_ACTION_SECRET"),
        "TRIGGER_SECRET": _s("AUDIT_TRIGGER_SECRET"),
        # Install flow (values come later from a draft app; unset = the install routes answer not_configured)
        "CLIENT_ID": _s("AUDIT_GHL_CLIENT_ID"),
        "CLIENT_SECRET": _s("AUDIT_GHL_CLIENT_SECRET"),
        "TOKEN_KEY": _s("AUDIT_TOKEN_KEY"),            # encrypts tokens at rest; without it nothing is stored
        "SETUP_SECRET": _s("AUDIT_SETUP_SECRET"),      # signs the installer setup links
        "WEBHOOK_KEYS": _s("AUDIT_WEBHOOK_ED25519_KEYS"),   # blank = HighLevel's published keys
        "WEBHOOK_MAX_AGE": _int("AUDIT_WEBHOOK_MAX_AGE", 300, 1),    # seconds; an older INSTALL/UNINSTALL timestamp is refused
        # Scheduler (POST /cron/tick from an external timer; unset secret = the cron routes answer 503)
        "CRON_SECRET": _s("AUDIT_CRON_SECRET"),
        "REFRESH_AHEAD": _int("AUDIT_REFRESH_AHEAD", 86400, 1),       # renew tokens that expire within this many seconds
        "CHARGE_RETRY_DAYS": _int("AUDIT_CHARGE_RETRY_DAYS", 7, 1),
        "CHARGE_RETRY_MIN": _int("AUDIT_CHARGE_RETRY_MIN", 15, 1),
        "CHARGE_MAX_TRIES": _int("AUDIT_CHARGE_MAX_TRIES", 100, 1),
        "ALERT_WEBHOOK_URL": _s("AUDIT_ALERT_WEBHOOK_URL"),           # https only; one notice per needs_reconnect
        "PORT": _int("PORT", 8090, 1),
    }
