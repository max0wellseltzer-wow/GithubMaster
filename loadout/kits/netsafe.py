"""netsafe: fetch a web address that came from outside without reaching this computer or its network.

    python netsafe.py <url>...       one line per URL: fetched (status, bytes) or REFUSED and why
    python netsafe.py --selftest

For any piece that opens a URL taken from a page, a file or a tool result. `fetch(url)`:
  - http and https only, no user:password in the URL;
  - the host name is resolved once, EVERY address it has must be a public one (loopback, private, link-local such as
    the cloud metadata address, shared, reserved, multicast, and an IPv4 address carried inside IPv6 are refused), and
    the connection is made to an address that was checked, so a second DNS answer changes nothing;
  - each redirect is checked again, at most HOPS of them;
  - at most `cap` bytes are read and the answer says when it was cut.
A refusal raises Refused. Through an HTTP(S) proxy the name and every redirect are still checked here, but the proxy
resolves the name again, so the address it dials is not pinned. A name that does not resolve here is refused.

The rules follow docling's backend/utils/image_resource_loader.py (MIT); written again with the standard library, and
unlike it they are kept when a proxy is set.
"""

from __future__ import annotations

import http.client
import ipaddress
import socket
import ssl
import sys
import threading
import urllib.request
from urllib.parse import urljoin, urlsplit

HOPS, CAP, TIMEOUT = 5, 2_000_000, 20
CARRIED = tuple(map(ipaddress.ip_network, ("64:ff9b::/96", "64:ff9b:1::/48", "::/96")))   # NAT64, old IPv4-in-IPv6


class Refused(Exception):
    """The URL, one of its addresses, or one of its redirects may not be opened."""


def public(address: str) -> bool:
    """Is this IP address (text) one out on the public internet?"""
    try:
        ip = ipaddress.ip_address(address.split("%")[0])
    except ValueError:
        return False
    if ip.version == 6:
        if ip.ipv4_mapped or ip.sixtofour or ip.teredo or any(ip in net for net in CARRIED):
            return False      # an IPv4 address inside an IPv6 one: refused whole, never unpacked and trusted
    return ip.is_global and not (ip.is_multicast or ip.is_reserved)


def check(url: str, resolve=socket.getaddrinfo, is_public=public) -> tuple:
    """(scheme, host, port, path with query, checked addresses) of a URL that may be opened; else Refused."""
    try:
        part = urlsplit(url.strip())
        scheme, host, port = part.scheme.lower(), part.hostname, part.port
    except ValueError:
        raise Refused(f"not a URL: {url[:100]!r}") from None
    if scheme not in ("http", "https") or not host:
        raise Refused(f"only http and https with a host: {url[:100]!r}")
    if part.username is not None or part.password is not None:
        raise Refused(f"a user or password in the URL: {host}")
    port = port or (443 if scheme == "https" else 80)
    try:
        found = list(dict.fromkeys(row[4][0] for row in resolve(host, port, type=socket.SOCK_STREAM)))
    except (OSError, UnicodeError):
        raise Refused(f"{host} does not resolve here, so its address cannot be checked") from None
    bad = [a for a in found if not is_public(a)]
    if bad or not found:
        raise Refused(f"{host} is not a public address ({', '.join(bad) or 'none'})")
    path = (part.path or "/") + (f"?{part.query}" if part.query else "")
    return scheme, host, port, path, found


def _open(scheme: str, host: str, port: int, path: str, found: list, timeout: float, proxies: dict):
    """(connection, response) for one request, dialled to a checked address (or through the proxy set for it)."""
    secure = scheme == "https"
    proxy = proxies.get(scheme)
    if proxy and not urllib.request.proxy_bypass(host):
        via = urlsplit(proxy if "//" in proxy else "//" + proxy)
        auth = {}
        if via.username:
            import base64
            auth = {"Proxy-Authorization": "Basic " + base64.b64encode(f"{via.username}:{via.password or ''}".encode()).decode()}
        cls = http.client.HTTPSConnection if secure else http.client.HTTPConnection
        conn = cls(via.hostname, via.port or 8080, timeout=timeout)
        if secure:
            conn.set_tunnel(host, port, headers=auth)
            target, extra = path, {}
        else:
            target, extra = f"http://{f'[{host}]' if ':' in host else host}:{port}{path}", auth
    else:
        sock, last = None, None
        for address in found:
            try:
                sock = socket.create_connection((address, port), timeout)
                break
            except OSError as error:
                last = error
        if sock is None:
            raise last
        cls = http.client.HTTPSConnection if secure else http.client.HTTPConnection
        conn = cls(host, port, timeout=timeout)
        conn.sock = ssl.create_default_context().wrap_socket(sock, server_hostname=host) if secure else sock
        target, extra = path, {}
    conn.request("GET", target, headers={"User-Agent": "netsafe", "Accept-Encoding": "identity", **extra})
    return conn, conn.getresponse()


def fetch(url: str, cap: int = CAP, timeout: float = TIMEOUT, resolve=socket.getaddrinfo, is_public=public,
          proxies: dict | None = None) -> dict:
    """{"url": the last one, "status", "type", "body": bytes, "cut": bool}. Refused, OSError or HTTPException."""
    proxies = urllib.request.getproxies() if proxies is None else proxies
    for _ in range(HOPS + 1):
        conn, reply = _open(*check(url, resolve, is_public), timeout, proxies)
        try:
            where = reply.getheader("Location")
            if reply.status in (301, 302, 303, 307, 308) and where:
                url = urljoin(url, where)
                continue
            body = reply.read(cap + 1)
            return {"url": url, "status": reply.status, "type": reply.getheader("Content-Type") or "",
                    "body": body[:cap], "cut": len(body) > cap}
        finally:
            conn.close()
    raise Refused(f"more than {HOPS} redirects")


