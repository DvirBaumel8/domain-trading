"""The scheduler job, run by POST /cron/tick (an external timer posts every 5 minutes; see deploy/scheduler/).
Two jobs, each in its own try/except so a crash in one never stops the other: renew tokens that expire soon, and retry unposted
charges (bounded). Plus one operator notice per location that needs a reconnect. Nothing here calls an AI engine.
Single instance: a lease row in SQLite, taken by one conditional UPDATE; a second caller does nothing.
Errors are counted and logged by exception type only; the status row holds counts and a last error type, never a token."""
import datetime, logging, secrets

import _libpath  # noqa: F401
import opslog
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
            opslog.log("scheduler_job_failed", "warning", logger=log.name, job="refresh", error=last_error,
                       message=f"scheduler: refresh job failed: {last_error}")
        try:
            _notices(store, cfg, notify)
        except Exception as e:      # noqa: BLE001
            out["errors"] += 1
            last_error = type(e).__name__
            opslog.log("scheduler_job_failed", "warning", logger=log.name, job="notice", error=last_error,
                       message=f"scheduler: notice job failed: {last_error}")
        try:
            out["retried"], out["charged"] = service.retry_charges(store, crm, now)
        except Exception as e:      # noqa: BLE001
            out["errors"] += 1
            last_error = type(e).__name__
            opslog.log("scheduler_job_failed", "warning", logger=log.name, job="charge", error=last_error,
                       message=f"scheduler: charge job failed: {last_error}")
        try:
            _alerts(store, cfg, now, notify)
        except Exception as e:      # noqa: BLE001
            out["errors"] += 1
            last_error = type(e).__name__
            opslog.log("scheduler_job_failed", "warning", logger=log.name, job="alert", error=last_error,
                       message=f"scheduler: alert job failed: {last_error}")
        at_iso = datetime.datetime.fromtimestamp(now, datetime.timezone.utc).isoformat()
        try:
            store.save_status(LEASE, now, at_iso, out["renewed"], out["failed"], out["retried"], out["charged"], out["errors"], last_error)
        except Exception as e:      # noqa: BLE001
            opslog.log("scheduler_status_not_saved", "warning", logger=log.name, error=type(e).__name__,
                       message=f"scheduler: status not saved: {type(e).__name__}")
        return {"ran": True, **out, "last_error": last_error}
    finally:
        store.release_lease(LEASE, holder)


class _BadStatus(Exception):
    pass


ALERT_MAX_TRIES = 12        # a failed delivery is tried again on later ticks (5 min, doubling to 1 h), then dropped


def _notices(store, cfg, notify):
    """One operator notice per needs_reconnect transition (flag in SQLite), and one per charge still pending after the retry window.
    Each goes to the outbox; without AUDIT_ALERT_WEBHOOK_URL the flags are still set and nothing is queued.
    The body carries the event and ids only."""
    url = cfg["ALERT_WEBHOOK_URL"]
    for loc in store.unnotified_reconnects():
        if store.claim_reconnect_notice(loc) and url:
            store.enqueue_alert({"event": "needs_reconnect", "location_id": loc})


def _alerts(store, cfg, now, notify):
    url = cfg["ALERT_WEBHOOK_URL"]
    if url:
        for scan_id, loc in service.exhausted_charges(store, now):
            store.enqueue_alert({"event": "charge_unposted", "scan_id": scan_id, "location_id": loc})
    if not url:
        return
    for aid, payload, tries in store.due_alerts(now):
        try:
            code = notify(url, payload)
            if isinstance(code, bool) or not isinstance(code, int) or code >= 300:      # post_json returns the status and never raises on 4xx/5xx
                raise _BadStatus(code)
            store.alert_result(aid, True, now, False)
        except Exception as e:      # noqa: BLE001
            what = f"status {e.args[0]}" if isinstance(e, _BadStatus) and isinstance(e.args[0], int) and not isinstance(e.args[0], bool) \
                else "bad status" if isinstance(e, _BadStatus) else type(e).__name__
            opslog.alert("operator_notice_not_delivered", f"scheduler: operator notice not delivered (try {tries + 1}): {what}", logger=log.name,
                         tries=tries + 1, reason=what)
            store.alert_result(aid, False, now + min(300 * 2 ** tries, 3600), tries + 1 >= ALERT_MAX_TRIES)


def status(store):
    """Counts and times only."""
    r = store.get_status(LEASE)
    if not r:
        return {"last_run": None}
    return {"last_run": r["last_run_at"], "renewed": r["renewed"], "failed": r["failed"], "retried": r["retried"],
            "charged": r["charged"], "errors": r["errors"], "last_error": r["last_error"]}
