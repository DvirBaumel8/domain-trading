"""Vetted fetch of a buyer-supplied website (R2-SSRF). No urllib opener, no proxy, no auto-redirects.

Every URL (first and each redirect hop) is checked: scheme, port, userinfo, host form. The host is resolved once per
session, every answer is vetted, and the connection goes to the vetted IP, never to the name. One deadline for all of it.
Any failure raises FetchError(code) with a fixed reason code; nothing here logs or prints."""
import ipaddress
import re
import socket
import ssl
import threading
import time
import urllib.parse

PAGE_CAP = 2_000_000
ROBOTS_CAP = 200_000
MAX_REDIRECTS = 3
TOTAL_SECONDS = 10.0
_HEADER_CAP = 65_536
_REDIRECT_CODES = (301, 302, 303, 307, 308)
# Honest, identifying User-Agents with a public info URL (CR-risk-predeploy crawler polish, Part 2 item 2).
UA_AUDIT = "AnswerTrackerAI/1.0 (+https://check.answertrackerai.com/)"
UA_CRAWLER_CHECK = "AnswerTrackerAI-CrawlerCheck/1.0 (+https://check.answertrackerai.com/tools/ai-crawler-check)"

CODES = ("blocked:scheme", "blocked:port", "blocked:userinfo", "blocked:host", "blocked:address",
         "blocked:redirect_limit", "error:dns", "error:timeout", "error:tls", "error:connect", "error:http",
         "error:unexpected")

_BLOCKED_NETS = [ipaddress.ip_network(n) for n in (
    "0.0.0.0/8", "127.0.0.0/8", "10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16",
    "169.254.0.0/16",       # link-local, includes 169.254.169.254: the cloud metadata address (AWS, Google, Azure, Oracle)
    "192.0.0.0/24",         # includes Oracle's legacy metadata 192.0.0.192
    "100.64.0.0/10",        # carrier-grade NAT
    "224.0.0.0/4", "240.0.0.0/4", "255.255.255.255/32", "198.18.0.0/15",
    "192.0.2.0/24", "198.51.100.0/24", "203.0.113.0/24",
    "::/128", "::1/128", "fc00::/7", "fe80::/10", "ff00::/8", "2001:db8::/32")]


class FetchError(Exception):
    def __init__(self, code):
        super().__init__(code)
        self.code = code


_NAT64 = ipaddress.ip_network("64:ff9b::/96")
_6TO4 = ipaddress.ip_network("2002::/16")


def _embedded_v4(ip):
    """The IPv4 address an IPv6 form carries (mapped, compatible, NAT64, 6to4), or None."""
    if ip.ipv4_mapped is not None:
        return ip.ipv4_mapped
    n = int(ip)
    if n >> 32 == 0 or ip in _NAT64:                    # ::/96 IPv4-compatible, 64:ff9b::/96
        return ipaddress.IPv4Address(n & 0xFFFFFFFF)
    if ip in _6TO4:
        return ipaddress.IPv4Address((n >> 80) & 0xFFFFFFFF)
    return None


def is_blocked_address(text) -> bool:
    """True for any address that must never be fetched: the explicit networks plus the ipaddress properties.
    An IPv6 form that embeds an IPv4 address is judged by that IPv4 (so a mapped public address stays allowed)."""
    try:
        ip = ipaddress.ip_address(str(text).split("%", 1)[0])
    except ValueError:
        return True
    if any(ip in net for net in _BLOCKED_NETS):
        return True
    if isinstance(ip, ipaddress.IPv6Address):
        v4 = _embedded_v4(ip)
        if v4 is not None:
            return is_blocked_address(str(v4))
    return bool(ip.is_private or ip.is_loopback or ip.is_link_local or ip.is_multicast or ip.is_reserved
                or ip.is_unspecified or not ip.is_global)


