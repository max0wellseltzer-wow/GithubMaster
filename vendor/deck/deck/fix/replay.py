"""deck replay: run a recorded day of hook traffic through Deck again, to test a rule change on real history
(roadmap step 11).

    deck replay FILE [--set KEY=VALUE]... [--json]

It runs in a throwaway DECK_HOME that starts from that day's saved state and config (plus --set changes), with its
own in-process live link, so the real Deck is never touched and nothing is launched or closed. Every recorded event
goes through hooks.handle in order. It counts what Deck did: denies, holds, slot moves, rebirth calls, context it
injected (lines and bytes, by kind) and outputs it cut. Run it twice with different --set values to compare two
rule sets on the same day.
"""
import json
import os
import shutil
import tempfile
import threading
from unittest import mock


def _value(v: str):
    try:
        return json.loads(v)
    except ValueError:
        return v


def run(path: str, sets: dict | None = None) -> dict:
    from deck.handoff import hooks
    from deck.sessions import live
    from deck.base import store
    with open(path, encoding="utf-8") as f:
        events = [json.loads(x) for x in f if x.strip()]
    base = path[:-6] if path.endswith(".jsonl") else path
    home = tempfile.mkdtemp(prefix="deck-replay-")
    for suffix, name in ((".state.json", "state.json"), (".config.json", "config.json")):
        if os.path.exists(base + suffix):
            shutil.copyfile(base + suffix, os.path.join(home, name))
    cfg = store._read_json(os.path.join(home, "config.json"), {}) or {}
    cfg.pop("remote", None)  # a replay never syncs with GitHub
    cfg.update({"record": False, "auto_cycle": False, "keepalive": False, "lock_remote": ""})
    cfg.update(sets or {})
    with open(os.path.join(home, "config.json"), "w") as f:
        json.dump(cfg, f)
    env = {"DECK_HOME": home, "DECK_NO_AUTOSTART": "1", "DECK_NO_LAUNCH": "1", "DECK_NO_KILL": "1",
           "DECK_REPLAYING": "1", "CLAUDE_CODE_REMOTE": "", "DECK_LIVE_TOKEN": "replay"}
    counts = {"events": 0, "denies": 0, "holds": 0, "slot_moves": 0, "rebirths": 0, "blocks": 0, "trims": 0,
              "injected_lines": 0, "injected_bytes": 0, "by_kind": {}}
    old_local, old_port = live.LOCAL, live.LOCAL_PORT
    with mock.patch.dict(os.environ, env):
        os.environ.pop("DECK_LIVE_URL", None)
        srv = live.server(0, secret="replay")
        os.environ["DECK_LIVE_URL"] = f"http://127.0.0.1:{srv.server_address[1]}"
        th = threading.Thread(target=srv.serve_forever, daemon=True)
        th.start()
        try:
            with mock.patch.object(live, "contexts", side_effect=lambda tp: []), \
                    mock.patch.object(live, "last_words", side_effect=lambda tp, size=600: ""):
                for ev in events:
                    _one(hooks, ev, counts)
            j = (srv.live.ram.get("journal") or {}).get("ring") or []
            counts["slot_moves"] = sum(1 for e in j if e.get("kind") == "slot")
            st = store.load_local()
            counts["holds"] = sum(1 for v in st.get("sessions", {}).values() if v.get("status") == "held")
        finally:
            srv.shutdown()
            srv.server_close()
            live.LOCAL, live.LOCAL_PORT = old_local, old_port
            shutil.rmtree(home, ignore_errors=True)
    return counts


def _one(hooks, ev: dict, counts: dict) -> None:
    event, data = ev.get("event", ""), dict(ev.get("data") or {})
    if event == "stop":
        data.setdefault("_ctx", data.pop("ctx_list", []))
    counts["events"] += 1
    try:
        out = hooks.handle(event, data)
    except Exception:  # noqa: BLE001 expected: counted below. A replay counts what Deck does; a crash in one event is not the day's result
        counts["errors"] = counts.get("errors", 0) + 1
        return
    if not out:
        return
    try:
        o = json.loads(out)
    except ValueError:
        o = {"plain": out}
    h = o.get("hookSpecificOutput") or {}
    if h.get("permissionDecision") == "deny":
        counts["denies"] += 1
    if "updatedToolOutput" in h:
        counts["trims"] += 1
    if o.get("decision") == "block":
        counts["blocks"] += 1
    if "reborn" in str(o.get("systemMessage") or ""):
        counts["rebirths"] += 1
    text = h.get("additionalContext") or o.get("reason") or o.get("plain") or ""
    if text:
        kind = ("recall" if "DECK memory" in text else "brief" if text.startswith("DECK rev") else
                "instruction" if "DECK instructs" in text else "card" if "DECK CARD" in text or "changed since" in text
                else event)
        counts["injected_lines"] += text.count("\n") + 1
        counts["injected_bytes"] += len(text.encode())
        k = counts["by_kind"].setdefault(kind, [0, 0])
        k[0] += 1
        k[1] += len(text.encode())


def text(c: dict, label: str = "") -> str:
    kinds = ", ".join(f"{k} {n}x {b:,} B" for k, (n, b) in sorted(c["by_kind"].items()))
    return (f"{label}{c['events']} events: {c['denies']} denies, {c['holds']} held at the end, {c['slot_moves']} slot moves, "
            f"{c['rebirths']} rebirths, {c['blocks']} blocked stops, {c['trims']} outputs cut; injected "
            f"{c['injected_lines']} lines, {c['injected_bytes']:,} bytes ({kinds or 'none'})"
            + (f"; {c['errors']} events failed" if c.get("errors") else ""))