def selftest() -> int:
    from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
    bad = []
    for address in ("127.0.0.1", "10.1.2.3", "172.16.0.1", "192.168.1.1", "169.254.169.254", "100.64.0.1", "0.0.0.0",
                    "224.0.0.1", "::1", "::", "fe80::1%eth0", "fd00::1", "::ffff:127.0.0.1", "::ffff:8.8.8.8",
                    "64:ff9b::a9fe:a9fe", "2002:7f00:1::", "::127.0.0.1", "nonsense"):
        bad += [f"called public: {address}"] * public(address)
    bad += [f"called private: {a}" for a in ("8.8.8.8", "93.184.216.34", "2606:4700:4700::1111") if not public(a)]
    answers = {"good.test": ["127.0.0.1"], "mixed.test": ["127.0.0.1", "10.0.0.1"], "inner.test": ["127.0.0.2"]}

    def resolve(host, port, **_):
        if host in answers:
            return [(2, 1, 6, "", (a, port)) for a in answers[host]]
        if host.replace(".", "").isdigit():
            return [(2, 1, 6, "", (host, port))]
        raise OSError("no such name")

    def refused(url, **kw):
        try:
            fetch(url, resolve=resolve, proxies={}, timeout=5, **kw)
        except Refused:
            return True
        except (OSError, http.client.HTTPException):
            return False
        return False

    class Page(BaseHTTPRequestHandler):
        def do_GET(self):  # noqa: N802
            to = {"/hop": "/page", "/meta": "http://169.254.169.254/latest/", "/inner": "http://inner.test/",
                  "/file": "file:///etc/passwd", "/loop": "/loop"}.get(self.path)
            self.send_response(302 if to else 200)
            if to:
                self.send_header("Location", to)
            self.end_headers()
            if not to:
                self.wfile.write(b"x" * 50 if self.path == "/page" else self.headers.get("Host", "").encode())

        def log_message(self, *_):
            pass

    server = ThreadingHTTPServer(("127.0.0.1", 0), Page)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    base = f"http://good.test:{server.server_port}"
    mine = lambda a: a == "127.0.0.1"    # noqa: E731  the test server stands for a public one; 127.0.0.2 stays private
    try:
        ok = fetch(base + "/hop", resolve=resolve, is_public=mine, proxies={}, timeout=5)
        bad += [f"a redirect on the same site failed: {ok}"] * (ok["status"] != 200 or ok["body"] != b"x" * 50 or ok["cut"])
        short = fetch(base + "/page", cap=10, resolve=resolve, is_public=mine, proxies={}, timeout=5)
        bad += ["the byte cap did not hold or did not say"] * (short["body"] != b"x" * 10 or not short["cut"])
        named = fetch(base + "/who", resolve=resolve, is_public=mine, proxies={}, timeout=5)
        bad += [f"dialled by address but the Host header is not the name: {named['body']}"] * (not named["body"].startswith(b"good.test"))
        bad += [f"followed a redirect it must refuse: {p}" for p in ("/meta", "/inner", "/file", "/loop")
                if not refused(base + p, is_public=mine)]
        bad += ["opened a loopback server"] * (not refused(f"http://127.0.0.1:{server.server_port}/page"))
        asked = []
        def once(host, port, **kw):          # a second look would get another address (DNS rebinding)
            asked.append(host)
            return resolve(host, port) if len(asked) == 1 else [(2, 1, 6, "", ("10.0.0.1", port))]
        got = fetch(base + "/page", resolve=once, is_public=mine, proxies={}, timeout=5)
        bad += [f"the name was looked up {len(asked)} times for one request"] * (len(asked) != 1 or got["status"] != 200)
        via = fetch("http://good.test:9/page", resolve=resolve, is_public=mine, timeout=5,
                    proxies={"http": f"http://127.0.0.1:{server.server_port}"})
        bad += ["a proxy was not used"] * (via["status"] != 200)
        bad += ["a private name passed because a proxy is set"] * (not refused_via(
            "http://inner.test/", resolve, mine, server.server_port))
    finally:
        server.shutdown()
        server.server_close()
    bad += [f"opened {u}" for u in ("file:///etc/passwd", "ftp://good.test/", "http://u:p@good.test/", "http://mixed.test/",
                                     "http://nowhere.test/", "http://[bad/", "http://good.test:99999/")
            if not refused(u, is_public=mine)]
    for item in bad:
        print("  " + item)
    print("netsafe FAILED" if bad else "netsafe OK")
    return 1 if bad else 0


def refused_via(url: str, resolve, is_public, port: int) -> bool:
    try:
        fetch(url, resolve=resolve, is_public=is_public, timeout=5, proxies={"http": f"http://127.0.0.1:{port}"})
    except Refused:
        return True
    return False


def main(argv: list) -> int:
    if argv == ["--selftest"]:
        return selftest()
    if not argv:
        print(__doc__)
        return 2
    code = 0
    for url in argv:
        try:
            got = fetch(url)
            print(f"{url}: status {got['status']}, {len(got['body'])} bytes{' (cut)' if got['cut'] else ''}")
        except (Refused, OSError, http.client.HTTPException) as error:
            print(f"{url}: {'REFUSED' if isinstance(error, Refused) else 'FAILED'}: {error}")
            code = 1
    return code


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
