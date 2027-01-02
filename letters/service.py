"""What happens to an order. Money first, then exactly one letter. No HTTP pages and no SQL here."""
import contextlib, hashlib, os, secrets, shutil, threading

import _libpath  # noqa: F401
import opslog

import addresses
import config
import letter
import upload
from vendors import Declined, Held, Refused, Unclear

DRAFT_AGE, MAILED_AGE, CERTIFIED_AGE, FILE_AGE = 86400, 30 * 86400, 65 * 86400, 86400      # a file may hold a Social Security number: gone a day after it is mailed
STUCK, FULL_DAY, LOOK_BACK = 3600, 26 * 3600, 3 * 86400        # what `attention` calls stuck, too long in line, and still news
RETRY_AFTER, RETRY_UNTIL = 600, 20 * 3600       # the printer remembers an order id for 24 hours; we stop asking well before that
TRACK_FOR = 4 * 86400       # Lob: certified tracking "available immediately, or as late as 3 days after sending"


# The second letter (Dvir, 29 Dec 2026): a certified letter that USPS does not show as delivered after 30 days is mailed once more, at our cost.
AGAIN_FROM, AGAIN_UNTIL = 30 * 86400, 60 * 86400
LOW_DISK = 3_000_000_000        # bytes left on the server's disk, which all our sites share
REACHED, IN_TRANSIT = {"delivered", "pickup_available", "returned_to_sender"}, {"mailed", "in_transit", "in_local_area", "processed_for_delivery", "re_routed"}


class Busy(Exception):
    pass


def words_for(news, brand, page, tracking, which=(1, 1)):
    """(subject, text) of one email. No name, no address and no word of the letter: an email can be read on the way. `which`: letter 2 of 3, when one payment was for several."""
    subject, first = {
        "mailed": ("Your letter is on its way to USPS", "Your letter is printed and on its way to USPS."),
        "tracking": ("Your letter is on its way: tracking number", f"Your letter is printed and on its way to USPS.\nUSPS tracking number: {tracking}\nFollow it at https://tools.usps.com/go/TrackConfirmAction?tLabels={tracking}"),
        "refunded": ("We could not mail your letter. Your money is on its way back", f"We could not mail your letter, so we returned {'its price' if which[1] > 1 else 'the whole payment'}, to the way you paid. Your bank may take a few days to show it."),
    }[news]
    if which[1] > 1:
        subject, first = f"{subject} (letter {which[0]} of {which[1]})", f"This is about letter {which[0]} of the {which[1]} in your order.\n\n{first}"
    return subject, f"{first}\n\nYour order page: {page}\nAnyone with this address can open the page, so please keep it to yourself.\n\nA question, or something to tell us about how it went? Just reply.\n\n{brand}\n"


