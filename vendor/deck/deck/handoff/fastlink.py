"""The hot path: post-tool and status-line hooks run on every tool call, so they skip importing Deck.

One raw HTTP/1.0 request over a loopback socket (no urllib, no http.client). `deck speed` measures it.
Anything unusual (a remote link, no token, an error) returns None and the caller takes the full path.
"""
import json
import os
import socket
import time

PORT = 8766


def home() -> str:
    return os.environ.get("DECK_HOME") or os.path.join(os.path.expanduser("~"), ".deck")


def down() -> bool:
    """The full path marked the link down less than DECK_LIVE_RETRY seconds ago: skip it, as hook_call does."""
    try:
        return time.time() - os.path.getmtime(os.path.join(home(), "live_down")) < float(
            os.environ.get("DECK_LIVE_RETRY") or 60)
    except (OSError, ValueError):
        return False


def target():
    from urllib.parse import urlsplit  # light; not urllib.request
    u = os.environ.get("DECK_LIVE_URL") or f"http://127.0.0.1:{PORT}"
    try:
        p = urlsplit(u)
        port = p.port or 80
    except ValueError:
        return None
    if p.scheme != "http" or p.hostname not in ("127.0.0.1", "localhost"):  # the token never leaves this machine
        return None
    return p.hostname, port


def held() -> bool:
    """A process holds the live link's port (it cannot be bound here), whether or not it accepted in time.
    Tells a busy link (probe timed out, port held) from a down one (port free). On Windows, where a connect to a
    closed loopback port times out instead of being refused (live.hook_call, Block A5), this bind is what tells them
    apart. Asked again for 75 ms before it says yes: another hook asking at the same moment holds the port for that
    instant, and on Windows the second of two then read a link that was down as a busy one (CI 2026-12-24)."""
    where = target()
    if where is None:
        return True
    for pause in (0.005, 0.01, 0.02, 0.04, 0):
        s = socket.socket()
        try:
            if os.name != "nt":  # a TIME_WAIT left by a link that died is not a holder (on Windows this flag would steal)
                s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            s.bind(("127.0.0.1" if where[0] == "localhost" else where[0], where[1]))
            return False
        except OSError:
            pass
        finally:
            s.close()
        time.sleep(pause)
    return True


def probe(wait: float = 0.25) -> str:
    """"up", "busy" (no accept within `wait`, yet a process holds the port) or "down" (refused, or the port is free)."""
    where = target()
    if where is None:
        return "up"
    try:
        socket.create_connection(where, timeout=wait).close()
        return "up"
    except ConnectionRefusedError:
        return "down"
    except OSError:
        return "busy" if held() else "down"


def up(wait: float = 0.25) -> bool:
    """Something listens on the live link's port (a remote or odd URL counts as up: not ours to start)."""
    where = target()
    if where is None:
        return True
    try:
        socket.create_connection(where, timeout=wait).close()
        return True
    except OSError:
        return False


def token() -> str:
    t = os.environ.get("DECK_LIVE_TOKEN")
    if t:
        return t
    try:
        with open(os.path.join(home(), "live_token")) as f:
            return f.read().strip()
    except OSError:
        return ""


def _reply_wait() -> float:
    """Seconds to wait for the reply once a request is sent (DECK_LIVE_REPLY; a bad value means the default, 3)."""
    try:
        return float(os.environ.get("DECK_LIVE_REPLY") or 3)
    except ValueError:
        return 3.0


def raw(name: str, sid: str, wait: float = 0.4, args: dict | None = None):
    """The answer as a dict; raises OSError (ConnectionRefusedError when down) like urllib; None for an odd reply."""
    where, tok = target(), token()
    body = json.dumps({"op": name, "sid": sid, "args": args or {}}).encode()
    head = (f"POST /op HTTP/1.0\r\nHost: {where[0]}\r\nContent-Type: application/json\r\nX-Deck-Token: {tok}\r\n"
            f"Content-Length: {len(body)}\r\n\r\n").encode()
    try:
        s = socket.create_connection(where, timeout=wait)
    except OSError as e:  # no listener: refused at once on Linux, a connect timeout on Windows. Both mean down.
        raise ConnectionRefusedError(str(e)) from e
    if name != "state":  # sent: the link may act on it (after pops the instructions waiting for the session), so a
        s.settimeout(max(wait, _reply_wait()))                                   # slow reply is waited for, not
    with s:                                                                     # dropped (Windows CI 2026-12-18)
        s.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
        s.sendall(head + body)
        chunks = []
        while True:
            c = s.recv(65536)
            if not c:
                break
            chunks.append(c)
    status, _, rest = b"".join(chunks).partition(b"\r\n")
    if b" 200 " not in status + b" ":
        return None
    try:
        return json.loads(rest.split(b"\r\n\r\n", 1)[1] or b"{}")
    except (IndexError, ValueError):
        return None


def op(name: str, sid: str, wait: float = 0.4, args: dict | None = None):
    """The live link's answer as a dict, or None (take the full path)."""
    if not target() or not token():
        return None
    floor = os.environ.get("DECK_LIVE_WAIT_MS")  # a slower machine's own setting (CI on Max's busy PC) raises it
    if floor:
        try:
            wait = max(wait, float(floor) / 1000)
        except ValueError:
            pass
    try:
        return raw(name, sid, wait, args)
    except ConnectionRefusedError:
        return None  # down: the full path marks it and may start it
    except (OSError, ValueError):
        return {}  # up but busy: no second wait on the full path


def status_text(st: dict, sid: str) -> str:
    """The status line: who holds the slot, this session's context, instructions waiting for it."""
    slot = st.get("slot") or {}  # the session's own lane (one slot per repo: deck/sessions/live.py LANES)
    holder, me = slot.get("sid", ""), (st.get("sessions") or {}).get(sid) or {}
    if not holder:
        parts = ["deck ○ slot free"]
    elif holder == sid:
        parts = ["deck ● slot: yours"]
    else:
        parts = [f"deck ○ slot: {holder[:8]}" + (" (you wait)" if sid in (slot.get("waiting") or []) else "")]
    if me.get("ctx"):
        parts.append(f"ctx {me['ctx'] // 1000}k" + (" ⚠ bloated" if me.get("bloated") else ""))
    if me.get("effort"):
        parts.append(f"effort {me['effort']}" + (" ⚠ cache emptied" if me.get("warn") else ""))
    if st.get("next_skill"):
        parts.append("next: " + st["next_skill"])
    if st.get("meter"):
        parts.append(st["meter"])
    if (st.get("inbox") or {}).get(sid):
        parts.append(f"{st['inbox'][sid]} for you")
    return " | ".join(parts)
