"""Behavior trees: Deck runs a job's steps with fallbacks, retries and conditions, with no model in the loop.

A tree is one TOML file in deck/trees/ (shared through this repo) or DECK_HOME/trees/ (this machine only):

    about = "Test whatever this repo is"
    tree = { sel = [
      { seq = [ { when = "file:pyproject.toml" }, { run = "py-tests", retry = 1 } ] },
      { run = "deck-selftest" },
    ] }

Nodes (each a table; `text` labels any of them):
    run = "STRING"     leaf: runs a string through every gate a string has (runner.run); exit 0 is success,
                       a queued string (exit 3) stops the whole tree as QUEUED. args = {K = "V"} fills it in.
    when = "COND"      leaf: a check with no side effects (below). True is success.
    seq = [...]        all in order; stops at the first failure.
    sel = [...]        the fallback: the first child that succeeds wins.
    tree = "NAME"      another tree, run here (depth is capped, so a loop cannot run forever).
    retry = N          on any node: try it up to N more times when it fails.
    invert = true      on any node: success and failure swap (not on QUEUED).

Conditions: file:PATH | nofile:PATH | repo:NAME (a sibling checkout: brain, forge) | env:NAME | where:cloud|desktop | ok:STRING (its last run passed) |
failed:STRING (its last run failed) | q:SOURCE FIELD OP VALUE (deck q finds a row) | not:COND.

Flow steps use the same parts: { text = "...", run = "A", fallback = "B", when = "COND" } or { tree = "NAME" }.
"""
import json
import os

from deck.base import core, store

OK, FAIL, QUEUED = "ok", "fail", "queued"
DEPTH = 8
MAX_RETRY = 5


def tree_dirs() -> list:
    return store.kind_dirs("trees")


def all_trees() -> dict:
    import tomllib
    out = {}
    for d in tree_dirs():
        for f in sorted(os.listdir(d)):
            if f.endswith(".toml"):
                try:
                    with open(os.path.join(d, f), "rb") as fh:
                        spec = tomllib.load(fh)
                except (OSError, ValueError) as e:  # ValueError: not TOML, or not UTF-8
                    spec = {"about": f"BROKEN: {e}", "broken": str(e)}
                spec["file"] = os.path.join(d, f)
                out[f[:-5]] = spec
    return out


def get(name: str) -> dict:
    trees = all_trees()
    if name not in trees:
        raise KeyError(f"no tree {name}. Have: {', '.join(trees) or 'none'}")
    if trees[name].get("broken"):
        raise ValueError(f"tree {name} is BROKEN: {trees[name]['broken']} ({trees[name]['file']})")
    if not isinstance(trees[name].get("tree"), dict):
        raise ValueError(f"tree {name} has no `tree = {{...}}` table ({trees[name]['file']})")
    return trees[name]


KINDS = ("run", "when", "seq", "sel", "tree")


def problems(node, path: str = "tree") -> list:
    """What is wrong with a node, before anything runs: no kind, two kinds, an empty list, a bad retry."""
    if not isinstance(node, dict):
        return [f"{path}: a node is a table, got {type(node).__name__}"]
    kinds = [k for k in KINDS if k in node]
    if len(kinds) != 1:
        return [f"{path}: needs exactly one of {', '.join(KINDS)} (has {', '.join(kinds) or 'none'})"]
    out = []
    r = node.get("retry", 0)
    if not isinstance(r, int) or r < 0 or r > MAX_RETRY:
        out.append(f"{path}: retry is a whole number 0..{MAX_RETRY}")
    k = kinds[0]
    if k in ("seq", "sel"):
        kids = node[k]
        if not isinstance(kids, list) or not kids:
            return out + [f"{path}.{k}: a non-empty list"]
        for i, kid in enumerate(kids):
            out += problems(kid, f"{path}.{k}[{i}]")
    elif not isinstance(node[k], str) or not node[k].strip():
        out.append(f"{path}.{k}: a non-empty string")
    elif k == "when":
        try:
            cond(node[k], dry=True)
        except ValueError as e:
            out.append(f"{path}.when: {e}")
    return out


def _last_run(name: str) -> dict | None:
    for r in reversed(core.state().get("runs", [])):
        if r.get("string") == name:
            return r
    return None


def cond(text: str, dry: bool = False) -> bool:
    """A condition: read-only. dry=True only checks that it parses (returns False)."""
    text = text.strip()
    if text.startswith("not:"):
        v = cond(text[4:], dry)
        return False if dry else not v
    kind, _, arg = text.partition(":")
    arg = arg.strip()
    if kind not in ("file", "nofile", "repo", "env", "where", "ok", "failed", "q") or not arg:
        raise ValueError(f"cannot read condition {text!r} (file: nofile: repo: env: where: ok: failed: q: not:)")
    if kind == "where" and arg not in ("cloud", "desktop"):
        raise ValueError(f"where:{arg} (cloud or desktop)")
    if dry:
        return False
    if kind in ("file", "nofile"):
        there = os.path.exists(os.path.expanduser(arg))
        return there if kind == "file" else not there
    if kind == "repo":
        from deck.run import runner
        return os.path.isdir(runner.repo_dir(arg))
    if kind == "env":
        return bool(os.environ.get(arg))
    if kind == "where":
        from deck.run import runner
        return runner.here() == arg
    if kind in ("ok", "failed"):
        r = _last_run(arg)
        return bool(r) and bool(r.get("ok")) == (kind == "ok")
    from deck.see import query
    got = query.run(arg.split())
    return bool(got.get("rows") or got.get("count") or got.get("groups"))


