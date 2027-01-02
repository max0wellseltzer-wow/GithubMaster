"""Deck memory as a standalone MCP server (roadmap step 12): the memory without Deck's workflow (no tasks, slot or
holds). Any MCP client gets a memory that learns from use:

  remember   a note; on a key that exists, a revision (the old text kept, with why)
  recall     notes ranked by match x how often sessions opened them x recency, links learned from misses included
  get        one note (a use: it ranks higher next time); history=true shows what it was and why it changed
  forget     archive a note: out of every recall, still readable by key
  files      the files a session read and edited (its working set)
  lessons    what keeps recurring across finished work
  questions / ask / answer   open questions, until someone knows
  memory_report  used, cold, stale, near duplicates; what memory saves

The same store as Deck (DECK_HOME), so a project that also runs Deck shares this memory with it.
    deck memory-mcp                                         stdio server
    deck install-memory FOLDER                              registers it in FOLDER/.mcp.json as "deck-memory"
    {"mcpServers": {"deck-memory": {"command": "python", "args": ["-B", "<deck>/deck/memmcprun.py"]}}}
"""
import os
import pathlib

from deck.interfaces import mcp

S, I, B, A = mcp.S, mcp.I, mcp.B, mcp.A
_opt = mcp._opt

INSTRUCTIONS = """Deck memory: a shared memory that learns which notes are worth reading.
- Before asking the user or searching files for something a past session may have learned: recall WORDS.
- get KEY only what helps: opening a note tells the memory it was useful; ignored notes sink.
- remember what you learn (a fact, a fix, a dead end: "tried X, failed because Y"). To correct a note, remember the
  same key with because=WHY: the old text is kept as "was X because WHY", so the dead fact does not come back.
- ask an open question you could not settle; answer it when you can.
- A note marked "maybe stale" names a file that changed after it was written: check before relying on it."""

TOOLS = {
    "remember": ("Save a note. On a key that exists, a revision: the old text is kept, with why it changed.",
                 {"key": (S, "short key", True), "text": (S, "the note", True), "tags": (A, "tags", False),
                  "because": (S, "on a revision: why the old text no longer holds", False),
                  "files": (A, "files the note is about (it is marked maybe stale when they change)", False)},
                 lambda d: ["note", d["key"], d["text"]] + sum((["--tag", x] for x in d.get("tags") or []), [])
                 + _opt("--because", d.get("because")) + sum((["--file", x] for x in d.get("files") or []), [])),
    "recall": ("Notes ranked by match, use and recency (lessons, episodes, questions included). Prints NOTHING IN "
               "MEMORY MATCHES when none do.",
               {"words": (S, "a few words for what you need", True), "n": (I, "how many, default 5", False),
                "tag": (S, "only notes with this tag", False)},
               lambda d: ["recall", *d["words"].split()] + _opt("--n", d.get("n")) + _opt("--tag", d.get("tag"))),
    "get": ("Read one note (a use: it ranks higher next time). history=true: what it was and why it changed.",
            {"key": (S, "note key", True), "history": (B, "earlier versions too", False)},
            lambda d: ["get", d["key"]] + (["--history"] if d.get("history") else [])),
    "forget": ("Archive a note: it leaves every recall; get KEY still reads it.", {"key": (S, "note key", True)},
               lambda d: ["memory", "archive", d["key"]]),
    "files": ("The files a session read and edited, most edited first.",
              {"of": (S, "session id, default this one", False)}, lambda d: ["workset"] + ([d["of"]] if d.get("of") else [])),
    "lessons": ("What keeps recurring across finished work (files, steps, watch items, what not to redo).", {},
                lambda d: ["lessons"]),
    "questions": ("Open questions.", {}, lambda d: ["questions"]),
    "ask": ("Record an open question.", {"text": (S, "the question", True)}, lambda d: ["ask", d["text"]]),
    "answer": ("Answer an open question: it becomes a fact.", {"key": (S, "question key", True),
                                                               "text": (S, "the answer", True)},
               lambda d: ["answer", d["key"], d["text"]]),
    "memory_report": ("Memory health: used, cold, stale, near duplicates, and what memory saves.", {},
                      lambda d: ["memory"]),
}


def serve(inp=None, out=None) -> int:
    return mcp.serve(inp, out, TOOLS, INSTRUCTIONS, "deck-memory")


def install(folder: str) -> str:
    import json
    from deck.handoff import hooks
    folder = hooks._folder(folder)
    p = os.path.join(os.path.expanduser(folder), ".mcp.json")
    cfg = json.loads(pathlib.Path(p).read_text(encoding="utf-8")) if os.path.isfile(p) else {}
    entry = hooks.mcp_entry()
    entry["args"] = [x.replace("mcprun.py", "memmcprun.py") for x in entry["args"]]
    cfg.setdefault("mcpServers", {})["deck-memory"] = entry
    with open(p, "w", encoding="utf-8") as f:
        json.dump(cfg, f, indent=2)
    return f"MCP server deck-memory in {p}"
