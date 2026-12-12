"""All settings, read from env on every call (tests can change env). A missing key means `not_configured`, never a crash."""
import os

VERSION = "0.1.0"
USER_AGENT = f"AIVisibilityTracker/{VERSION} (+https://answertrackerai.com)"   # honest UA on every outbound call (Cloudflare 1010 blocks Python-urllib)
NOT_CONFIGURED = "not_configured"
CONFIGURED = "configured"

# feature -> env names that must all be set
FEATURES = {
    "oauth": ("GHL_CLIENT_ID", "GHL_CLIENT_SECRET"),
    "sso": ("GHL_SHARED_SECRET",),
    "webhooks": ("GHL_WEBHOOK_PUBLIC_KEY",),     # special-cased in status(): a usable Ed25519 key also counts
    "legal": ("GHL_PUBLISHER_NAME", "GHL_SUPPORT_EMAIL"),   # special-cased in status(): values must be usable
    "openai": ("OPENAI_API_KEY",),
    "anthropic": ("ANTHROPIC_API_KEY",),
    "gemini": ("GEMINI_API_KEY",),
    "perplexity": ("PERPLEXITY_API_KEY",),
    "token_key": ("GHL_TOKEN_KEY",),
    "cron": ("GHL_CRON_SECRET",),
}


# HighLevel's published Ed25519 webhook keys (SPKI DER, base64), new first, then current.
# New: signs from 21 Dec 2026 07:30 UTC. Current: signs until then. Source: marketplace.gohighlevel.com/docs/webhook/WebhookIntegrationGuide
PUBLISHED_ED25519_KEYS = (
    "MCowBQYDK2VwAyEAzhX2Zu2n99HuGVhwjXS13e9gkypdaI/p6YN8XLpFLOY=",
    "MCowBQYDK2VwAyEAi2HR1srL4o18O8BRa7gVJY7G7bupbN3H9AwJrHCDiOg=",
)


def _str(name, default=""):
    return (os.environ.get(name) or default).strip()


def _num(name, default, cast=float):
    try:
        return cast(_str(name) or default)
    except ValueError:
        return cast(default)


def _money(name, default, positive=False):
    """A finite USD amount from env (>= 0, or > 0 when positive); anything else falls back to the default."""
    try:
        v = float(_str(name) or default)
    except ValueError:
        return float(default)
    if v != v or v in (float("inf"), float("-inf")) or v < 0 or (positive and v == 0):
        return float(default)
    return v


def _count(name, default, maximum=None):
    """An integer >= 1 from env (<= maximum when given); anything else falls back to the default."""
    try:
        v = int(_str(name) or default)
    except ValueError:
        return int(default)
    return int(default) if v < 1 or (maximum is not None and v > maximum) else v


# Default USD per call, search included. Public list prices checked 4 Dec 2026; reconcile with each provider's
# billing after the first live week. Override with GHL_PRICE_<ENGINE>_USD.
#   openai: https://platform.openai.com/docs/pricing  gpt-4o-mini + web_search (low context): search $10 / 1,000 calls
#     = 0.0100, a fixed 8,000 input tokens at $0.15 / 1M = 0.0012, ~450 output tokens at $0.60 / 1M = 0.0003 -> 0.012
#   gemini: https://ai.google.dev/gemini-api/docs/pricing  gemini-3.5-flash-lite, NO grounding: $0.30 / 1M in,
#     $2.50 / 1M out (thinking counts as output); ~50 in + at most 700 out = 0.000015 + 0.00175 -> 0.002
#   anthropic: https://platform.claude.com/docs/en/about-claude/pricing  claude-haiku-5-5, 1 web search: search $10 / 1,000
#     = 0.0100, ~6,000 result tokens at $0.10 / 1M = 0.0006, ~450 out at $0.50 / 1M = 0.0002 -> 0.011
#   perplexity: Agent API POST /v1/agent, effort "fast" (the documented Sonar replacement,
#     https://docs.perplexity.ai/docs/agent-api/migrate-from-sonar/overview.md). Chat Completions now returns 403 (live, 5 Dec 2026).
#     No flat per-request price is published for "fast": web search tool $0.0025 per call plus tokens
#     (https://docs.perplexity.ai/guides/pricing), so 0.006 stays as the conservative cap-check estimate. The real cost
#     (response usage.cost.total_cost) is recorded when present; reconcile after the first live pilot.
PRICE_DEFAULTS = {"openai": 0.012, "gemini": 0.002, "anthropic": 0.011, "perplexity": 0.006}