def parse_url(url):
    """-> (scheme, ascii_host, port, path_and_query). Raises FetchError for scheme, port, userinfo or host form."""
    if not isinstance(url, str) or re.search(r"[\s\\\x00-\x1f\x7f]", url):
        raise FetchError("blocked:host")
    try:
        u = urllib.parse.urlsplit(url)
        scheme = u.scheme.lower()
        if scheme not in ("http", "https"):
            raise FetchError("blocked:scheme")
        if "@" in u.netloc:
            raise FetchError("blocked:userinfo")
        want = 80 if scheme == "http" else 443
        port = u.port
        if port is not None and port != want:
            raise FetchError("blocked:port")
        host = (u.hostname or "").rstrip(".")
    except FetchError:
        raise
    except ValueError:
        raise FetchError("blocked:port") from None
    if not host or ":" in host or "[" in u.netloc:
        raise FetchError("blocked:host")
    try:
        host = host.encode("idna").decode("ascii").lower()
    except UnicodeError:
        raise FetchError("blocked:host") from None
    try:
        socket.inet_aton(host)                          # decimal, hex, octal and short IPv4 spellings
        raise FetchError("blocked:host")
    except OSError:
        pass
    labels = host.split(".")
    if (len(host) > 253 or len(labels) < 2 or not all(re.fullmatch(r"[a-z0-9-]{1,63}", x) for x in labels)
            or re.fullmatch(r"(0x[0-9a-f]*|[0-9]+)", labels[-1])):
        raise FetchError("blocked:host")
    path = u.path or "/"
    if u.query:
        path += "?" + u.query
    return scheme, host, want, path


class _Session:
    def __init__(self, resolver, connector, tls_wrapper, clock, total, ua=UA_AUDIT):
        self.ua = ua
        self.resolver = resolver or _default_resolver
        self.connector = connector or _default_connector
        self.tls_wrapper = tls_wrapper or _default_tls
        self.clock = clock or time.monotonic
        self.deadline = self.clock() + total
        self.pins = {}                                  # host -> vetted ips (or the refusal), resolved once

    def remaining(self):
        left = self.deadline - self.clock()
        if left <= 0:
            raise FetchError("error:timeout")
        return left

    def resolve(self, host, port):
        if host in self.pins:
            got = self.pins[host]
            if isinstance(got, FetchError):
                raise got
            return got
        try:
            self.pins[host] = self._lookup(host, port)
        except FetchError as e:
            self.pins[host] = e
            raise
        return self.pins[host]

    def _lookup(self, host, port):
        box = {}

        def work():
            try:
                box["ips"] = list(self.resolver(host, port))
            except BaseException as e:               # noqa: BLE001 - reported as a code only
                box["err"] = e
        t = threading.Thread(target=work, daemon=True)
        t.start()
        t.join(self.remaining())
        if t.is_alive():
            raise FetchError("error:timeout")
        if "err" in box or not box.get("ips"):
            raise FetchError("error:dns")
        ips = [str(x) for x in box["ips"]]
        if any(is_blocked_address(x) for x in ips):     # one bad answer refuses the whole host
            raise FetchError("blocked:address")
        return ips


def _default_resolver(host, port):
    return [ai[4][0] for ai in socket.getaddrinfo(host, port, type=socket.SOCK_STREAM)]


def _default_connector(ip, port, timeout):
    return socket.create_connection((ip, port), timeout)


def _default_tls(sock, hostname):
    return ssl.create_default_context().wrap_socket(sock, server_hostname=hostname)


def _recv(sock, n, sess):
    st = getattr(sock, "settimeout", None)
    if st:
        st(sess.remaining())
    else:
        sess.remaining()
    return sock.recv(n)


def _read_response(sock, sess, cap):
    """-> (status, headers dict lower-cased, body bytes). Body stops at cap; never raises for size."""
    buf = b""
    while b"\r\n\r\n" not in buf:
        chunk = _recv(sock, 8192, sess)
        if not chunk:
            raise FetchError("error:http")
        buf += chunk
        if len(buf) > _HEADER_CAP and b"\r\n\r\n" not in buf:
            raise FetchError("error:http")
    head, _, rest = buf.partition(b"\r\n\r\n")
    lines = head.decode("latin-1").split("\r\n")
    m = re.match(r"HTTP/1\.[01] (\d{3})", lines[0])
    if not m:
        raise FetchError("error:http")
    headers = {}
    for ln in lines[1:]:
        if ":" in ln:
            k, v = ln.split(":", 1)
            headers.setdefault(k.strip().lower(), v.strip())   # Set-Cookie is simply never used
    status = int(m.group(1))
    if status in _REDIRECT_CODES or not 200 <= status < 300:
        return status, headers, b""
    if "chunked" in headers.get("transfer-encoding", "").lower():
        return status, headers, _read_chunked(sock, sess, rest, cap)
    body = rest[:cap]
    while len(body) < cap:
        chunk = _recv(sock, min(65_536, cap - len(body)), sess)
        if not chunk:
            break
        body += chunk
    return status, headers, body[:cap]


