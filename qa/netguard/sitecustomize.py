"""QA network guard for every Python process in the sandbox (put qa/netguard on PYTHONPATH).

Rules (socket level, so urllib, http.client, ssl-wrapped sockets, requests and anything on stdlib sockets are covered):
  * loopback and unix sockets: allowed.
  * a host listed in hosts.txt: getaddrinfo answers a sentinel public-looking address (11.77.x.y), connect() to it goes to
    the local fake server (QA_FAKE_HOST:QA_FAKE_PORT) in PLAIN HTTP, and ssl wrap_socket on that socket is a no-op. The
    request keeps its original Host header and path, so the fake server knows which vendor was called.
  * httpx (sync and async, used by the Apify actors; asyncio TLS does not go through wrap_socket) is redirected at request
    level to the same fake server, Host header preserved.
  * everything else (any other name, any other IP literal): REFUSED with QAGuardRefused (an OSError).
Every decision is appended as one JSON line to $QA_STATE/net.log: {t, service, pid, host, port, action}.
"""
import json, os, socket, ssl, sys, threading, time, weakref, ipaddress

_FAKE_HOST = os.environ.get("QA_FAKE_HOST", "127.0.0.1")
_FAKE_PORT = int(os.environ.get("QA_FAKE_PORT", "0") or 0)
_STATE = os.environ.get("QA_STATE", "")
_SERVICE = os.environ.get("QA_SERVICE", os.path.basename(sys.argv[0]) if sys.argv and sys.argv[0] else "python")
_HOSTS_FILE = os.environ.get("QA_NETGUARD_HOSTS") or os.path.join(os.path.dirname(os.path.abspath(__file__)), "hosts.txt")
_LOCK = threading.Lock()


class QAGuardRefused(OSError):
    pass


def _load_hosts():
    exact, suffix = set(), []
    try:
        for line in open(_HOSTS_FILE, encoding="utf-8"):
            line = line.split("#", 1)[0].strip().lower()
            if not line:
                continue
            (suffix.append(line[1:]) if line.startswith("*.") else exact.add(line))
    except OSError:
        pass
    return exact, suffix


_EXACT, _SUFFIX = _load_hosts()


def redirect_host(host):
    h = (host or "").lower().rstrip(".")
    return h in _EXACT or any(h.endswith(s) for s in _SUFFIX)


def _log(host, port, action):
    if not _STATE:
        return
    rec = json.dumps({"t": round(time.time(), 3), "service": _SERVICE, "pid": os.getpid(), "host": str(host), "port": port, "action": action})
    try:
        with _LOCK, open(os.path.join(_STATE, "net.log"), "a", encoding="utf-8") as f:
            f.write(rec + "\n")
    except OSError:
        pass


def _is_loopback(host):
    if host in ("localhost", "ip6-localhost"):
        return True
    try:
        return ipaddress.ip_address(host.split("%")[0]).is_loopback
    except ValueError:
        return False


# ---- sentinel addresses -----------------------------------------------------------------------------------------------
_SENT_BY_HOST, _HOST_BY_SENT, _SENT_LOCK = {}, {}, threading.Lock()


def _sentinel(host):
    with _SENT_LOCK:
        ip = _SENT_BY_HOST.get(host)
        if not ip:
            n = len(_SENT_BY_HOST) + 1
            ip = f"11.77.{n // 250}.{n % 250 + 1}"
            _SENT_BY_HOST[host], _HOST_BY_SENT[ip] = ip, host
        return ip


_orig_getaddrinfo = socket.getaddrinfo
_orig_connect = socket.socket.connect
_orig_connect_ex = socket.socket.connect_ex
_orig_wrap = ssl.SSLContext.wrap_socket
_REDIRECTED = weakref.WeakSet()


def _getaddrinfo(host, port, *a, **k):
    if host is None or isinstance(host, (bytes, bytearray)) and not host:
        return _orig_getaddrinfo(host, port, *a, **k)
    h = host.decode() if isinstance(host, (bytes, bytearray)) else str(host)
    if _is_loopback(h) or h == "":
        return _orig_getaddrinfo(host, port, *a, **k)
    try:
        ipaddress.ip_address(h)
        return _orig_getaddrinfo(host, port, *a, **k)      # literal IP: judged at connect()
    except ValueError:
        pass
    if redirect_host(h):
        _log(h, port, "redirected")
        ip = _sentinel(h.lower())
        return [(socket.AF_INET, socket.SOCK_STREAM, 6, "", (ip, int(port or 0)))]
    _log(h, port, "refused")
    raise QAGuardRefused(f"QA netguard refused DNS lookup of {h!r}: not loopback and not in qa/netguard/hosts.txt")


def _route(sock, address):
    if sock.family == getattr(socket, "AF_UNIX", -1):
        return address
    host, port = address[0], address[1]
    if _is_loopback(host):
        return address
    if host in _HOST_BY_SENT:
        _REDIRECTED.add(sock)
        _log(_HOST_BY_SENT[host], port, "connected-to-fake")
        return (_FAKE_HOST, _FAKE_PORT)
    _log(host, port, "refused")
    raise QAGuardRefused(f"QA netguard refused connection to {host}:{port}: only loopback and fake-server hosts are allowed")


def _connect(self, address):
    return _orig_connect(self, _route(self, address))


def _connect_ex(self, address):
    try:
        addr = _route(self, address)
    except QAGuardRefused:
        return 111
    return _orig_connect_ex(self, addr)


def _wrap_socket(self, sock, *a, **k):
    if sock in _REDIRECTED:       # plain HTTP to the fake server: no TLS
        return sock
    return _orig_wrap(self, sock, *a, **k)


socket.getaddrinfo = _getaddrinfo
socket.socket.connect = _connect
socket.socket.connect_ex = _connect_ex
ssl.SSLContext.wrap_socket = _wrap_socket


# ---- httpx (async TLS does not use wrap_socket) -----------------------------------------------------------------------
def _patch_httpx():
    try:
        import httpx
    except Exception:
        return

    def mangle(request):
        """Return a restore() callable, after pointing the request at the fake server (or raising when refused)."""
        u = request.url
        host = u.host
        if _is_loopback(host):
            return lambda: None
        if redirect_host(host):
            orig_url, orig_host_hdr = request.url, request.headers.get("host")
            _log(host, u.port or (443 if u.scheme == "https" else 80), "redirected")
            request.url = u.copy_with(scheme="http", host=_FAKE_HOST, port=_FAKE_PORT)
            request.headers["Host"] = host + (f":{u.port}" if u.port else "")

            def restore():
                request.url = orig_url
                if orig_host_hdr is not None:
                    request.headers["Host"] = orig_host_hdr
            return restore
        _log(host, u.port, "refused")
        raise httpx.ConnectError(f"QA netguard refused {host}: not loopback and not in qa/netguard/hosts.txt", request=request)

    o_sync, o_async = httpx.Client._send_single_request, httpx.AsyncClient._send_single_request

    def sync_send(self, request):
        restore = mangle(request)
        try:
            return o_sync(self, request)
        finally:
            restore()

    async def async_send(self, request):
        restore = mangle(request)
        try:
            return await o_async(self, request)
        finally:
            restore()
    httpx.Client._send_single_request = sync_send
    httpx.AsyncClient._send_single_request = async_send


if _FAKE_PORT:
    _patch_httpx()
