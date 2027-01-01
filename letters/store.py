"""Orders in one SQLite file. The only module that knows SQL. Statuses:
draft -> paying -> paid -> sending -> mailed; refunding -> refunded when it was surely not posted; or review (a person must look). A status only changes from the one the caller names.
The same letter to another address is an order of its own. `lead` names the order that pays for it, and until that is paid it is `waiting`."""
import json, sqlite3, threading, time

_SCHEMA = """CREATE TABLE IF NOT EXISTS orders (
  id TEXT PRIMARY KEY, link TEXT UNIQUE NOT NULL, kind TEXT NOT NULL, service TEXT NOT NULL, cents INTEGER NOT NULL,
  details TEXT NOT NULL, status TEXT NOT NULL, payment_id TEXT NOT NULL DEFAULT '', result TEXT NOT NULL DEFAULT '{}',
  created INTEGER NOT NULL, changed INTEGER NOT NULL, sent_at INTEGER NOT NULL DEFAULT 0,
  lead TEXT NOT NULL DEFAULT '', came TEXT NOT NULL DEFAULT '');
CREATE INDEX IF NOT EXISTS orders_status ON orders(status, changed);
CREATE TABLE IF NOT EXISTS files (order_id TEXT PRIMARY KEY, size INTEGER NOT NULL, pdf BLOB NOT NULL);"""