def _ed25519_keys():
    """Usable Ed25519 public key objects from GHL_WEBHOOK_ED25519_KEYS (bare base64 SPKI or PEM, comma separated);
    both published keys when the var is blank. Invalid entries are skipped."""
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
    from cryptography.hazmat.primitives.serialization import load_der_public_key, load_pem_public_key
    import base64, re
    raw = _str("GHL_WEBHOOK_ED25519_KEYS")
    entries = []
    if not raw:
        entries = list(PUBLISHED_ED25519_KEYS)
    else:
        for pem in re.findall(r"-----BEGIN PUBLIC KEY-----.*?-----END PUBLIC KEY-----", raw, re.S):
            entries.append(pem)
        raw = re.sub(r"-----BEGIN PUBLIC KEY-----.*?-----END PUBLIC KEY-----", "", raw, flags=re.S)
        entries += [e.strip() for e in raw.split(",") if e.strip()]
    keys = []
    for e in entries:
        try:
            k = load_pem_public_key(e.encode()) if e.startswith("-----BEGIN") else \
                load_der_public_key(base64.b64decode("".join(e.split()), validate=True))
        except Exception:
            continue
        if isinstance(k, Ed25519PublicKey):
            keys.append(k)
    return keys


def legal_usable(name, email):
    """Publisher name and support email are set and safe to print."""
    if not name or "<" in name or ">" in name or any(ord(c) < 32 for c in name):
        return False
    return bool(email) and "@" in email and "." in email.split("@")[-1] and not any(c.isspace() or c in "<>" for c in email)


