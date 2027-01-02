"""Every setting Deck has, in one place: what it does, its default, its value now. DECK_HOME/config.json holds the
ones that differ from the default.

deck config                      every setting, grouped, with its value (--json for data; MCP tool deck_config)
deck config KEY                  one setting and what it does
deck config KEY VALUE            change it (Max: a session reads settings, it does not change them)
deck config KEY --reset          back to the default
"""
import json

from deck.base import store

# key: (group, default, type, what it does)
KNOBS = {
    # starting by itself
    "live_autostart": ("start", True, bool, "the live link starts by itself at the first hook of the first session"),
    "connect_clients": ("start", True, bool, "deck install --everywhere also gives Deck to the other LLM apps it finds "
                                             "(Claude Desktop, Cursor, Windsurf, VS Code, Gemini CLI, Codex)"),
    "triggers": ("start", True, bool, "triggers fire (deck triggers): Deck acts by itself when something happens"),
    "trigger_dirs": ("start", [], list, "more folders of trigger TOML files"),
    # steering sessions
    "drift_limit": ("steer", 2, int, "edits outside the task's paths before a session is held"),
    "card_delta": ("steer", True, bool, "at each prompt, send the card lines that changed"),
    "recall": ("steer", True, bool, "at each prompt, send the notes that match it (never twice)"),
    "recall_top": ("steer", 3, int, "at most this many recalled notes per prompt"),
    "autorun": ("steer", False, bool, "sessions run safe strings (deck run NAME) with no permission prompt"),
    "trim": ("steer", True, bool, "cut long shell output to head, tail and error lines; the whole goes to a file"),
    "lock_remote": ("steer", "", str, "git remote whose refs/deck/slot fence deep work across machines (e.g. origin)"),
    # tokens and context
    "auto_cycle": ("tokens", True, bool, "a bloated desktop session is reborn from its card at Stop"),
    "switch_ask_tokens": ("tokens", 60000, int, "ask before /model re-sends a context bigger than this"),
    "keepalive": ("tokens", True, bool, "ping big parked sessions so their prompt cache stays warm"),
    "keepalive_minutes": ("tokens", 50, int, "minutes between keep-alive pings"),
    "keepalive_max": ("tokens", 8, int, "most pings in one parked stretch"),
    "keepalive_min_tokens": ("tokens", 100000, int, "only sessions at least this big are kept warm"),
    "pool_args": ("tokens", [], list, "extra arguments for warm pool workers (claude -p ...)"),
    # memory
    "memory_half_life_days": ("memory", 45, int, "a note's recency halves every this many days"),
    # strings, flows, queue
    "string_dirs": ("work", [], list, "more folders of string TOML files"),
    "flow_dirs": ("work", [], list, "more folders of flow TOML files"),
    "auto_approve": ("work", [], list, "strings the desktop worker runs from the queue without the user's approval "
                                       "(never confirm strings)"),
    "vars": ("work", {}, dict, "names filled into strings: {brain}, {forge}, any NAME"),
}
GROUPS = {"start": "STARTS BY ITSELF", "steer": "STEERING SESSIONS", "tokens": "TOKENS AND CONTEXT",
          "memory": "MEMORY", "work": "STRINGS, FLOWS, QUEUE"}


def value(key: str):
    cfg = store.config()
    return cfg[key] if key in cfg else KNOBS[key][1]


def parse(key: str, raw: str):
    typ = KNOBS[key][2]
    if typ is bool:
        low = raw.lower()
        if low in ("on", "true", "yes", "1"):
            return True
        if low in ("off", "false", "no", "0"):
            return False
        raise ValueError(f"{key} is on or off, not {raw!r}")
    if typ is int:
        try:
            return int(raw)
        except ValueError:
            raise ValueError(f"{key} is a whole number, not {raw!r}") from None
    if typ in (list, dict):
        try:
            v = json.loads(raw)
        except ValueError:
            if typ is list:  # a plain word list: deck config string_dirs ~/a ~/b
                return raw.split()
            raise ValueError(f"{key} is JSON like {json.dumps(KNOBS[key][1]) or '{}'}") from None
        if not isinstance(v, typ):
            raise ValueError(f"{key} is a JSON {typ.__name__}")
        return v
    return raw


def set_(key: str, raw: str | None) -> str:
    if key not in KNOBS:
        raise KeyError(f"no setting {key} (deck config lists them)")
    cfg = store.config()
    if raw is None:
        cfg.pop(key, None)
        store.save_config(cfg)
        return f"{key} = {show(KNOBS[key][1])} (default)"
    v = parse(key, raw)
    if v == KNOBS[key][1]:
        cfg.pop(key, None)
    else:
        cfg[key] = v
    store.save_config(cfg)
    return f"{key} = {show(v)}"


def show(v) -> str:
    if isinstance(v, bool):
        return "on" if v else "off"
    if isinstance(v, (list, dict)):
        return json.dumps(v)
    return str(v) if v != "" else '""'


def table() -> list:
    return [{"key": k, "group": g, "value": value(k), "default": d, "changed": value(k) != d, "about": a}
            for k, (g, d, _, a) in KNOBS.items()]


def text() -> str:
    out = []
    rows = table()
    for g, title in GROUPS.items():
        out.append(title)
        for r in rows:
            if r["group"] == g:
                out.append(f"  {'*' if r['changed'] else ' '} {r['key']:<22} {show(r['value']):<10} {r['about']}")
    out.append("* = changed from the default.  deck config KEY VALUE | deck config KEY --reset")
    return "\n".join(out)
