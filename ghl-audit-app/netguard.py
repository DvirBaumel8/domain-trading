"""Safe outbound POST to a URL somebody else supplied (the installer's lead webhook, HighLevel's trigger target).
No urllib opener, no proxy, no redirects: any 3xx is a failed delivery. The host is resolved once, every answer is
vetted, and the connection goes to the vetted IP while TLS and the Host header keep the name. https, port 443, no userinfo.
Every failure raises NetError(code); nothing here logs or prints.

The address rules below are COPIED from ai-visibility-check/engine/aivis/safe_fetch.py (this app deploys alone, so it
cannot import it). tests/test_netguard.py fails if the two lists drift. Change both together."""
import ipaddress, json, re, socket, ssl, urllib.parse

UA = "AIVisibilityProspectAudit/0.1"
_HEADER_CAP = 65_536

_BLOCKED_NETS = [ipaddress.ip_network(n) for n in (          # copied from safe_fetch._BLOCKED_NETS
    "0.0.0.0/8", "127.0.0.0/8", "10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16",
    "169.254.0.0/16",       # link-local, includes 169.254.169.254: the cloud metadata address
    "192.0.0.0/24",         # includes Oracle's legacy metadata 192.0.0.192
    "100.64.0.0/10",        # carrier-grade NAT
    "224.0.0.0/4", "240.0.0.0/4", "255.255.255.255/32", "198.18.0.0/15",
    "192.0.2.0/24", "198.51.100.0/24", "203.0.113.0/24",
    "::/128", "::1/128", "fc00::/7", "fe80::/10", "ff00::/8", "2001:db8::/32")]
_NAT64 = ipaddress.ip_network("64:ff9b::/96")
_6TO4 = ipaddress.ip_network("2002::/16")


class NetError(Exception):
    def __init__(self, code):
        super().__init__(code)
        self.code = code


def _embedded_v4(ip):
    """The IPv4 address an IPv6 form carries (mapped, compatible, NAT64, 6to4), or None."""
    if ip.ipv4_mapped is not None:
        return ip.ipv4_mapped
    n = int(ip)
    if n >> 32 == 0 or ip in _NAT64:
        return ipaddress.IPv4Address(n & 0xFFFFFFFF)
    if ip in _6TO4:
        return ipaddress.IPv4Address((n >> 80) & 0xFFFFFFFF)
    return None


def is_blocked_address(text) -> bool:
    """True for any address that must never be contacted. Same logic as safe_fetch.is_blocked_address."""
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
    """-> (ascii_host, path_and_query). https only, port 443 only, no userinfo, a real host name (no IP spellings)."""
    if not isinstance(url, str) or re.search(r"[\s\\\x00-\x1f\x7f]", url):
        raise NetError("blocked:host")
    try:
        u = urllib.parse.urlsplit(url)
        if u.scheme.lower() != "https":
            raise NetError("blocked:scheme")
        if "@" in u.netloc:
            raise NetError("blocked:userinfo")
        if u.port not in (None, 443):
            raise NetError("blocked:port")
        host = (u.hostname or "").rstrip(".")
    except NetError:
        raise
    except ValueError:
        raise NetError("blocked:port") from None
    if not host or ":" in host or "[" in u.netloc:
        raise NetError("blocked:host")
    try:
        host = host.encode("idna").decode("ascii").lower()
    except UnicodeError:
        raise NetError("blocked:host") from None
    try:
        socket.inet_aton(host)                  # decimal, hex, octal and short IPv4 spellings
        raise NetError("blocked:host")
    except OSError:
        pass
    labels = host.split(".")
    if (len(host) > 253 or len(labels) < 2 or not all(re.fullmatch(r"[a-z0-9-]{1,63}", x) for x in labels)
            or re.fullmatch(r"(0x[0-9a-f]*|[0-9]+)", labels[-1])):
        raise NetError("blocked:host")
    path = u.path or "/"
    return host, path + ("?" + u.query if u.query else "")


def vet(host, resolver=socket.getaddrinfo):
    """Resolve once; every answer must be public or the whole host is refused. -> list of IP strings."""
    try:
        ips = list(dict.fromkeys(ai[4][0] for ai in resolver(host, 443, proto=socket.IPPROTO_TCP)))
    except (OSError, ValueError, IndexError, TypeError):
        raise NetError("error:dns") from None
    if not ips:
        raise NetError("error:dns")
    if any(is_blocked_address(x) for x in ips):
        raise NetError("blocked:address")
    return ips


def _default_connector(ip, port, timeout):
    return socket.create_connection((ip, port), timeout)


def _default_tls(sock, hostname):
    return ssl.create_default_context().wrap_socket(sock, server_hostname=hostname)


def post_json(url, payload, resolver=socket.getaddrinfo, connector=None, tls_wrapper=None, timeout=10):
    """POST JSON, return the HTTP status. The body of the answer is never read. A redirect is returned as its 3xx
    status and never followed; callers treat any status >= 300 as a failed delivery."""
    host, path = parse_url(url)
    ips = vet(host, resolver)
    connector, tls_wrapper = connector or _default_connector, tls_wrapper or _default_tls
    body = json.dumps(payload).encode()
    req = (f"POST {path} HTTP/1.1\r\nHost: {host}\r\nUser-Agent: {UA}\r\nContent-Type: application/json\r\n"
           f"Accept: */*\r\nAccept-Encoding: identity\r\nContent-Length: {len(body)}\r\nConnection: close\r\n\r\n").encode("ascii") + body
    for ip in ips:                              # only vetted addresses, never the name
        sock = None
        try:
            sock = tls_wrapper(connector(ip, 443, timeout), host)
            if hasattr(sock, "settimeout"):
                sock.settimeout(timeout)
            sock.sendall(req)
            buf = b""
            while b"\r\n" not in buf and len(buf) < _HEADER_CAP:
                chunk = sock.recv(4096)
                if not chunk:
                    break
                buf += chunk
            m = re.match(rb"HTTP/1\.[01] (\d{3})", buf)
            if not m:
                raise NetError("error:http")
            return int(m.group(1))
        except NetError:
            raise
        except ssl.SSLError:
            raise NetError("error:tls") from None
        except OSError:
            continue
        finally:
            if sock is not None:
                try:
                    sock.close()
                except Exception:               # noqa: BLE001
                    pass
    raise NetError("error:connect")
