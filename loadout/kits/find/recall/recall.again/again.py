"""Asked before: a session whose first prompt an earlier session here already answered is handed that answer.

    UserPromptSubmit hook:  python -S -B .claude/hooks/again.py
    python .claude/hooks/again.py "<a prompt>"      the earlier sessions it matches, with their answers
    python again.py --selftest

The same request comes back: a fix asked for again a week later, a report run each Monday, a question whose answer
was lost with its session. Each time the new session does the whole work over: reads the same files, runs the same
searches, writes the same answer, and pays for all of it on every later turn. This repo's transcripts hold the
earlier answer. At a session's first prompt (and the first after a /clear, which is a new session), its words are
matched against every earlier session's first prompt here, with budget.price's words() and first_prompt() (imported,
not copied). The match is stricter than the price tag's: at least SHARE of the smaller set of words and at least
LEAST words in common, since here an answer is handed over, not a cost. The best match or two (newest first among
equals) is told to the session once: the session id, its date, the files it edited or wrote, and its last answer,
cut to CUT characters. The session can then build on it, check it is still true, or tell the owner it was done
before, instead of starting from nothing. Silent when nothing matches that well.
Limits: words, not meaning: a request phrased in other words is missed, and one that shares many words but asks
another thing is shown (the session is told to check it fits). An earlier answer can be out of date; it is told as
what was said then, with its date. Past sessions are read once each and kept by size and time.
What is quoted goes through scrub.py first: <private> blocks and secrets do not reach the new session or the cache.
nearest: budget.price (the same matching, for a cost); memory.recipes (a recipe a session wrote); delta: here it is
the earlier session's own last answer and files, read from the transcript, written by no one.
Cost every session: no tokens unless an earlier session matches, then at most about 2 x CUT characters, once.
Standard library only.
"""

import json
import re
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
_BUDGET = (HERE if HERE.parent.name == ".claude" else next((p for p in HERE.parents if p.name == "kits"), HERE)) / "limit" / "budget"   # installed (in .claude/hooks): no folder above is asked
sys.path[:0] = [str(HERE)] + ([] if HERE.parent.name == ".claude" else [str(_BUDGET / "budget.price"), str(_BUDGET / "budget.window")])   # installed: beside it. Here: their pieces
import price_tag  # noqa: E402

SHARE = 0.7
LEAST = 4
SHOW = 2
CUT = 900
def _home() -> Path:
    """Private to the owner: the cache holds first prompts and last answers of transcripts, secrets among them. Not in the
    shared temp folder (any user reads it there, and may have made the folder first)."""
    mine = Path.home() / ".claude"
    return (mine if mine.is_dir() else Path(tempfile.gettempdir())) / "ghm-again"


HOME = _home()
EDITS = {"Edit", "Write", "MultiEdit", "NotebookEdit"}


def clean(text: str) -> str:
    """scrub.py's clean, loaded only when something is about to be quoted: later prompts do not pay for it."""
    import scrub
    return scrub.clean(text)


def outcome(path: Path) -> dict:
    """What an earlier session left: its first prompt, its first time, the files it wrote, its last answer."""
    seen = {"prompt": price_tag.first_prompt(path), "date": "", "files": [], "answer": ""}
    try:
        with path.open(encoding="utf-8", errors="replace") as handle:
            for line in handle:
                if '"assistant"' not in line and not seen["date"]:
                    continue
                try:
                    event = json.loads(line)
                except ValueError:
                    continue
                seen["date"] = seen["date"] or str(event.get("timestamp") or "")[:10] if isinstance(event, dict) else seen["date"]
                if not isinstance(event, dict) or event.get("type") != "assistant" or not isinstance(event.get("message"), dict):
                    continue
                parts = event["message"].get("content")
                for part in parts if isinstance(parts, list) else []:
                    if not isinstance(part, dict):
                        continue
                    if part.get("type") == "text" and part.get("text", "").strip():
                        seen["answer"] = part["text"].strip()
                    elif part.get("type") == "tool_use" and part.get("name") in EDITS:
                        name = str((part.get("input") or {}).get("file_path") or (part.get("input") or {}).get("notebook_path") or "")
                        if name and name not in seen["files"]:
                            seen["files"].append(name)
    except OSError:
        pass
    seen.update({key: clean(seen[key]) for key in ("prompt", "answer")})      # before any cut, and before the cache
    return seen


