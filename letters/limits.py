"""How much one address may do, so that one person or program cannot shut the others out. In memory only and gone at a restart: no address is stored."""
import contextlib, ipaddress, threading, time

DRAFTS, UPLOADS, PAYS, VIEWS, STATS, MESSAGES, ALL_MESSAGES = (40, 3600), (15, 3600), (40, 3600), (600, 3600), (60, 3600), (5, 3600), (30, 86400)      # the last one: our email company sends 100 a day for free, and customers' tracking numbers come first      # so many, in so many seconds
# AI assistants: many people come from the few addresses of one company, so an address has more room, and all of them together have an end, below the site's own (`LETTERS_HOURLY_DRAFTS`).
ASSISTANT, ASSISTANTS, ASSISTANT_DRAFTS, ASSISTANTS_DRAFTS = (120, 60), (600, 60), (100, 3600), (300, 3600)
AT_ONCE = 2                 # uploads of one address at the same moment
_MANY = 50_000              # addresses remembered before the old ones are dropped


def _who(address):
    """One home has one IPv4 address, but a whole /64 of IPv6 addresses."""
    try:
        ip = ipaddress.ip_address(address)
    except ValueError:
        return "?"
    return str(ipaddress.ip_network((ip, 64), strict=False)) if ip.version == 6 else str(ip)


class Limits:
    def __init__(self, clock=time.monotonic):
        self._clock, self._lock, self._hits, self._open = clock, threading.Lock(), {}, {}

    def ok(self, what, address, rule):
        """Counts one try. False when this address had its share."""
        most, seconds = rule
        now, key = self._clock(), (what, _who(address))
        with self._lock:
            if len(self._hits) > _MANY:
                self._hits = {k: t for k, t in self._hits.items() if now - t[-1] < 3600}
            recent = [t for t in self._hits.get(key, ()) if now - t < seconds]
            if len(recent) >= most:
                return False
            self._hits[key] = [*recent, now]
            return True

    @contextlib.contextmanager
    def one_of(self, address, most=AT_ONCE):
        """True while this address has fewer than `most` of these open."""
        who = _who(address)
        with self._lock:
            free = self._open.get(who, 0) < most
            if free:
                self._open[who] = self._open.get(who, 0) + 1
        try:
            yield free
        finally:
            if free:
                with self._lock:
                    self._open[who] -= 1
                    if not self._open[who]:
                        del self._open[who]
