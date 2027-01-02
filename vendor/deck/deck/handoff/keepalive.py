"""Cache keep-alive for parked sessions (autotrade tools/cache_keepalive.py, made a part of the live link).

A session left at rest past the prompt cache's life (1 hour) is re-written whole when Max comes back: every token at
the cache-write price. A headless `claude -p --resume SID` ping re-reads the same prefix from cache and restarts the
timer for about 0.1x of the context plus a small write. So while a big session is parked, the live link pings it
about every 50 minutes; it stops when Max comes back (a prompt that is not a ping), after KEEPALIVE_MAX pings, or when
the session ends. Desktop only (it needs claude on this machine), and only for contexts of at least min_tokens.
Max's switch: config "keepalive": false turns it off. Each ping is in the journal and in deck saved.
"""
import json
import os
import shutil
import subprocess
import time

from deck.base import errlog, store

PING = "ping: reply with the single word ok and do nothing else"


def knobs() -> dict:
    cfg = store.config()

    def num(k, d):
        try:
            return float(cfg.get(k, d))
        except (TypeError, ValueError):
            return d
    return {"on": cfg.get("keepalive", True) is not False, "every": num("keepalive_minutes", 50) * 60,
            "max": int(num("keepalive_max", 8)), "min": int(num("keepalive_min_tokens", 100000))}


def due(ram: dict, t: float, k: dict) -> list:
    """The sessions to ping now: alive, at rest after a Stop, big, parked for `every` since their last turn or ping,
    fewer than `max` pings in this stretch, no ping running."""
    out = []
    for sid, s in ram.get("sessions", {}).items():  # "gone" is only quiet: a parked session goes quiet first
        if s.get("state", "live") not in ("live", "gone") or not s.get("rest_since") or s.get("pinging"):
            continue
        if not os.path.isfile(s.get("tp") or ""):  # not this machine's session (a cloud one): resume can't find it
            continue
        if int(s.get("ctx") or 0) < k["min"] or int(s.get("pings") or 0) >= k["max"]:
            continue
        if t - max(s["rest_since"], s.get("pinged", 0)) >= k["every"]:
            out.append(sid)
    return out


def model_of(transcript: str) -> str:
    """The model of the session's last reply: a ping on another model would miss the cache."""
    try:
        with open(transcript, "rb") as f:
            f.seek(max(0, os.fstat(f.fileno()).st_size - 400000))
            rows = f.read().decode("utf-8", "replace").splitlines()
    except OSError:
        return ""
    for ln in reversed(rows):
        if '"model"' in ln:
            try:
                m = (json.loads(ln).get("message") or {}).get("model")
            except (ValueError, AttributeError):
                continue
            if m and m != "<synthetic>":
                return str(m)
    return ""


def ping(sid: str, cwd: str, model: str) -> dict:
    """One ping. {read, write, usd} from claude's JSON answer, or {error}."""
    if not shutil.which("claude"):
        return {"error": "claude is not on PATH"}
    from deck.brace import fuse
    blown = fuse.admit("keepalive")
    if blown:
        return {"error": blown}
    cmd = ["claude", "-p", "--resume", sid, "--output-format", "json"] + (["--model", model] if model else []) + [PING]
    env = dict(os.environ, DECK_KEEPALIVE="1", CLAUDE_CODE_DISABLE_TERMINAL_TITLE="1")
    try:
        out = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=600,
                             env=env, cwd=cwd if cwd and os.path.isdir(cwd) else None, stdin=subprocess.DEVNULL)
        d = json.loads(out.stdout)
        u = d.get("usage") or {}
        return {"read": int(u.get("cache_read_input_tokens") or 0), "write": int(u.get("cache_creation_input_tokens") or 0),
                "usd": float(d.get("total_cost_usd") or 0)}
    except (OSError, subprocess.SubprocessError, ValueError, AttributeError) as e:
        return {"error": str(e)[:200]}


def price(r: dict, ctx: int) -> dict:
    """In input-token units (cache read 0.1, 1-hour cache write 2): what the ping cost, and the cold return it spared."""
    cost = 0.1 * r.get("read", 0) + 2 * r.get("write", 0)
    return {"cost": round(cost), "cold": round(2 * ctx), "x": round(cost / ctx, 3) if ctx else 0}


def loop(live, run=ping, tick: float = 60, stop=None) -> None:
    """The live link's keep-alive thread: one ping at a time, never under the RAM lock."""
    while not (stop and stop.is_set()):
        try:
            _once(live, run)
        except Exception as e:  # noqa: BLE001 one bad pass never ends the keep-alive
            errlog.note("keep-alive", e)
        if stop:
            stop.wait(tick)
        else:
            time.sleep(tick)


def _once(live, run) -> None:
    from deck.handoff import spine
    k = knobs()
    if not k["on"]:
        return
    with live.lock:
        t = time.time()
        todo = [(sid, live.ram["sessions"][sid]) for sid in due(live.ram, t, k)[:1]]
        for sid, s in todo:
            s["pinging"] = t
            tp, cwd, model = s.get("tp", ""), s.get("cwd", ""), s.get("model", "")
    for sid, s in todo:
        try:
            r = run(sid, cwd, model_of(tp) or model)
        except Exception as e:  # noqa: BLE001
            r = {"error": str(e)[:200]}
        with live.lock:
            t = time.time()
            s.pop("pinging", None)
            s.pop("ping_turn", None)
            s["pinged"] = t
            s["pings"] = int(s.get("pings") or 0) + 1
            p = price(r, int(s.get("ctx") or 0)) if "error" not in r else {}
            sv = live.ram.setdefault("saved", {"turns": 0, "tokens": 0, "cycles": 0})
            if s["pings"] == 1:  # a new stretch: one more context kept warm (its quality test: was it resumed)
                sv["ping_contexts"] = sv.get("ping_contexts", 0) + 1
            if p:
                sv["pings"] = sv.get("pings", 0) + 1
                sv["ping_cost"] = sv.get("ping_cost", 0) + p["cost"]
                sv["ping_cold"] = sv.get("ping_cold", 0) + p["cold"]
            spine.add(live.ram, "keepalive", sid, t, n=s["pings"], **(p or {"error": r.get("error", "")[:80]}))
            live.dirty = True
