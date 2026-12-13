"""The scheduler tick (POST /cron/tick from an external timer every 5 minutes; see deploy/scheduler/).
Phase 1a: renews tokens that expire soon and deletes checks older than 90 days. The daily check job and the trigger
delivery arrive in phase 1b behind HEALTH_DAILY and HEALTH_TRIGGERS. Single instance: a lease row in SQLite.
Errors are logged by exception type only; the status row holds counts and a last error type, never a token."""
import datetime, logging, secrets

import _libpath  # noqa: F401
import opslog
import config

log = logging.getLogger("health.scheduler")
LEASE = "tick"
LEASE_TTL = 600
RETENTION_DAYS = 90


def tick(store, installs, now):
    cfg = config.get()
    holder = secrets.token_hex(8)
    if not store.acquire_lease(LEASE, holder, now, LEASE_TTL):
        return {"ran": False, "reason": "lease_held"}
    out = {"renewed": 0, "failed": 0, "errors": 0}
    last_error = None
    try:
        try:
            rep = installs.refresh_due_report(cfg["REFRESH_AHEAD"], now)
            out["renewed"], out["failed"] = rep["renewed"], rep["failed"]
        except Exception as e:      # noqa: BLE001
            out["errors"] += 1
            last_error = type(e).__name__
            opslog.log("scheduler_job_failed", "warning", logger=log.name, job="refresh", error=last_error,
                       message=f"scheduler: refresh job failed: {last_error}")
        try:
            cutoff = datetime.datetime.fromtimestamp(now - RETENTION_DAYS * 86400, datetime.timezone.utc).isoformat()
            store.purge_checks(cutoff)
        except Exception as e:      # noqa: BLE001
            out["errors"] += 1
            last_error = type(e).__name__
            opslog.log("scheduler_job_failed", "warning", logger=log.name, job="retention", error=last_error,
                       message=f"scheduler: retention job failed: {last_error}")
        at_iso = datetime.datetime.fromtimestamp(now, datetime.timezone.utc).isoformat()
        try:
            store.save_status(LEASE, now, at_iso, out["renewed"], out["failed"], out["errors"], last_error)
        except Exception as e:      # noqa: BLE001
            opslog.log("scheduler_status_not_saved", "warning", logger=log.name, error=type(e).__name__,
                       message=f"scheduler: status not saved: {type(e).__name__}")
        return {"ran": True, **out, "last_error": last_error}
    finally:
        store.release_lease(LEASE, holder)


def status(store):
    r = store.get_status(LEASE)
    if not r:
        return {"last_run": None}
    return {"last_run": r["last_run_at"], "renewed": r["renewed"], "failed": r["failed"], "errors": r["errors"], "last_error": r["last_error"]}
