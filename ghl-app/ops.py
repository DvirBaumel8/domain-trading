"""Operator check of the deployed commit (CR-ghl-app2-compliance part C, 13 Dec 2026).

GET /api/ops/version with header Authorization: Bearer <GHL_CRON_SECRET> -> {"app", "version", "sha"}. The SHA comes from env
GIT_SHA (a Docker build arg, hex only, else "unknown"). No secret set, or any other header, gets the same 404 as an unknown route.
/health is unchanged."""
import hmac, os

import config, legal




def git_sha():
    v = (os.environ.get("GIT_SHA") or "").strip().lower()
    return v if 7 <= len(v) <= 40 and all(c in "0123456789abcdef" for c in v) else "unknown"


def version(req):
    secret = config.get()["GHL_CRON_SECRET"]
    got = (req.headers.get("Authorization", "") if req.headers else "") or ""
    if not secret or not hmac.compare_digest(got.encode(), ("Bearer " + secret).encode()):
        return 404, {"error": {"code": "not_found", "message": "No such route", "details": {}}}
    return 200, {"app": legal.APP_NAME, "version": config.VERSION, "sha": git_sha()}


def register(routes):
    routes[("GET", "/api/ops/version")] = version