class Store:
    def __init__(self, path, clock=time.time):
        self._db = sqlite3.connect(path, check_same_thread=False, isolation_level=None)
        self._db.row_factory = sqlite3.Row
        self._db.execute("PRAGMA journal_mode=WAL")
        self._db.execute("PRAGMA secure_delete=ON")        # erased addresses do not stay in free pages
        self._db.executescript(_SCHEMA)
        have = [c[1] for c in self._db.execute("PRAGMA table_info(orders)")]
        for column in ("lead", "came"):                # not in a file made before 1 Jan 2027
            if column not in have:
                self._db.execute(f"ALTER TABLE orders ADD COLUMN {column} TEXT NOT NULL DEFAULT ''")
        self._db.execute("CREATE INDEX IF NOT EXISTS orders_lead ON orders(lead) WHERE lead<>''")
        self._lock, self._clock = threading.Lock(), clock

    def _run(self, sql, args=()):
        with self._lock:
            cur = self._db.execute(sql, args)
            return cur.fetchall() if cur.description else cur.rowcount

    def now(self):
        return int(self._clock())

    def add(self, oid, link, kind, service, cents, details, came=""):
        """`came`: the site or the post that sent the customer, like youtube/planet-fitness. Nothing about the person."""
        t = self.now()
        self._run("INSERT INTO orders (id, link, kind, service, cents, details, status, created, changed, came) VALUES (?,?,?,?,?,?,'draft',?,?,?)",
                  (oid, link, kind, service, cents, json.dumps(details), t, t, came))

    def add_copy(self, oid, link, lead, details):
        """The same letter to another address: the same day, price and way to send as the order that pays for it."""
        self._run("INSERT INTO orders (id, link, kind, service, cents, details, status, created, changed, lead, came) VALUES (?,?,?,?,?,?,'waiting',?,?,?,?)",
                  (oid, link, lead["kind"], lead["service"], lead["cents"], json.dumps(details), lead["created"], self.now(), lead["id"], lead["came"]))

    def drop_copy(self, link, lead):
        """Takes one more address out again, before anything is paid."""
        for row in self._run("SELECT id FROM orders WHERE link=? AND lead=? AND status='waiting'", (link, lead["id"])):
            self._run("DELETE FROM files WHERE order_id=?", (row[0],))
            self._run("DELETE FROM orders WHERE id=? AND status='waiting'", (row[0],))

    def together(self, order):
        """Every letter of one payment, the one that pays first. Nearly always one."""
        lead = order["lead"] or order["id"]
        return [self._order(r) for r in self._run("SELECT * FROM orders WHERE id=? UNION ALL SELECT * FROM (SELECT * FROM orders WHERE lead=? ORDER BY rowid)", (lead, lead))]

    def paid(self, oid):
        """paying -> paid, with every letter that waits for this payment: all in one step or none. True when this call made the change."""
        with self._lock:
            self._db.execute("BEGIN IMMEDIATE")
            try:
                won = self._db.execute("UPDATE orders SET status='paid', changed=? WHERE id=? AND status='paying'", (self.now(), oid)).rowcount == 1
                if won:
                    self._db.execute("UPDATE orders SET status='paid', changed=?, payment_id=(SELECT payment_id FROM orders WHERE id=?) WHERE lead=? AND status='waiting'", (self.now(), oid, oid))
                self._db.execute("COMMIT")
            except BaseException:
                self._db.execute("ROLLBACK")
                raise
            return won

    def add_file(self, oid, pdf, room):
        """Keeps a customer's file while all files together stay under `room` bytes. False when there is no room."""
        return self._run("INSERT INTO files (order_id, size, pdf) SELECT ?,?,? WHERE (SELECT COALESCE(SUM(size), 0) FROM files) + ? <= ?",
                         (oid, len(pdf), pdf, len(pdf), room)) == 1

    def file(self, oid):
        rows = self._run("SELECT pdf FROM files WHERE order_id=?", (oid,))
        return bytes(rows[0][0]) if rows else b""

    @staticmethod
    def _order(row):
        d = dict(row)
        d["values"], d["result"] = json.loads(d.pop("details")), json.loads(d["result"])
        return d

    def by_link(self, link):
        rows = self._run("SELECT * FROM orders WHERE link=?", (link,))
        return self._order(rows[0]) if rows else None

    def in_status(self, status, older_than=0):
        return [self._order(r) for r in self._run("SELECT * FROM orders WHERE status=? AND changed<=? ORDER BY changed", (status, self.now() - older_than))]

    def move(self, oid, before, after, payment_id=None, result=None):
        """True when this call made the change. Two callers can never both win."""
        sets, args = ["status=?", "changed=?"], [after, self.now()]
        if payment_id is not None:
            sets.append("payment_id=?"); args.append(payment_id)
        if result is not None:
            sets.append("result=?"); args.append(json.dumps(result))
        return self._run(f"UPDATE orders SET {', '.join(sets)} WHERE id=? AND status=?", (*args, oid, before)) == 1

    def note_result(self, oid, status, result):
        """Adds to the result of an order in `status` without moving it, so the erase clock keeps counting from the move."""
        return self._run("UPDATE orders SET result=? WHERE id=? AND status=?", (json.dumps(result), oid, status)) == 1

    def claim_send(self, oid, cap):
        """paid -> sending, only while fewer than `cap` letters went out in the last 24 hours. One statement, so the cap holds under load."""
        t = self.now()
        return self._run("UPDATE orders SET status='sending', changed=?, sent_at=? WHERE id=? AND status='paid' "
                         "AND (SELECT COUNT(*) FROM orders WHERE sent_at>?) < ?", (t, t, oid, t - 86400, cap)) == 1

    def sold(self, since):
        """(time, kind, status, cents, came, lead) of every letter that was paid. `lead` is empty for the one that pays: count those to count payments."""
        return [tuple(r) for r in self._run("SELECT created, kind, status, cents, came, lead FROM orders WHERE created>? AND status NOT IN ('draft','paying','waiting')", (since,))]

    def drafts_since(self, seconds):
        return self._run("SELECT COUNT(*) FROM orders WHERE created>?", (self.now() - seconds,))[0][0]

    def forget(self, draft_age, mailed_age, file_age, certified_age):
        """Unpaid drafts are deleted; a finished order keeps its price and payment id but loses every name, address, word and file.
        A mailed certified letter keeps them for `certified_age`, because we may have to mail it again. A file goes sooner: `file_age` after it was mailed or refunded. One a person must look at stays until then."""
        t = self.now()
        gone = self._run("DELETE FROM orders WHERE status='draft' AND changed<?", (t - draft_age,))
        gone += self._run("DELETE FROM orders WHERE status='paying' AND changed<?", (t - mailed_age,))
        gone += self._run("DELETE FROM orders WHERE status='waiting' AND lead NOT IN (SELECT id FROM orders WHERE status IN ('draft','paying'))")
        gone += self._run("UPDATE orders SET details='{}' WHERE status IN ('mailed','refunded','review') AND details<>'{}' "
                          "AND changed < CASE WHEN status='mailed' AND service LIKE 'certified%' THEN ? ELSE ? END", (t - certified_age, t - mailed_age))
        self._run("DELETE FROM files WHERE order_id NOT IN (SELECT id FROM orders WHERE details<>'{}') OR order_id IN "
                  "(SELECT id FROM orders WHERE status IN ('mailed','refunded') AND changed<? AND COALESCE(json_extract(result, '$.again'), '')<>'asked')", (t - file_age,))
        return gone