def earlier(folder: Path, skip: str, home: Path = HOME) -> list[dict]:
    """outcome() of every earlier session in the folder, read once each."""
    cache_path = home / (re.sub(r"[^A-Za-z0-9_-]", "-", str(folder))[-120:] + ".json")
    try:
        cache = json.loads(cache_path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        cache = {}
    fresh = {}
    for path in folder.glob("*.jsonl"):
        if path.stem == skip:
            continue
        stat = path.stat()
        mark = [stat.st_size, stat.st_mtime]
        fresh[path.name] = cache[path.name] if path.name in cache and cache[path.name][0] == mark else [mark, outcome(path)]
    home.mkdir(parents=True, exist_ok=True, mode=0o700)
    cache_path.write_text(json.dumps(fresh), encoding="utf-8")
    try:
        cache_path.chmod(0o600)
    except OSError:
        pass
    return [dict(seen, session=name[:-6]) for name, (_, seen) in fresh.items() if seen["prompt"] and seen["answer"]]


def alike(prompt: str, found: list[dict]) -> list[dict]:
    mine = price_tag.words(prompt)
    scored = []
    for seen in found:
        theirs = price_tag.words(seen["prompt"])
        common = len(mine & theirs)
        if theirs and common >= LEAST and common >= SHARE * min(len(mine), len(theirs)):
            scored.append((common / max(len(mine), len(theirs)), seen["date"], seen))
    return [seen for _, _, seen in sorted(scored, key=lambda row: (row[0], row[1]), reverse=True)[:SHOW]]


def told_as(hits: list[dict]) -> str:
    blocks = []
    for seen in hits:
        files = ", ".join(seen["files"][-6:]) or "none"
        prompt, answer = clean(seen["prompt"]), clean(seen["answer"])          # again: a cache may predate the scrub
        answer = answer if len(answer) <= CUT else answer[:CUT].rstrip() + " …(cut)"
        blocks.append(f"session {seen['session']} ({seen['date'] or 'no date'}), asked: {' '.join(prompt.split())[:160]}\n"
                      f"  files it edited: {files}\n  its last answer: {answer}")
    return ("[recall.again: an earlier session here was asked much the same. What it left, as it was then:\n"
            + "\n".join(blocks)
            + "\nCheck it fits this request and is still true (files may have changed since), then build on it rather "
              "than redo it; say to the owner that it was asked before.]")


def reply(told: dict, home: Path = HOME) -> str:
    transcript = Path(str(told.get("transcript_path") or ""))
    if told.get("hook_event_name") != "UserPromptSubmit" or not transcript.name or not transcript.parent.is_dir():
        return ""
    flag = home / "asked" / (re.sub(r"[^A-Za-z0-9_-]", "", str(told.get("session_id") or ""))[:80] or "none")
    if flag.exists():
        return ""
    home.mkdir(parents=True, exist_ok=True)
    try:
        home.chmod(0o700)
    except OSError:
        pass
    flag.parent.mkdir(parents=True, exist_ok=True)
    flag.write_text("", encoding="utf-8")
    try:
        import scrub  # noqa: F401
    except ImportError:      # without it nothing is quoted: an old answer may hold a key
        return ""
    hits = alike(clean(str(told.get("prompt") or "")), earlier(transcript.parent, transcript.stem, home))
    return told_as(hits) if hits else ""


def selftest() -> int:
    bad, root = [], Path(tempfile.mkdtemp())
    folder = root / "projects" / "-r"
    folder.mkdir(parents=True)
    def session(name, prompt, answer, date="2026-11-20"):
        rows = [{"type": "user", "timestamp": f"{date}T09:00:00Z", "message": {"role": "user", "content": prompt}},
                {"type": "assistant", "timestamp": f"{date}T09:01:00Z", "message": {"content": [
                    {"type": "tool_use", "name": "Edit", "input": {"file_path": f"/r/{name}.py"}},
                    {"type": "text", "text": "working on it"}]}},
                {"type": "assistant", "message": {"content": [{"type": "text", "text": answer}]}}]
        (folder / f"{name}.jsonl").write_text("".join(json.dumps(row) + "\n" for row in rows), encoding="utf-8")
    session("old", "rotate the signing keys for the staging webhook service and update vault", "Rotated: new key id k7.")
    session("older", "rotate the signing keys for the staging webhook service and update vault", "Rotated: key k3.", "2026-10-01")
    session("other", "write a poem about autumn leaves falling softly", "Here is a poem.")
    session("long", "summarise every changelog entry since march for the release notes draft", "x" * 5000)
    (folder / "bad.jsonl").write_text('[1]\n{"type": "assistant", "message": "x"}\n', encoding="utf-8")   # planted lines must not stop recall
    ask = lambda prompt, sid: reply({"hook_event_name": "UserPromptSubmit", "session_id": sid, "prompt": prompt,  # noqa: E731
                                     "transcript_path": str(folder / f"{sid}.jsonl")}, root / "state")
    said = ask("please rotate the signing keys for the staging webhook service, then update vault", "now1")
    bad += ["a request asked before was not handed its answer"] * ("Rotated: new key id k7." not in said)
    bad += ["the files the earlier session edited were not named"] * ("/r/old.py" not in said)
    bad += ["the earlier session's date was not told"] * ("2026-11-20" not in said)
    bad += ["the newer of two equal matches was not first"] * (said.find("k7") > said.find("k3") >= 0)
    bad += ["a middle answer was told instead of the last"] * ("working on it" in said)
    bad += ["the second prompt of a session was answered again"] * bool(ask("rotate the signing keys for the staging webhook", "now1"))
    bad += ["a request like none before was answered"] * bool(ask("draw a lighthouse at night with heavy fog", "now2"))
    bad += ["a loose match was answered"] * bool(ask("rotate the tyres on the staging car", "now3"))
    long = ask("summarise every changelog entry since march for the release notes draft", "now4")
    bad += ["a long answer was not cut"] * ("…(cut)" not in long or len(long) > CUT + 800)
    key, pw = "ghp_" + "q7Rk2ZtB9wLxC4mN" + "8vYpD1sHf5JgT3aE6uKo", "Vq8mZ2" + "rT5wLx"
    asked = "reconnect the billing importer to the production database again"
    session("leaky", f"{asked} <private>for ACME</private>", f"Used postgres://admin:{pw}@db.internal/billing "
            f"<private>client fee 40k</private> " + "x " * ((CUT - 130) // 2) + key)          # the key lies across the cut
    told = ask(asked, "now5")
    kept = "".join(p.read_text(encoding="utf-8") for p in (root / "state").glob("*.json"))
    bad += ["the earlier answer was not handed over"] * ("db.internal/billing" not in told)
    for what, text in (("the session", told), ("the cache", kept),
                       ("the session, from a cache written before",
                        told_as([{"session": "s", "date": "", "files": [], "prompt": asked, "answer": f"{key} <private>ACME</private>"}]))):
        bad += [f"a password, key or private text reached {what}"] * any(x in text for x in (pw, key[:12], "ACME", "40k"))
    bad += ["the session's own transcript was counted"] * any(s["session"] == "old" for s in earlier(folder, "old", root / "state"))
    import os
    cached = list((root / "state").glob("*.json"))
    bad += ["the cache of old answers was not written"] * (not cached)
    bad += ["the cache of old answers (prompts, answers, secrets) is readable by other users"] * (
        os.name == "posix" and any(p.stat().st_mode & 0o077 for p in [*cached, root / "state"]))
    bad += ["the cache is kept in the shared temp folder"] * (Path(tempfile.gettempdir()) in HOME.parents and (Path.home() / ".claude").is_dir())
    for item in bad:
        print("  " + item)
    print("RECALL AGAIN FAILED" if bad else "RECALL AGAIN OK")
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    if sys.argv[1:] and not sys.argv[1].startswith("-"):
        import os
        slug = re.sub(r"[^A-Za-z0-9]", "-", str(Path(os.environ.get("CLAUDE_PROJECT_DIR") or ".").resolve()))
        hits = alike(" ".join(sys.argv[1:]), earlier(Path.home() / ".claude" / "projects" / slug, ""))
        print(told_as(hits) if hits else "no earlier session asked that")
        sys.exit(0)
    try:
        event = json.loads(sys.stdin.read() or "{}")
        event = event if isinstance(event, dict) else {}
        said = reply(event)
        if said:
            sys.stdout.reconfigure(encoding="utf-8", errors="replace")
            print(said)
    except Exception:                                        # no answer is better than a wrong one
        pass
    sys.exit(0)
