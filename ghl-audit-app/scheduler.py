"""The scheduler job, run by POST /cron/tick (an external timer posts every 5 minutes; see deploy/scheduler/).
Two jobs, each in its own try/except so a crash in one never stops the other: renew tokens that expire soon, and retry unposted
charges (bounded). Plus one operator notice per location that needs a reconnect. Nothing here calls an AI engine.
Single instance: a lease row in SQLite, taken by one conditional UPDATE; a second caller does nothing.
Errors are counted and logged by exception type only; the status row holds counts and a last error type, never a token."""
import datetime, logging, secrets

import config, netguard, service

log = logging.getLogger("audit.scheduler")

LEASE = "tick"
LEASE_TTL = 600             # seconds


def _notify_default(url, payload):
    return netguard.post_json(url, payload)


def tick(store, installs, crm, now, notify=_notify_default):
    cfg = config.get()
    holder = secrets.token_hex(8)
    if not store.acquire_lease(LEASE, holder, now, LEASE_TTL):
        return {"ran": False, "reason": "lease_held"}
    out = {"renewed": 0, "failed": 0, "retried": 0, "charged": 0, "errors": 0}
    last_error = None
    try:
        try:
            rep = installs.refresh_due_report(cfg["REFRESH_AHEAD"], now)
            out["renewed"], out["failed"] = rep["renewed"], rep["failed"]
        except Exception as e:      # noqa: BLE001
            out["errors"] += 1
            last_error = type(e).__name__
            log.warning("scheduler: refresh job failed: %s", last_error)
        try:
            _notices(store, cfg, notify)
        except Exception as e:      # noqa: BLE001
            out["errors"] += 1
            last_error = type(e).__name__
            log.warning("scheduler: notice job failed: %s", last_error)
        try:
            out["retried"], out["charged"] = service.retry_charges(store, crm, now)
        except Exception as e:      # noqa: BLE001
            out["errors"] += 1
            last_error = type(e).__name__
            log.warning("scheduler: charge job failed: %s", last_error)
        at_iso = datetime.datetime.fromtimestamp(now, datetime.timezone.utc).isoformat()
        try:
            store.save_status(LEASE, now, at_iso, out["renewed"], out["failed"], out["retried"], out["charged"], out["errors"], last_error)
        except Exception as e:      # noqa: BLE001
            log.warning("scheduler: status not saved: %s", type(e).__name__)
        return {"ran": True, **out, "last_error": last_error}
    finally:
        store.release_lease(LEASE, holder)


def _notices(store, cfg, notify):
    """One operator notice per needs_reconnect transition (flag in SQLite). Without AUDIT_ALERT_WEBHOOK_URL the flag is still set.
    The body carries the event and the location id only. A delivery failure is swallowed and not repeated."""
    for loc in store.unnotified_reconnects():
        if not store.claim_reconnect_notice(loc):
            continue
        url = cfg["ALERT_WEBHOOK_URL"]
        if not url:
            continue
        try:
            notify(url, {"event": "needs_reconnect", "location_id": loc})
        except Exception as e:      # noqa: BLE001
            log.warning("scheduler: operator notice not delivered: %s", type(e).__name__)


def status(store):
    """Counts and times only."""
    r = store.get_status(LEASE)
    if not r:
        return {"last_run": None}
    return {"last_run": r["last_run_at"], "renewed": r["renewed"], "failed": r["failed"], "retried": r["retried"],
            "charged": r["charged"], "errors": r["errors"], "last_error": r["last_error"]}