class Walk:
    """One run of a tree: what happened at each node, in order, for the screen and the log."""

    def __init__(self, dry: bool, by: str, echo, args: dict):
        self.dry, self.by, self.echo, self.args = dry, by, echo, args
        self.trail = []

    def note(self, depth: int, label: str, status: str):
        self.trail.append({"depth": depth, "node": label, "status": status})
        self.echo(f"{'  ' * depth}{status.upper():<6} {label}")


def label(node: dict) -> str:
    if node.get("text"):
        return node["text"]
    for k in KINDS:
        if k in node:
            v = node[k]
            return f"{k} {v}" if isinstance(v, str) else f"{k} ({len(v)})"
    return "?"


def tick(node: dict, w: Walk, depth: int = 0, stack: tuple = ()) -> str:
    tries = 1 + int(node.get("retry", 0) or 0)
    st = FAIL
    for i in range(tries):
        st = _once(node, w, depth, stack)
        if st != FAIL or w.dry:
            break
        if i + 1 < tries:
            w.echo(f"{'  ' * depth}retry {i + 1}/{tries - 1}: {label(node)}")
    if node.get("invert") and st != QUEUED:
        st = OK if st == FAIL else FAIL
        w.note(depth, "inverted: " + label(node), st)
    return st


def _held_back(name: str, args: dict, own) -> str:
    """'' when the string would run here now, else why not, as deck run NAME --dry says it."""
    from deck.run import runner
    if name.startswith("sys:"):  # an operated system's action: deck/run/operate.py asks for itself
        return ""
    spec = runner.all_strings().get(name)
    if not spec:
        return f"no string {name}"
    try:
        why = runner.args_no(args, own) or runner.check(name, spec, False, args) or runner.switched_off(name, spec, False, dry=True)
    except Exception as e:  # noqa: BLE001 a file whose values are of the wrong kind: the run would end on it as well
        return f"could not run: {type(e).__name__}: {e}"
    return why.replace("queue:", "would be queued: ")


def _once(node: dict, w: Walk, depth: int, stack: tuple) -> str:
    if "when" in node:
        st = OK if cond(node["when"]) else FAIL
        w.note(depth, label(node), st)
        return st
    if "run" in node:
        own = node.get("args") or {}
        if w.dry:  # a rehearsal goes on as if it had passed, and says what would stop it
            w.note(depth, f"{label(node)}  ({_held_back(node['run'], {**w.args, **own}, own) or 'would run'})", OK)
            return OK
        from deck.run import runner
        code = runner.run(node["run"], {**w.args, **own}, by=w.by, set_by_owner=own,
                          echo=lambda x: w.echo(f"{'  ' * (depth + 1)}{x}"))
        st = OK if code == 0 else QUEUED if code == 3 else FAIL
        w.note(depth, label(node), st)
        return st
    if "tree" in node:
        name = node["tree"]
        if name in stack or len(stack) >= DEPTH:
            w.note(depth, f"tree {name}: loop or too deep ({' > '.join(stack + (name,))})", FAIL)
            return FAIL
        w.note(depth, label(node), "enter")
        st = tick(get(name)["tree"], w, depth + 1, stack + (name,))
        w.note(depth, label(node), st)
        return st
    kind = "seq" if "seq" in node else "sel"
    want_stop = FAIL if kind == "seq" else OK
    st = OK if kind == "seq" else FAIL
    w.note(depth, label(node), "enter")
    for kid in node[kind]:
        got = tick(kid, w, depth + 1, stack)
        if got == QUEUED:
            st = QUEUED
            break
        if got == want_stop:
            st = got
            break
    w.note(depth, label(node), st)
    return st


def step_node(step: dict) -> dict | None:
    """A flow step as a tree: tree = NAME, or run with fallback and when. None when the step runs nothing."""
    if step.get("tree"):
        node = {"tree": step["tree"]}
    elif step.get("run"):
        node = {"run": step["run"]}
        if step.get("fallback"):
            node = {"sel": [node, {"run": step["fallback"]}]}
    else:
        return None
    if step.get("when"):
        node = {"seq": [{"when": step["when"]}, node]}
    return node


def run_node(node: dict, name: str = "", dry: bool = False, by: str = "", echo=print, args: dict | None = None) -> str:
    bad = problems(node)
    if bad:
        for b in bad:
            echo("bad tree: " + b)
        return FAIL
    w = Walk(dry, by, echo, args or {})
    st = tick(node, w, 0, (name,) if name else ())
    if not dry:
        try:
            with open(store.path("trees.jsonl"), "a", encoding="utf-8") as f:
                f.write(json.dumps({"t": store.now(), "tree": name or "(step)", "status": st, "by": by,
                                    "trail": [x for x in w.trail if x["status"] != "enter"]}) + "\n")
        except OSError as e:
            from deck.base import errlog
            errlog.note("bt.log", e)
    return st


def run(name: str, dry: bool = False, by: str = "", echo=print, args: dict | None = None) -> str:
    return run_node(get(name)["tree"], name, dry, by, echo, args)