class Service:
    def __init__(self, cfg, store, payments, printer, mail=None, look_up=None):
        self.cfg, self.store, self.payments, self.printer, self.mail, self._look_up = cfg, store, payments, printer, mail, look_up
        self.ticked, self.turned_away, self.broken = store.now(), 0, 0
        self._locks = [threading.RLock() for _ in range(64)]

    @contextlib.contextmanager
    def _alone(self, order):
        """One thing at a time for one order, on what is true now and not when the page was opened. Two tabs, a double click and the five-minute
        work can meet: without this a payment could be taken twice (found by `tests/test_storm.py`). Holds while one process serves the site."""
        with self._locks[int(order["id"][:8], 16) % len(self._locks)]:
            now = self.store.by_link(order["link"])
            yield now or {**order, "status": "gone"}

    def _each(self, status, do, older_than=0):
        """`do(order)` for every order in `status`, each one alone. An order that changed meanwhile is left out, and one that breaks does not stop the others."""
        for order in self.store.in_status(status, older_than):
            try:
                with self._alone(order) as now:
                    if now["status"] == status:
                        do(now)
            except Exception as e:
                self.broken = self.store.now()
                opslog.alert("order_work_failed", "The work on one order broke", order=order["id"], kind=type(e).__name__)

    def _full(self, why):
        """The site itself says "not now" to a customer: a person should know."""
        opslog.log(why, "warning")
        self.turned_away = self.store.now()
        raise Busy()

    def draft(self, kind, raw, files=None, assistant=False, came=""):
        """(order link, values, errors). For our count only: `assistant`, an AI assistant prepared it, and `came`, the site or the post that sent the customer."""
        values, errors = letter.clean(kind, raw, self.store.now())
        if not self.cfg.mails:
            values["email"] = ""
        service, pdf = raw.get("service", ""), b""
        if service not in config.prices(kind):
            errors["service"] = "Please choose how to send the letter."
        cents = config.prices(kind).get(service, 0)
        if letter.takes_file(kind) and not errors:
            pdf, values["pages"], values["made"], problem = upload.prepare(files, self.cfg.convert_url)
            if problem:
                errors["file"] = problem
            cents += config.EXTRA_PAGE * (values["pages"] - 1)
        if errors:
            return "", values, errors
        if self.store.drafts_since(3600) >= self.cfg.hourly_drafts:
            self._full("draft_limit_reached")
        values["doubts"] = addresses.doubts(values, self._look_up, ("from",) if "to" in letter.KINDS[kind] else ("to", "from"))
        if assistant:
            values["assistant"] = True
        link = secrets.token_urlsafe(24)
        oid = secrets.token_hex(12)
        if pdf and letter.takes_file(kind) and not self.store.add_file(oid, pdf, self.cfg.files_mb * 1_000_000):
            self._full("no_room_for_files")
        before = self.store.by_link(raw.get("with", ""))
        self.store.add(oid, link, kind, service, cents, values, "assistant" if assistant else (before or {}).get("came") or came)
        # The customer changed a letter that already had more addresses: they come along.
        if before and before["status"] == "draft" and before["kind"] == kind:
            now = self.store.by_link(link)
            for copy in self.store.together(before)[1:]:
                self._also(now, copy["values"])
        return link, values, {}

    def also(self, order, raw):
        """The same letter to one more address, in the same payment. (values, errors) of that address."""
        with self._alone(order) as order:
            return self._also(order, raw)

    def _also(self, order, raw):
        there = self.store.together(order)
        if order["status"] != "draft" or order["lead"] or order["kind"] not in config.SEVERAL or len(there) >= config.MOST_ADDRESSES:
            return {}, {}
        given = {k: str(raw.get(k, "")) for k in letter.FIELDS if k.startswith("to_")}
        values, errors = letter.clean(order["kind"], {**order["values"], **given}, self.store.now())
        to, errors = {k: values[k] for k in given}, {k: v for k, v in errors.items() if k in given}
        if not errors and any(letter.address(x["values"], "to") == letter.address(to, "to") for x in there):
            errors["to_line1"] = "This address is already in your order."
        if errors:
            return to, errors
        if self.store.drafts_since(3600) >= self.cfg.hourly_drafts:
            self._full("draft_limit_reached")
        oid = secrets.token_hex(12)
        if letter.takes_file(order["kind"]) and not self.store.add_file(oid, self.store.file(order["id"]), self.cfg.files_mb * 1_000_000):
            self._full("no_room_for_files")
        self.store.add_copy(oid, secrets.token_urlsafe(24), order, {**order["values"], **to, "doubts": addresses.doubts(to, self._look_up, ("to",))})
        return {}, {}

    def without(self, order, link):
        with self._alone(order) as order:
            if order["status"] == "draft":
                self.store.drop_copy(link, order)

    def _bill(self, order):
        """What the payment company sees: one payment for every letter in the order. Nothing can be added once it was asked to take money."""
        there = self.store.together(order)
        return {**order, "cents": sum(x["cents"] for x in there), "letters": len(there)}

    def pdf(self, order, preview):
        if letter.takes_file(order["kind"]):
            return self.store.file(order["id"])
        return letter.FPDFLetter(order["kind"], order["values"], letter.day(order["created"]), preview).bytes      # the day of the draft: a retry prints the same letter

    def record(self, order):
        """What we know about a mailed letter, on one page, with the letter behind it. The customer's own file is not added: they have it."""
        def on(t):
            return letter.written(letter.day(t))
        first = order["result"].get("first")
        v, extra = order["values"], config.SERVICES[order["service"]]["extra"]
        number = order["result"].get("tracking")
        rows = [("From", ", ".join(letter.address(v, "from"))), ("To", ", ".join(letter.address(v, "to"))), ("Sent by", config.SERVICES[order["service"]]["label"]),
                ("Given to the printer, which hands it to USPS", on(order["result"]["again_at"] if first else order["sent_at"]))]
        if first:
            rows.append(("First letter", f"The same letter was given to the printer on {on(first['sent_at'])}, tracking number {first['tracking'] or 'not known'}. USPS showed no delivery, so it was mailed again."))
        if extra:
            rows.append(("USPS tracking number", f"{number}. See each step and the delivery day on usps.com." if number else "Not here yet. It comes within 3 days: save this record again then."))
        rows.append(("What this record shows", f"{self.cfg.brand} printed the letter and passed it on for mailing. The day it was mailed and the day it arrived are shown by USPS, under the tracking number."
                     if extra else "The letter was printed and passed on for mailing. Regular mail has no tracking, so this does not show that it arrived."))
        rows.append(("The letter", f"Your own file, {v['pages']} page(s). Keep it with this record." if letter.takes_file(order["kind"]) else "On the next page, word for word."))
        if not self.cfg.live:
            rows.insert(0, ("Demo", "Nothing was printed or mailed. This page only shows what a record looks like."))
        made = letter.FPDFLetter(order["kind"], v, letter.day(order["created"]), True, (f"{self.cfg.brand}: record of a mailed letter", rows))
        return made.bytes

    def pay(self, order, card=True):
        """Address where the customer pays, or '' when there is nothing to pay any more."""
        with self._alone(order) as order:
            return self._pay(order, card)

    def _pay(self, order, card):
        if order["status"] not in ("draft", "paying"):
            return ""
        try:
            if order["status"] == "paying" and self._settle(order):     # paid in another tab: never take a second payment
                return ""
        except Held:
            return ""
        if self.late(order):
            return ""
        bill = self._bill(order)
        if len(self.store.in_status("paid")) + bill["letters"] > self.cfg.daily_letters:     # the line would be longer than tomorrow: take no more money
            self._full("day_is_full")
        page = f"{self.cfg.base_url}/order/{order['link']}"
        payment_id, url = self.payments.create(bill, page + "/paid", page, card)
        return url if self.store.move(order["id"], order["status"], "paying", payment_id=payment_id, result={}) else ""

    def late(self, order):
        """The law's last day is too close: take no money, post nothing."""
        return letter.late(order["kind"], order["values"], self.store.now())

    def _settle(self, order):
        """paying -> paid when the money is already there. Raises Held while PayPal still keeps it, and the order page then offers no second payment."""
        try:
            if not self.payments.lookup(self._bill(order)):
                if order["result"].get("held"):         # PayPal gave it back to the customer
                    self.store.note_result(order["id"], "paying", {})
                return False
        except Held as e:
            self._held(order, str(e))
            raise
        self.store.paid(order["id"])
        return True

    def _held(self, order, reason):
        if not order["result"].get("held"):
            opslog.alert("payment_is_held", "PayPal keeps a customer's payment and has not released it", order=order["id"], reason=reason)
            self.store.note_result(order["id"], "paying", {"held": self.store.now()})

    def paid(self, order):
        """The customer came back from paying. The return address proves nothing: the payment company is asked."""
        with self._alone(order) as order:
            self._paid(order)
        for copy in self.store.together(order)[1:]:         # after the lock of the first one: nobody ever holds two
            with self._alone(copy) as now:
                if now["status"] == "paid":
                    self.send(now)

    def _paid(self, order):
        if order["status"] != "paying" or self.late(order):
            return
        try:
            if not self.payments.capture(self._bill(order)):
                return
        except Declined:
            opslog.log("card_declined", "info", order=order["id"])
            self.store.note_result(order["id"], "paying", {"declined": True})
            return
        except Held as e:
            self._held(order, str(e))
            return
        except (Unclear, Refused) as e:
            opslog.log("capture_not_confirmed", "warning", order=order["id"], reason=str(e))
            return                                  # `tick` asks again
        self.store.paid(order["id"])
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
        """The letter was surely not posted: the customer gets its whole price back, without waiting for a person."""
        if self.store.move(order["id"], was, "refunding", result={"reason": reason}):
            opslog.alert("letter_refund_started", "A paid letter was not posted and is refunded", order=order["id"], reason=reason)
            self._pay_back(order)

    def _pay_back(self, order):
        try:
            self.payments.refund({**order, "share": len(self.store.together(order)) > 1})       # one of several letters: only its own price goes back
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
        self._each("paying", self._look_for_money, RETRY_AFTER)
        self._each("sending", self._ask_printer, RETRY_AFTER)
        self._each("refunding", self._pay_back, RETRY_AFTER)
        self._each("paid", self.send)
        self._each("mailed", self._finish_again)
        self._each("mailed", self._track)
        self._each("mailed", self._tell)
        self._each("refunded", self._tell)
        gone = self.store.forget(DRAFT_AGE, MAILED_AGE, FILE_AGE, CERTIFIED_AGE)
        self.ticked = self.store.now()
        return gone

    def _look_for_money(self, order):
        try:
            self._settle(order)
        except (Unclear, Refused) as e:
            opslog.log("payment_lookup_failed", "warning", order=order["id"], reason=str(e))

    def _ask_printer(self, order):
        if self.store.now() - order["sent_at"] > RETRY_UNTIL:
            self._review(order, "no clear answer from the printer")
        else:
            self._post(order, again=True)

    def _finish_again(self, order):
        if order["result"].get("again") == "asked" and self.store.now() - order["result"]["again_at"] > RETRY_AFTER:
            self._post_again(order)

    def attention(self):
        """What a person should look at, as {code: since}; empty when all is well. Public on /health, so no order, name or number is in it.
        An order in `review` counts until its details are erased; an automatic refund and a refused email are news for 3 days."""
        now, found = self.store.now(), []
        old = lambda o: now - o["changed"]
        found += [("order_needs_a_person", o["changed"]) for o in self.store.in_status("review") if o["values"]]
        found += [("order_is_stuck", o["changed"]) for s in ("sending", "refunding") for o in self.store.in_status(s, STUCK)]
        found += [("paid_letter_waits_too_long", o["changed"]) for o in self.store.in_status("paid", FULL_DAY)]
        found += [("letter_was_refunded", o["changed"]) for o in self.store.in_status("refunded") if old(o) < LOOK_BACK]
        for o in self.store.in_status("mailed"):
            if o["result"].get("again") == "person" and o["values"]:
                found.append(("second_letter_needs_a_person", o["result"].get("person_at", o["changed"])))
        found += [("email_was_refused", o["result"]["email_refused"]) for s in ("mailed", "refunded") for o in self.store.in_status(s)
                  if now - o["result"].get("email_refused", 0) < LOOK_BACK]
        found += [("payment_is_held", o["result"]["held"]) for o in self.store.in_status("paying") if o["result"].get("held")]
        if self.turned_away and now - self.turned_away < 86400:
            found.append(("customers_turned_away", self.turned_away))
        if self.broken and now - self.broken < 86400:
            found.append(("order_work_failed", self.broken))
        if self.cfg.db != ":memory:" and shutil.disk_usage(os.path.dirname(self.cfg.db) or ".").free < LOW_DISK:
            found.append(("disk_almost_full", now))
        if now - self.ticked > STUCK:
            found.append(("background_work_stopped", self.ticked))
        first = {}
        for code, since in found:
            first[code] = max(since, first.get(code, 0))         # the newest one, so a reader sees that something new happened
        return first

    def second(self, order):
        """Where the promise of a second letter stands: "" not part of it, "wait", "open", or what came of asking ("asked", "mailed", "reached", "person")."""
        if order["status"] != "mailed" or not config.SERVICES[order["service"]]["extra"] or not order["values"]:
            return ""
        age = self.store.now() - order["sent_at"]
        return order["result"].get("again") or ("wait" if age < AGAIN_FROM else "open" if age < AGAIN_UNTIL else "")

    def again(self, order, files=None):
        """The customer says it never arrived. The printer's copy of the USPS steps decides, and the second letter goes at once. Returns what is
        wrong with the file, or ''. A customer's own file was erased long ago, so they add it again, with no more pages than they paid for."""
        with self._alone(order) as order:
            return self._again(order, files)

    def _again(self, order, files):
        if self.second(order) != "open":
            return ""
        try:
            steps = self.printer.seen(order["result"].get("letter_id", ""))
        except (Unclear, Refused) as e:
            opslog.log("tracking_lookup_failed", "warning", order=order["id"], reason=str(e))
            raise Busy() from e
        if steps & REACHED:                 # delivered, or refused, not collected or a wrong address: not part of the promise
            self.store.note_result(order["id"], "mailed", {**order["result"], "again": "reached"})
            return ""
        if not steps & IN_TRANSIT:          # USPS shows nothing at all: a person looks before money is spent
            return self._ask_person(order, "no USPS steps to go by")
        if letter.takes_file(order["kind"]) and not self.store.file(order["id"]):
            pdf, pages, _, problem = upload.prepare(files, self.cfg.convert_url)
            if problem or pages > order["values"]["pages"]:
                return problem or f"Your letter had {order['values']['pages']} page(s). Please choose the same file."
            if not self.store.add_file(order["id"], pdf, self.cfg.files_mb * 1_000_000):
                raise Busy()
            if pages != order["values"]["pages"]:
                return self._ask_person(order, "the second file has fewer pages")
        order["result"] = {**order["result"], "again": "asked", "again_at": self.store.now()}
        self.store.note_result(order["id"], "mailed", order["result"])
        self._post_again(order)
        return ""

    def _post_again(self, order):
        """Prints the second letter. Its own id is the printer's idempotency key, so asking twice never posts two."""
        result = order["result"]
        if self.store.now() - result["again_at"] > RETRY_UNTIL:
            return self._ask_person(order, "no clear answer from the printer")
        try:
            new = self.printer.post({**order, "id": order["id"] + "-2"}, self.pdf(order, preview=False))
        except Unclear as e:
            return opslog.log("printer_unclear", "warning", order=order["id"], reason=str(e))       # `tick` asks again
        except Refused as e:
            return self._ask_person(order, str(e))
        self.store.note_result(order["id"], "mailed", {**result, **new, "again": "mailed", "first": {"tracking": result.get("tracking", ""), "sent_at": order["sent_at"]}})
        opslog.alert("second_letter_mailed", "A certified letter was mailed again at our cost", order=order["id"])

    def _ask_person(self, order, reason):
        self.store.note_result(order["id"], "mailed", {**order["result"], "again": "person", "person_at": self.store.now()})
        opslog.alert("second_letter_needs_a_person", "A customer asked for a second letter", order=order["id"], reason=reason)
        return ""

    def message(self, raw):
        """A visitor wrote to us on the contact page: an email to our own mailbox, never to anybody else, and nothing is kept here. Returns what is wrong, {} when it left."""
        words, answer, about = raw.get("message", "").strip(), raw.get("email", "").strip(), raw.get("about", "")
        errors = {}
        if not words or len(words) > config.MESSAGE:
            errors["message"] = "Please write your message." if not words else f"Up to {config.MESSAGE} characters, please."
        if answer and not letter.is_email(answer):
            errors["email"] = "Please check your email address."
        if errors or raw.get("website"):           # a field no person sees: a program filled it in
            return errors
        label = config.ABOUT.get(about, config.ABOUT["other"])
        key = hashlib.sha256("\n".join((label, answer, words, str(self.store.now() // 86400))).encode()).hexdigest()          # a double click is one message
        self.mail.send(self.cfg.contact, f"From the site: {label}", f"{words}\n\n--\nAbout: {label}\nAnswer to: {answer or 'no answer wanted'}\n", key="message-" + key[:40], answer=answer)
        return {}

    def _tell(self, order):
        """Emails the customer who asked for it: mailed, the tracking number when it comes later, or the money going back. Each once;
        the order page stays the record, so an email that cannot be sent is only logged."""
        result, to = order["result"], order["values"].get("email")
        told = result.get("told", [])
        news = "refunded" if order["status"] == "refunded" else "tracking" if result.get("tracking") else "mailed"
        if not to or not self.mail or news in told or self.store.now() - order["changed"] > TRACK_FOR:
            return
        page = f"{self.cfg.base_url}/order/{order['link']}"
        there = [x["id"] for x in self.store.together(order)]
        try:
            self.mail.send(to, *words_for(news, self.cfg.brand, page, result.get("tracking", ""), (there.index(order["id"]) + 1, len(there))), key=f"{order['id']}-{news}")
        except Unclear as e:
            return opslog.log("email_unclear", "warning", order=order["id"], reason=str(e))       # the next tick asks again; the key stops a second copy
        except Refused as e:
            opslog.log("email_refused", "warning", order=order["id"], reason=str(e))
            result = {**result, "email_refused": self.store.now()}
        self.store.note_result(order["id"], order["status"], {**result, "told": [*told, news]})

    def _track(self, order):
        """A certified letter mailed without a tracking number asks the printer again, for up to 4 days."""
        result = order["result"]
        if (not config.SERVICES[order["service"]]["extra"] or result.get("tracking") or not result.get("letter_id", "").startswith("ltr_")
                or self.store.now() - result.get("again_at", order["sent_at"]) > TRACK_FOR):
            return
        try:
            number = self.printer.tracking(result["letter_id"])
        except (Unclear, Refused) as e:
            return opslog.log("tracking_lookup_failed", "warning", order=order["id"], reason=str(e))
        if number:
            self.store.note_result(order["id"], "mailed", {**result, "tracking": number})
