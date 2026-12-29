"""What happens to an order. Money first, then exactly one letter. No HTTP pages and no SQL here."""
import datetime, secrets

import _libpath  # noqa: F401
import opslog

import config
import letter
import upload
from vendors import Refused, Unclear

DRAFT_AGE, MAILED_AGE, FILE_AGE = 86400, 30 * 86400, 86400      # a file may hold a Social Security number: gone a day after it is mailed
RETRY_AFTER, RETRY_UNTIL = 600, 20 * 3600       # the printer remembers an order id for 24 hours; we stop asking well before that
TRACK_FOR = 4 * 86400       # Lob: certified tracking "available immediately, or as late as 3 days after sending"


class Busy(Exception):
    pass


class Service:
    def __init__(self, cfg, store, payments, printer):
        self.cfg, self.store, self.payments, self.printer = cfg, store, payments, printer

    def draft(self, kind, raw, pdf=None):
        """(order link, values, errors)"""
        values, errors = letter.clean(kind, raw, self.store.now())
        service = raw.get("service", "")
        if service not in config.prices(kind):
            errors["service"] = "Please choose how to send the letter."
        cents = config.prices(kind).get(service, 0)
        if letter.takes_file(kind) and not errors:
            values["pages"], problem = upload.check(pdf)
            if problem:
                errors["file"] = problem
            cents += config.EXTRA_PAGE * (values["pages"] - 1)
        if errors:
            return "", values, errors
        if self.store.drafts_since(3600) >= self.cfg.hourly_drafts:
            opslog.log("draft_limit_reached", "warning")
            raise Busy()
        link = secrets.token_urlsafe(24)
        oid = secrets.token_hex(12)
        if pdf and letter.takes_file(kind) and not self.store.add_file(oid, pdf, self.cfg.files_mb * 1_000_000):
            opslog.log("no_room_for_files", "warning")
            raise Busy()
        self.store.add(oid, link, kind, service, cents, values)
        return link, values, {}

    def pdf(self, order, preview):
        if letter.takes_file(order["kind"]):
            return self.store.file(order["id"])
        # The day the draft was made, US Pacific: a retry prints the same letter, and no letter carries tomorrow's date.
        day = datetime.datetime.fromtimestamp(order["created"], datetime.timezone(datetime.timedelta(hours=-8)))
        return letter.FPDFLetter(order["kind"], order["values"], day, preview).bytes

    def pay(self, order):
        """Address where the customer pays, or '' when there is nothing to pay any more."""
        if order["status"] not in ("draft", "paying"):
            return ""
        if order["status"] == "paying" and self._settle(order):     # paid in another tab: never take a second payment
            return ""
        if self.late(order):
            return ""
        if len(self.store.in_status("paid")) >= self.cfg.daily_letters:     # paid letters already wait for tomorrow: take no more money
            opslog.log("day_is_full", "warning")
            raise Busy()
        page = f"{self.cfg.base_url}/order/{order['link']}"
        payment_id, url = self.payments.create(order, page + "/paid", page)
        return url if self.store.move(order["id"], order["status"], "paying", payment_id=payment_id) else ""

    def late(self, order):
        """The law's last day is too close: take no money, post nothing."""
        return letter.late(order["kind"], order["values"], self.store.now())

    def _settle(self, order):
        """paying -> paid when the money is already there."""
        if not self.payments.lookup(order):
            return False
        self.store.move(order["id"], "paying", "paid")
        return True

    def paid(self, order):
        """The customer came back from paying. The return address proves nothing: the payment company is asked."""
        if order["status"] != "paying" or self.late(order):
            return
        try:
            if not self.payments.capture(order):
                return
        except (Unclear, Refused) as e:
            opslog.log("capture_not_confirmed", "warning", order=order["id"], reason=str(e))
            return                                  # `tick` asks again
        self.store.move(order["id"], "paying", "paid")
        self.send(order)

    def send(self, order):
        """Posts a paid order once. Only the caller that wins the claim talks to the printer."""
        if self.late(order):
            self._refund(order, "the last day to mail has passed", "paid")
        elif self.store.claim_send(order["id"], self.cfg.daily_letters):
            self._post(order)
        else:
            opslog.log("letter_waits", "warning", order=order["id"])

    def _post(self, order, again=False):
        """The one place that reaches the printer. `again`: an earlier try had no clear answer, so a no now proves nothing about that one."""
        if letter.takes_file(order["kind"]) and not self.store.file(order["id"]):
            return self._stop(order, "the customer's file is missing", again)
        try:
            result = self.printer.post(order, self.pdf(order, preview=False))
        except Unclear as e:
            opslog.log("printer_unclear", "warning", order=order["id"], reason=str(e))      # stays `sending`; same id is asked again
        except Refused as e:
            self._stop(order, str(e), again)
        else:
            self.store.move(order["id"], "sending", "mailed", result=result)

    def _stop(self, order, reason, again):
        return self._review(order, reason) if again else self._refund(order, reason, "sending")

    def _refund(self, order, reason, was):
        """The letter was surely not posted: the customer gets the whole payment back, without waiting for a person."""
        if self.store.move(order["id"], was, "refunding", result={"reason": reason}):
            opslog.alert("letter_refund_started", "A paid letter was not posted and is refunded", order=order["id"], reason=reason)
            self._pay_back(order)

    def _pay_back(self, order):
        try:
            self.payments.refund(order)
        except Unclear as e:
            opslog.log("refund_unclear", "warning", order=order["id"], reason=str(e))       # `tick` asks again
        except Refused as e:
            self._review(order, str(e), "refunding")
        else:
            self.store.move(order["id"], "refunding", "refunded")

    def _review(self, order, reason, was="sending"):
        if self.store.move(order["id"], was, "review", result={"reason": reason}):
            opslog.alert("letter_needs_a_person", "A paid letter was not posted", order=order["id"], reason=reason)

    def tick(self):
        """Every few minutes: finish what stopped halfway, then erase old personal details."""
        for order in self.store.in_status("paying", RETRY_AFTER):
            try:
                self._settle(order)
            except (Unclear, Refused) as e:
                opslog.log("payment_lookup_failed", "warning", order=order["id"], reason=str(e))
        for order in self.store.in_status("sending", RETRY_AFTER):
            if self.store.now() - order["sent_at"] > RETRY_UNTIL:
                self._review(order, "no clear answer from the printer")
            else:
                self._post(order, again=True)
        for order in self.store.in_status("refunding", RETRY_AFTER):
            self._pay_back(order)
        for order in self.store.in_status("paid"):
            self.send(order)
        self._track()
        return self.store.forget(DRAFT_AGE, MAILED_AGE, FILE_AGE)

    def _track(self):
        """Certified letters mailed without a tracking number ask the printer again, for up to 4 days."""
        for order in self.store.in_status("mailed"):
            result = order["result"]
            if (not config.SERVICES[order["service"]]["extra"] or result.get("tracking") or not result.get("letter_id", "").startswith("ltr_")
                    or self.store.now() - order["sent_at"] > TRACK_FOR):
                continue
            try:
                number = self.printer.tracking(result["letter_id"])
            except (Unclear, Refused) as e:
                opslog.log("tracking_lookup_failed", "warning", order=order["id"], reason=str(e))
                continue
            if number:
                self.store.note_result(order["id"], "mailed", {**result, "tracking": number})