def _read_chunked(sock, sess, buf, cap):
    out = b""
    while len(out) < cap:
        while b"\r\n" not in buf:
            chunk = _recv(sock, 8192, sess)
            if not chunk:
                return out
            buf += chunk
        line, _, buf = buf.partition(b"\r\n")
        try:
            size = int(line.split(b";")[0].strip() or b"0", 16)
        except ValueError:
            raise FetchError("error:http") from None
        if size == 0:
            break
        while len(buf) < size and len(out) + len(buf) < cap:
            chunk = _recv(sock, min(65_536, size - len(buf)), sess)
            if not chunk:
                break
            buf += chunk
        out += buf[:size]
        buf = buf[size:]
        while len(buf) < 2:
            chunk = _recv(sock, 2 - len(buf), sess)
            if not chunk:
                return out[:cap]
            buf += chunk
        buf = buf[2:]
    return out[:cap]


def _request(sess, scheme, host, port, path, cap):
    ips = sess.resolve(host, port)
    last = FetchError("error:connect")
    for ip in ips:                                      # only vetted addresses, never the name
        sock = None
        try:
            sock = sess.connector(ip, port, sess.remaining())
            if scheme == "https":
                sock = sess.tls_wrapper(sock, host)
            req = (f"GET {path} HTTP/1.1\r\nHost: {host}\r\nUser-Agent: {sess.ua}\r\nAccept: */*\r\n"
                   f"Accept-Encoding: identity\r\nConnection: close\r\n\r\n")
            sock.sendall(req.encode("ascii"))
            return _read_response(sock, sess, cap)
        except FetchError:
            raise
        except ssl.SSLError:
            raise FetchError("error:tls") from None
        except (TimeoutError, socket.timeout):
            raise FetchError("error:timeout") from None
        except OSError:
            last = FetchError("error:connect")
        finally:
            if sock is not None:
                try:
                    sock.close()
                except Exception:                       # noqa: BLE001
                    pass
    raise last


def _get(sess, url, cap):
    """GET with hand-followed redirects; every hop is fully re-checked. -> (status, body)."""
    for hop in range(MAX_REDIRECTS + 1):
        scheme, host, port, path = parse_url(url)
        status, headers, body = _request(sess, scheme, host, port, path, cap)
        if status in _REDIRECT_CODES:
            loc = headers.get("location", "")
            if not loc:
                raise FetchError("error:http")
            if hop == MAX_REDIRECTS:
                raise FetchError("blocked:redirect_limit")
            url = urllib.parse.urljoin(url, loc)
            continue
        return status, body
    raise FetchError("blocked:redirect_limit")


def fetch_page_and_robots(url, timeout=TOTAL_SECONDS, resolver=None, connector=None, tls_wrapper=None, clock=None):
    """-> (html, robots_text). Raises FetchError(code) for the page; a robots failure only gives ''."""
    try:
        sess = _Session(resolver, connector, tls_wrapper, clock, timeout)
        status, body = _get(sess, url, PAGE_CAP)
        if not 200 <= status < 300:
            raise FetchError("error:http")
        html = body.decode("utf-8", "replace")
        robots = ""
        try:
            scheme, host, _port, _path = parse_url(url)
            origin = f"{scheme}://{host}" + ("" if _port in (80, 443) else f":{_port}")
            rs, rb = _get(sess, origin + "/robots.txt", ROBOTS_CAP)
            if 200 <= rs < 300:
                robots = rb.decode("utf-8", "replace")
        except Exception:                               # noqa: BLE001 - robots is best effort
            robots = ""
        return html, robots
    except FetchError:
        raise
    except Exception:                                   # noqa: BLE001
        raise FetchError("error:unexpected") from None


def fetch_robots(url, timeout=TOTAL_SECONDS, resolver=None, connector=None, tls_wrapper=None, clock=None):
    """Robots-only entry point (the free crawler check): GET <scheme>://<host>/robots.txt and nothing else. Every check
    of fetch_page_and_robots applies unchanged (parse_url on the given URL and on every redirect hop, resolve once and
    vet every answer, connect to the vetted IP, MAX_REDIRECTS, one deadline); the body stops at ROBOTS_CAP.
    -> (status, body bytes; empty unless 2xx). Raises FetchError(code)."""
    try:
        scheme, host, _port, _path = parse_url(url)
        sess = _Session(resolver, connector, tls_wrapper, clock, timeout, ua=UA_CRAWLER_CHECK)
        return _get(sess, f"{scheme}://{host}/robots.txt", ROBOTS_CAP)
    except FetchError:
        raise
    except Exception:                                   # noqa: BLE001
        raise FetchError("error:unexpected") from None
