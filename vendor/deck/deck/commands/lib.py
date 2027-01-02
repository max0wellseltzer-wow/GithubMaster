"""deck lib: the library: every skill, hook, MCP, agent, string, flow, doc... found by name, read in pages.

A page this session already read is not paged twice (--again pages it anyway).
"""
import os

from deck.base import args, store
from deck.handoff import library
from deck.sessions import live

USAGE = "scan FOLDER | lib find WORDS [--kind K] | lib get NAME [PAGE] | lib add KIND NAME WHERE WHAT | lib kinds"
JOB = "remember"
TOOL = None  # deck_lib_find and deck_lib_get are in deck/interfaces/mcp.py
EXAMPLES = [(["kinds"], "also:"), (["shelve"], "deck lib scan FOLDER")]


def run(a: list, as_json: bool) -> int:
    sub, a = (a[0] if a else "find"), a[1:]
    if sub == "kinds":
        print("\n".join(f"{k:10} {v}" for k, v in library.KINDS.items()))
        print("also: " + ", ".join(f"{x}->{k}" for x, k in library.ALIAS.items()))
    elif sub == "scan":
        root = os.path.abspath(os.path.expanduser(a[0] if a else "."))
        found = library.scan(root)
        print(f"scanned {root}: " + library.add(found, root))
    elif sub == "add" and len(a) >= 3:
        kind, sub_ = library.kind_of(a[0])
        if not kind:
            print(f"unknown kind {a[0]!r}: deck lib kinds")
            return 2
        print(library.add([{"kind": kind, "sub": sub_, "name": a[1], "where": a[2], "what": " ".join(a[3:])}]))
    elif sub == "find":
        kind = library.kind_of(args.flag(a, "--kind", ""))[0] if "--kind" in a else ""
        if not os.path.isfile(store.path("library.json")) and os.environ.get("DECK_LIVE_URL"):
            print(live.call("lib_find", text=" ".join(a), kind=kind, wait_ms=5000).get("text", ""))
            return 0
        hits = library.find(" ".join(a), kind)
        if as_json:
            args.out_json(hits)
        else:
            print("\n".join(map(library.line, hits)) or "(nothing in the library matches)")
    elif sub == "get" and a:
        n = int(a[1]) if len(a) > 1 and a[1].isdigit() else 1
        if not os.path.isfile(store.path("library.json")) and os.environ.get("DECK_LIVE_URL"):
            print(live.call("lib_get", text=a[0], page=n, wait_ms=5000).get("text", ""))
            return 0
        e = library.entry(a[0])
        if not e:
            print(f"nothing in the library by that name: {a[0]}")
            return 1
        room = store.path(os.path.join("reading_room", (args.sid() or "none")[:36] + ".json"))
        seen = store._read_json(room, []) if args.sid() else []
        here = f"{e['name']}#{n}"
        if here in seen and not args.boolean(a, "--again"):  # reading room: a page this session read is not paged twice
            print(f"{e['name']} page {n}: you read it earlier in this session (deck lib get {e['name']} {n} --again)")
            return 0
        print(library.page(e, n))
        if args.sid():
            os.makedirs(os.path.dirname(room), exist_ok=True)
            store._write_json(room, (seen + [here])[-200:])
        return 0
    else:
        print("deck lib scan FOLDER | find WORDS [--kind K] | get NAME [PAGE] [--again] | add KIND NAME WHERE WHAT | kinds")
        return 2
    return 0
