"""echo: a question already answered on these exact files is answered again from the record; the model never runs.
What it removes: the whole turn (and its full context re-read) when the same question is asked again with nothing
changed: "explain X", "what does Y do", "where is Z" asked twice, by Max or by a fresh session.
How it decides: at the prompt, the key is digest(repo root, tree key, the prompt in lower case with its spaces
folded). At Stop, the answer is kept only when the tree key is still the same: the turn changed nothing, so the
answer depends on the question and the files alone. A later prompt with the same key is blocked with that answer.
Off by default: it changes what Max gets back for a repeated prompt (a re-ask may mean "try again").
Escape: start the prompt with "?". Kept per repo, newest 200 answers.
Source: memoization of a pure function; content-addressed build caches (Bazel action cache).
"""
import time

from . import common

NAME = "echo"
ABOUT = "a question answered on these exact files, with nothing changed, is answered again from the record"
KEEP = 200


def _key(cwd: str, prompt: str) -> str:
    top, tree = common.root(cwd), common.tree_key(cwd)
    if not top or not tree:
        return ""
    return common.digest(top, tree, " ".join(prompt.lower().split()))


def prompt(ev):
    p = ev.prompt.strip()
    if not p or p.startswith("?") or len(p) < 8:
        return None
    k = _key(ev.cwd, p)
    common.sess_save(ev.sid, NAME, {"key": k, "tree": common.tree_key(ev.cwd)} if k else {})
    hit = (common.load(NAME) or {}).get(k) if k else None
    if not hit:
        return None
    age = int((time.time() - hit.get("t", 0)) / 60)
    return {"block": f"Deck: this exact question was answered {age} min ago on exactly these files (nothing changed "
                     f"since), so the model was not asked again. Start with ? to ask it anyway.\n\n{hit['a'][:6000]}"}


def stop(ev):
    if ev.again:
        return None
    s = common.sess_load(ev.sid, NAME)
    if not s.get("key") or common.tree_key(ev.cwd) != s.get("tree"):
        return None  # the turn changed files: its answer is about a tree that is gone
    a = (ev.last_words or "").strip()
    if len(a) < 20:
        return None
    book = common.load(NAME) or {}
    book[s["key"]] = {"a": a[-6000:], "t": time.time()}
    if len(book) > KEEP:
        book = dict(sorted(book.items(), key=lambda kv: kv[1].get("t", 0))[-KEEP:])
    common.save(NAME, book)
    common.sess_save(ev.sid, NAME, {})
    return None


def cli(args: list) -> int:
    if args[:1] == ["clear"]:
        common.save(NAME, {})
        print("echo: cleared")
        return 0
    book = common.load(NAME) or {}
    print(f"echo: {len(book)} answers kept (deck lace echo clear empties it)")
    return 0
