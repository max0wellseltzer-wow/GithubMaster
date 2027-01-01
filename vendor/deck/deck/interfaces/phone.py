"""The phone: Max controls Deck from a phone, two ways, through the same action cards as every other screen.

1. Over GitHub (no tunnel; works while the PC sleeps): `deck phone sync` publishes `inbox.json` next to the shared
   state on the deck-state branch and applies the cards the phone wrote to `cards/` there. Run it on the PC with
   `--every 30` (or let the Deck window run it). The phone uses a fine-grained GitHub token for that one repo.
2. On the same Wi-Fi: `deck control serve --lan` serves the page and its API directly.

Every card carries a phone token made by `deck phone token` (`DECK_HOME/control_tokens.json`); a card without a known
token is refused. A phone token may only do PHONE_VERBS (approve, drop, hold, wake, andon, tell, give, reply, note,
seen, words, log), and does not approve a string marked confirm that a phone queued.
"""
import base64
import json
import os
import time

from deck.interfaces import control
from deck.base import core, store

PAGE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "phone", "index.html")


def _dir(r: dict) -> str:
    return os.path.dirname(r.get("path", "deck/state.json")) or "deck"


def _items(s: dict) -> list:
    """The inbox with the buttons a phone may press; in place of another, the command to type on the PC."""
    items = control.needs_you(s)
    for it in items:
        for a in [a for a in it["actions"] if control.phone_no(s, a["verb"], a["params"])]:
            it["actions"].remove(a)
            it["text"] += " (on the PC: " + " ".join(["deck do", a["verb"], *(f"{k}={v}" for k, v in a["params"].items())]) + ")"
        if it["kind"] == "andon" and s["andon"]["who"] == "max (phone)":  # its own stop: while the undo lasts
            it["actions"] += [{"label": "Undo", "verb": "undo", "params": {"id": c["id"]}} for c in control._c(s)["cards"]
                              if c["verb"] == "andon" and c["by"] == "max (phone)" and not control.undo_no(c)
                              and not control.lift_no(s, c["undo"], "phone")][-1:]
    return items


def snapshot(s: dict | None = None, results: list | None = None, surface: str = "phone") -> dict:
    s = s or core.state()
    from deck.work import autopilot
    return {"t": store.now(), "glance": control.glance(s), "items": _items(s) if surface == "phone" else
            control.needs_you(s), "sitrep": autopilot.sitrep(s),
            "steer": store.config().get("steer", STEER), "results": results or []}


STEER = ["stop and summarize where you are", "commit what works and hand off", "write the test first",
         "you are off task: back to the active task", "yield the slot"]


def _get(r: dict, path: str):
    code, out = store._gh([f"repos/{r['repo']}/contents/{path}?ref={r.get('branch', 'deck-state')}"])
    if code != 0:
        return None
    return json.loads(out)


def _read(meta) -> dict:
    """The JSON object in a file of the branch; {} when it holds anything else: whoever writes there may write it."""
    try:
        got = json.loads(base64.b64decode(meta["content"]).decode("utf-8"))
    except (ValueError, KeyError, TypeError, RecursionError):
        return {}
    return got if isinstance(got, dict) else {}


def _put(r: dict, path: str, data: dict, sha: str | None) -> bool:
    body = {"message": f"deck phone {os.path.basename(path)}", "branch": r.get("branch", "deck-state"),
            "content": base64.b64encode(json.dumps(data, ensure_ascii=False).encode(errors="replace")).decode()}
    if sha:
        body["sha"] = sha
    return store._gh(["-X", "PUT", f"repos/{r['repo']}/contents/{path}"], body)[0] == 0


def apply_card(card: dict) -> dict:
    """One card from a phone or the web: the token decides the surface; the surface decides what it may do."""
    surface = control.surface_of(str(card.get("token", "")))
    if not surface:
        return {"ok": False, "text": "unknown token: make one on the PC with deck phone token",
                "unblock": "deck phone token"}
    verb, params = str(card.get("verb", "")), card.get("params") or {}
    if not isinstance(params, dict):
        return {"ok": False, "text": "params must be an object"}
    return control.act(verb, {k: control.flat(v) for k, v in params.items()}, surface=surface,
                       do_preview=bool(card.get("preview")), key=str(card.get("key", ""))[:80])


def sync_once() -> str:
    r = store.remote()
    if not r:
        return "no remote: deck remote set OWNER/REPO first (or use the phone on Wi-Fi: deck control serve --lan)"
    base = _dir(r)
    listing = _get(r, f"{base}/cards")
    results = []
    for f in sorted(listing or [], key=lambda x: x.get("name", "")) if isinstance(listing, list) else []:
        meta = _get(r, f["path"])
        if not isinstance(meta, dict):  # gone since, or a folder
            continue
        card = _read(meta)
        res = apply_card(card) if card else {"ok": False, "text": "unreadable card"}
        results.append({"card": f["name"], "verb": card.get("verb", ""), **res})
        store._gh(["-X", "DELETE", f"repos/{r['repo']}/contents/{f['path']}", "-f", f"message=deck phone applied {f['name']}",
                   "-f", f"sha={meta['sha']}", "-f", f"branch={r.get('branch', 'deck-state')}"])
    from deck.work import autopilot
    autopilot.tick()
    old = _get(r, f"{base}/inbox.json")
    prev = _read(old).get("results")
    snap = snapshot(results=((prev if isinstance(prev, list) else []) + results)[-20:])
    ok = _put(r, f"{base}/inbox.json", snap, old.get("sha") if old else None)
    return f"applied {len(results)} card(s); inbox {'published' if ok else 'NOT published'} " \
           f"({len(snap['items'])} for you) to {r['repo']}@{r.get('branch', 'deck-state')}"


def sync_loop(every: float) -> str:
    while True:
        print(sync_once(), flush=True)
        time.sleep(max(10.0, every))