def get():
    """Snapshot of every setting. Secrets are returned as given ('' when unset); never log or return this dict."""
    return {
        "GHL_CLIENT_ID": _str("GHL_CLIENT_ID"),
        "GHL_CLIENT_SECRET": _str("GHL_CLIENT_SECRET"),
        "GHL_SHARED_SECRET": _str("GHL_SHARED_SECRET"),
        "GHL_WEBHOOK_PUBLIC_KEY": _str("GHL_WEBHOOK_PUBLIC_KEY"),
        "GHL_WEBHOOK_ED25519_KEYS": _ed25519_keys(),
        "GHL_PUBLISHER_NAME": _str("GHL_PUBLISHER_NAME"),
        "GHL_SUPPORT_EMAIL": _str("GHL_SUPPORT_EMAIL"),
        "DATABASE_URL": _str("DATABASE_URL", "sqlite:///ghl-app.db"),
        "GHL_TOKEN_KEY": _str("GHL_TOKEN_KEY"),
        "GHL_CRON_SECRET": _str("GHL_CRON_SECRET"),
        "OPENAI_API_KEY": _str("OPENAI_API_KEY"),
        "ANTHROPIC_API_KEY": _str("ANTHROPIC_API_KEY"),
        "GEMINI_API_KEY": _str("GEMINI_API_KEY"),
        "PERPLEXITY_API_KEY": _str("PERPLEXITY_API_KEY"),
        "GHL_GEMINI_MODEL": _str("GHL_GEMINI_MODEL", "gemini-3.5-flash-lite"),
        "GHL_PRO_PLAN_IDS": _str("GHL_PRO_PLAN_IDS"),
        "GHL_FREE_PLAN_IDS": _str("GHL_FREE_PLAN_IDS"),
        "GHL_FREE_MAX_LOCATIONS": _count("GHL_FREE_MAX_LOCATIONS", 1),
        "GHL_FREE_MAX_PROMPTS": _count("GHL_FREE_MAX_PROMPTS", 3, 10),
        "GHL_FREE_EVERY_WEEKS": _count("GHL_FREE_EVERY_WEEKS", 2),
        # Spend caps (USD per UTC month). GHL_MONTHLY_CAP_USD is the hard global ceiling.
        "GHL_MONTHLY_CAP_USD": _money("GHL_MONTHLY_CAP_USD", 20),
        "GHL_PER_LOCATION_CAP_USD": _money("GHL_PER_LOCATION_CAP_USD", 2.5),
        "GHL_FREE_LOCATION_CAP_USD": _money("GHL_FREE_LOCATION_CAP_USD", 0.3),
        "GHL_FREE_POOL_USD": _money("GHL_FREE_POOL_USD", 3),
        "GHL_PRICE_OPENAI_USD": _money("GHL_PRICE_OPENAI_USD", PRICE_DEFAULTS["openai"], True),
        "GHL_PRICE_GEMINI_USD": _money("GHL_PRICE_GEMINI_USD", PRICE_DEFAULTS["gemini"], True),
        "GHL_PRICE_ANTHROPIC_USD": _money("GHL_PRICE_ANTHROPIC_USD", PRICE_DEFAULTS["anthropic"], True),
        "GHL_PRICE_PERPLEXITY_USD": _money("GHL_PRICE_PERPLEXITY_USD", PRICE_DEFAULTS["perplexity"], True),
        "GHL_WEBHOOK_MAX_AGE": _count("GHL_WEBHOOK_MAX_AGE", 300),      # seconds; an older (or future-dated) webhook timestamp is refused
        "GHL_TRIAL_MAX_LOCATIONS": _num("GHL_TRIAL_MAX_LOCATIONS", "3", int),
        "PORT": _num("PORT", "8080", int),
        "GHL_FRAME_ANCESTORS": _str("GHL_FRAME_ANCESTORS"),
        "GHL_APP_ENABLED": _str("GHL_APP_ENABLED", "0") in ("1", "true", "yes"),
        # Pro v1.1 (white-label report, workflow events and action, site check). Off by default: off means v1.0.0 only.
        "GHL_PRO_V11_ENABLED": _str("GHL_PRO_V11_ENABLED", "0").lower() in ("1", "true", "yes"),
        "GHL_PUBLIC_URL": _str("GHL_PUBLIC_URL").rstrip("/"),
        "GHL_WORKFLOW_SECRET": _str("GHL_WORKFLOW_SECRET"),
        "GHL_EVENT_SIGNING_SECRET": _str("GHL_EVENT_SIGNING_SECRET"),
        "GHL_EVENT_DROP_POINTS": _count("GHL_EVENT_DROP_POINTS", 20, 100),
        "GHL_SMTP_HOST": _str("GHL_SMTP_HOST"),
        "GHL_SMTP_PORT": _count("GHL_SMTP_PORT", 587, 65535),
        "GHL_SMTP_USER": _str("GHL_SMTP_USER"),
        "GHL_SMTP_PASSWORD": _str("GHL_SMTP_PASSWORD"),
        "GHL_MAIL_FROM": _str("GHL_MAIL_FROM"),
    }


def status(feature):
    """'configured' or 'not_configured' for one feature in FEATURES."""
    cfg = get()
    if feature == "webhooks":
        return CONFIGURED if cfg["GHL_WEBHOOK_ED25519_KEYS"] or cfg["GHL_WEBHOOK_PUBLIC_KEY"] else NOT_CONFIGURED
    if feature == "legal":
        return CONFIGURED if legal_usable(cfg["GHL_PUBLISHER_NAME"], cfg["GHL_SUPPORT_EMAIL"]) else NOT_CONFIGURED
    return CONFIGURED if all(cfg[k] for k in FEATURES[feature]) else NOT_CONFIGURED


def all_status():
    return {f: status(f) for f in FEATURES}


DEFAULT_FRAME_ANCESTORS = "https:"


def frame_ancestors():
    """CSP frame-ancestors source list from GHL_FRAME_ANCESTORS. A value that could weaken or break the header
    (';', a newline or other control character, 'unsafe-*', a bare '*') is ignored and the default is used."""
    v = _str("GHL_FRAME_ANCESTORS")
    if not v:
        return DEFAULT_FRAME_ANCESTORS
    low = v.lower()
    if ";" in v or any(ord(c) < 32 or ord(c) == 127 for c in v) or "'unsafe-" in low \
            or "*" in v.split():
        return DEFAULT_FRAME_ANCESTORS
    return " ".join(v.split())
