"""blocksGHM: GithubMaster's pieces as blocks with ports, and the wires between them.

A piece talks to other pieces through files: a hook saves `plan-guard.json`, another loads it; one writes
`.claude/switchboard.json`, the doctor reads it. Nobody wrote these wires down, so a piece could lose its
reader or its feeder and nothing said so (2026-12-18: the doctor did not read switchboard.json and called
eleven running hooks dead). This reads every piece's code, finds the file names it uses, and sorts each use:

    gives  the line saves, writes, appends or dumps the name
    needs  the line loads, reads or opens the name

A port is a file name (`ghm-switchboard.json`, `.claude/briefs.json`). A block is a domain: loadout/<kind>/<family>
(guards/dupes, kits/find), .claude/hooks, workshop/bench. A wire joins a giver to a needer of the same port.

    python -B workshop/bench/blocksGHM.py                 the blocks, each with its ports, and the wires across blocks
    python -B workshop/bench/blocksGHM.py wires [PORT]    every wire, or the pieces on one port
    python -B workshop/bench/blocksGHM.py loose           ports needed that nothing gives, given that nothing reads
    python -B workshop/bench/blocksGHM.py discover        near-miss ports (one name read, a close one written: a likely
                                                          cut wire) and the wires across blocks nobody wrote down
    python -B workshop/bench/blocksGHM.py stacks          a stack that holds the needer of a port and none of the pieces
                                                          that give it, so that needer never has anything to say
    python -B workshop/bench/blocksGHM.py check           exit 1 when a hook installed here needs a port nothing gives,
                                                          or a stack has an unfed piece
    python -B workshop/bench/blocksGHM.py --json          the whole network, for other tools
    python -B workshop/bench/blocksGHM.py --selftest

A piece may state ports the reader cannot see (a name built at run time) in a module line:
    PORTS = {"gives": ["x.json"], "needs": ["y.json"]}
Heuristic, not proof: a name on a line with no verb is not counted; `loose` lists outputs people read too.
"""
from __future__ import annotations

import ast
import difflib
import json
import re
import sys
import tempfile
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
WHERE = ("loadout", ".claude/hooks", "workshop/bench", "workshop/lab")
SKIP = re.compile(r"(^|/)(archived|evals|tests?|fixtures|__pycache__|node_modules|scratch|out|worktrees)(/|$)|(^|/)test_[^/]*$")
PORT = re.compile(r"^[\w.\-/]*?[\w\-]{3,}\.(json|jsonl|txt|md|tsv|ndjson|log|lock)$")
GIVE = re.compile(r"\b(save|write_text|write|writelines|dump|touch|mkstemp)\b|['\"][wa]b?\+?['\"]")
NEED = re.compile(r"\b(load|loads|read_text|read|readlines|open|is_file|exists)\b")
NOISE = {"README.md", "SKILL.md", "CLAUDE.md", "AGENTS.md", "package.json", "requirements.txt", "plugin.json",
         "marketplace.json", "tsconfig.json", "LICENSE.md", "CONTRACT.md", "CONSTITUTION.md"}


def block_of(rel: str) -> str:
    parts = rel.split("/")
    if parts[0] == "loadout":
        return "/".join(parts[1:3]) if len(parts) > 3 else "loadout"
    if rel.startswith(".claude/hooks"):
        return ".claude/hooks"
    return "/".join(parts[:2])


def pieces(root: Path):
    """Each piece once: an installed hook that is a copy of a loadout piece of the same name counts as that piece."""
    sources = {path.name for path in (root / "loadout").rglob("*.py")} if (root / "loadout").is_dir() else set()
    for where in WHERE:
        base = root / where
        if base.is_dir():
            for path in sorted(base.rglob("*.py")):
                rel = path.relative_to(root).as_posix()
                if where == ".claude/hooks" and path.name in sources:
                    continue
                if not SKIP.search(rel):
                    yield rel, path


def port_name(text: str) -> str:
    text = text.replace("\\", "/")
    while text.startswith("./"):
        text = text[2:]
    return text if text.startswith("config/") else text.rsplit("/", 1)[-1]     # .claude/x.json and x.json: one port


def constants(tree: ast.AST, fixture: frozenset = frozenset()) -> dict:
    """NAME = "x.json" (or Path(...) / "x.json"), at any level: the name to its port."""
    out = {}

    def port_in(expr) -> str | None:
        for sub in ast.walk(expr):
            if isinstance(sub, ast.Constant) and isinstance(sub.value, str) and PORT.match(sub.value):
                return port_name(sub.value)
            if isinstance(sub, ast.Name) and sub.id in out:
                return out[sub.id]
        return None

    for _ in range(3):                                  # path = home / STATE; def where(): return path: names a step away
        for node in ast.walk(tree):
            if id(node) in fixture:
                continue
            if isinstance(node, (ast.Assign, ast.AnnAssign)) and node.value is not None:
                targets = node.targets if isinstance(node, ast.Assign) else [node.target]
                pairs = [(targets[0], node.value)] if len(targets) == 1 else []
                if pairs and isinstance(targets[0], ast.Tuple) and isinstance(node.value, ast.Tuple):
                    pairs = list(zip(targets[0].elts, node.value.elts))     # A, B = OUT / "a.json", OUT / "b.lock"
                for target, value in pairs:
                    if isinstance(target, ast.Name) and target.id not in out:
                        found = port_in(value)
                        if found and "/" not in found and re.search(r"['\"]config['\"]\s*\)?\s*/", ast.unparse(value)):
                            found = "config/" + found                       # Path("config") / "night.txt"
                        if found:
                            out[target.id] = found
            elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node.name not in out:
                for ret in ast.walk(node):
                    if isinstance(ret, ast.Return) and ret.value is not None and port_in(ret.value):
                        out[node.name] = port_in(ret.value)
                        break
    return out


def declared(tree: ast.AST) -> dict:
    for node in getattr(tree, "body", []):
        if isinstance(node, ast.Assign) and any(isinstance(t, ast.Name) and t.id == "PORTS" for t in node.targets):
            try:
                value = ast.literal_eval(node.value)
                return {k: set(map(port_name, value.get(k, []))) for k in ("gives", "needs")}
            except (ValueError, AttributeError):
                pass
    return {"gives": set(), "needs": set()}


def ports(text: str, installer: bool = False) -> dict:
    """The gives and needs of one piece's source. In an install.py only install() counts: the rest proves it."""
    try:
        tree = ast.parse(text)
    except SyntaxError:
        return {"gives": set(), "needs": set()}
    found = declared(tree)
    lines = text.splitlines()
    fixture = set()                                     # names a selftest makes up are not ports
    for fn in ast.walk(tree):
        if isinstance(fn, (ast.FunctionDef, ast.AsyncFunctionDef)) and (re.match(r"_?(selftest|test|check_self|demo)", fn.name)
                                                                   or installer and fn.name != "install"):
            fixture |= {id(sub) for sub in ast.walk(fn)}
    named = constants(tree, frozenset(fixture))
    for node in ast.walk(tree):
        if id(node) in fixture:
            continue
        port = None
        if isinstance(node, ast.Constant) and isinstance(node.value, str) and PORT.match(node.value):
            port = port_name(node.value)
        elif isinstance(node, ast.Name) and isinstance(node.ctx, ast.Load) and node.id in named:
            port = named[node.id]
        if not port or port.rsplit("/", 1)[-1] in NOISE or not hasattr(node, "lineno"):
            continue
        line = lines[node.lineno - 1]
        if line.lstrip().startswith("#") or (isinstance(node, ast.Constant) and re.match(r"\s*[A-Z_]\w*\s*=", line)):
            continue                                    # a comment, or the constant's own line: not a use
        if GIVE.search(line):
            found["gives"].add(port)
        elif NEED.search(line):
            found["needs"].add(port)
    return found


def network(root: Path = ROOT) -> dict:
    by_piece = {}
    for rel, path in pieces(root):
        got = ports(path.read_text(encoding="utf-8", errors="replace"), path.name == "install.py")
        if got["gives"] or got["needs"]:
            by_piece[rel] = got
    givers, needers = defaultdict(set), defaultdict(set)
    for rel, got in by_piece.items():
        for p in got["gives"]:
            givers[p].add(rel)
        for p in got["needs"]:
            needers[p].add(rel)
    try:                                                # a port the repo holds as a file is fed by the repo itself
        import subprocess
        tracked = subprocess.run(["git", "-C", str(root), "ls-files"], capture_output=True, text=True).stdout.split()
    except OSError:
        tracked = []
    for name in tracked:
        for p in (name, name.rsplit("/", 1)[-1]):
            if p in needers and p not in givers:
                givers[p].add("(repo file) " + name)
    wires = sorted((g, p, n) for p in givers for g in givers[p] for n in needers.get(p, ()) if g != n and not g.startswith("(repo file)"))
    return {"pieces": by_piece, "givers": givers, "needers": needers, "wires": wires}


def blocks(net: dict) -> dict:
    out = defaultdict(lambda: {"pieces": 0, "gives": set(), "needs": set()})
    for rel, got in net["pieces"].items():
        b = out[block_of(rel)]
        b["pieces"] += 1
        b["gives"] |= got["gives"]
        b["needs"] |= got["needs"]
    return out


def across(net: dict) -> list:
    return sorted({(block_of(g), p, block_of(n)) for g, p, n in net["wires"] if block_of(g) != block_of(n)})


# Ports a person writes (the owner's lists, notes and keys) or another program does: no piece is meant to give them.
BY_HAND = re.compile(r"^config/|(^|/)(CLAUDE\.local\.md|HANDOFF\.md|MEMORY\.md|kept-local\.txt|rates\.json|index\.md|"
                     r"feedback\.md|\.lsp\.json|\.claude\.json)$")


def person_fills(port: str, readers) -> bool:
    """A port a person or another program fills, or one only the bench's own cases make up."""
    return bool(BY_HAND.search(port)) or all(r.startswith("workshop/") for r in readers)


def loose(net: dict) -> tuple[list, list]:
    starved = sorted((p, sorted(net["needers"][p])) for p in net["needers"]
                     if p not in net["givers"] and not person_fills(p, net["needers"][p]))
    unread = sorted((p, sorted(net["givers"][p])) for p in net["givers"] if p not in net["needers"]
                    and not all(g.startswith(("workshop/", "(repo file)")) for g in net["givers"][p]))
    return starved, unread


def near_misses(net: dict) -> list:
    """A port read and never given, beside a given port of a close name and the same kind: a likely cut wire."""
    given = list(net["givers"])
    out = []
    for p in net["needers"]:
        if p not in net["givers"]:
            close = difflib.get_close_matches(p, given, n=1, cutoff=0.88)
            if close and close[0].rsplit(".", 1)[-1] == p.rsplit(".", 1)[-1]:
                out.append((p, close[0]))
    return sorted(out)


def check(net: dict, root: Path = ROOT) -> list[str]:
    """What breaks a live workspace: a hook installed here needs a port no piece gives and no file holds."""
    out = []
    for rel, got in sorted(net["pieces"].items()):
        if rel.startswith(".claude/hooks/") or (root / ".claude/hooks" / rel.rsplit("/", 1)[-1]).is_file():
            for p in sorted(got["needs"]):
                if p not in net["givers"] and not (root / p).exists() and p in dict(near_misses(net)):
                    out.append(f"cut wire    {rel} needs {p}; nothing gives it, but {dict(near_misses(net))[p]} is given")
    for stack, needer, port, givers in unfed(net, all_unfed(root)):
        out.append(f"unfed       stack {stack}: {needer} needs {port}, and nothing in the stack gives it ({', '.join(givers)} would)")
    return out


# A needer still worth having without the port: what it loses is small, and it says so by leaving it out.
EXTRA = {("packet.state", "last-test.txt"): "one line of the packet; the others come from git and the plan",
         ("budget.conductor", "ghm-packet.md"): "one fact of several; without a packet its tip is to write one",
         ("packet.state", "session-type.txt"): "the packet names the type if goal.word set one, and leaves it out if not",
         ("sleep.runner", "config/night.txt"): "the owner's own list of jobs; sleep.rent adds its line through settings_merge"}

# Ports that are no piece's output: the workspace's own settings, read when they are there, and locks, best absent.
STANDING = re.compile(r"(^|/)(\.mcp|switchboard)\.json$|\.lock$")


def piece_folder(rel: str) -> str:
    """loadout/kits/limit/cache/cache.price/cache_price.py -> cache.price; '' for a tool or a hook that is no piece."""
    folder = rel.split("/")[-2] if rel.startswith("loadout/") and rel.count("/") > 2 else ""
    return folder if "." in folder else ""


def unfed(net: dict, stacks: dict) -> list:
    """[(stack, needer, port, [givers])] where only pieces give the port and the stack holds none of them.
    A port that a tool gives, or that the repo keeps as a file, may be there anyway: not judged."""
    out = set()
    for port, readers in net["needers"].items():
        givers = {piece_folder(g) for g in net["givers"].get(port, ())}
        if not givers or "" in givers or STANDING.search(port):
            continue
        for stack, held in stacks.items():
            out |= {(stack, n, port, tuple(sorted(givers))) for n in map(piece_folder, readers)
                    if n in held and n not in givers and not givers & held and (n, port) not in EXTRA}
    return sorted(out)


def all_unfed(root: Path = ROOT) -> dict:
    """Every stack: the names of the pieces it installs, those of the stacks it includes too."""
    folder = root / "loadout/stacks"

    def held(name: str, inside: tuple = ()) -> set:
        out = set()
        path = folder / f"{name}.txt"
        for line in path.read_text(encoding="utf-8").splitlines() if path.is_file() and name not in inside else []:
            words = line.split("#")[0].split()
            if words:
                out |= held(words[1], (*inside, name)) if words[0] == "stack" and len(words) > 1 else {words[0].rstrip("/").rsplit("/", 1)[-1]}
        return out
    return {path.stem: held(path.stem) for path in sorted(folder.glob("*.txt"))}


def show(net: dict) -> None:
    for name, b in sorted(blocks(net).items()):
        print(f"[{name}] {b['pieces']} pieces, gives {len(b['gives'])}, needs {len(b['needs'])}")
    wires = across(net)
    print(f"\n{len(net['wires'])} wires, {len(wires)} across blocks:")
    for g, p, n in wires:
        print(f"  {g:28} --{p}--> {n}")


def selftest() -> int:
    problems = []
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        (root / ".claude/hooks").mkdir(parents=True)
        (root / "loadout/guards/plan/plan.base").mkdir(parents=True)
        (root / "loadout/guards/plan/plan.base/plan.py").write_text(
            'import hookkit\nSTATE = "plan-guard.json"\nhookkit.save(top, STATE, {})\n', encoding="utf-8")
        (root / ".claude/hooks/reader.py").write_text(
            'import hookkit\nx = hookkit.load(top, "plan-guard.json")\ny = hookkit.load(top, "plan-gaurd.json")\n'
            'PORTS = {"gives": ["made.json"]}\n', encoding="utf-8")
        net = network(root)
        if ("loadout/guards/plan/plan.base/plan.py", "plan-guard.json", ".claude/hooks/reader.py") not in net["wires"]:
            problems.append(f"a wire through a constant was not found: {net['wires']}")
        if ("guards/plan", "plan-guard.json", ".claude/hooks") not in across(net):
            problems.append("a wire across blocks was not found")
        if ("plan-gaurd.json", "plan-guard.json") not in near_misses(net):
            problems.append(f"a near miss was not found: {near_misses(net)}")
        if "made.json" not in net["pieces"][".claude/hooks/reader.py"]["gives"]:
            problems.append("declared PORTS were ignored")
        if not any("plan-gaurd.json" in f for f in check(net, root)):
            problems.append("check missed an installed hook's cut wire")
        for rel, code in {"a.eat/eat.py": 'import hookkit\nx = hookkit.load(top, "food.json")\n',
                          "a.cook/cook.py": 'import hookkit\nhookkit.save(top, "food.json", {})\n'}.items():
            (root / "loadout/kits/a" / rel).parent.mkdir(parents=True)
            (root / "loadout/kits/a" / rel).write_text(code, encoding="utf-8")
        (root / "loadout/stacks").mkdir()
        for name, text in {"cooks": "# has the giver\nkits/a/a.cook\n", "fed": "stack cooks\nkits/a/a.eat --flag\n",
                           "hungry": "kits/a/a.eat  # alone\n"}.items():
            (root / "loadout/stacks" / f"{name}.txt").write_text(text, encoding="utf-8")
        net = network(root)
        if unfed(net, all_unfed(root)) != [("hungry", "a.eat", "food.json", ("a.cook",))]:
            problems.append(f"the one unfed stack was not named: {unfed(net, all_unfed(root))}")
        if not any(f.startswith("unfed") for f in check(net, root)):
            problems.append("check missed an unfed stack")
        (root / "loadout/tool.py").write_text('import hookkit\nhookkit.save(top, "food.json", {})\n', encoding="utf-8")
        if unfed(network(root), all_unfed(root)):
            problems.append("a port a tool also gives was judged unfed")
    for p in problems:
        print("FAIL", p)
    print("blocksGHM selftest:", "FAIL" if problems else "ok")
    return 1 if problems else 0


def main(argv: list[str]) -> int:
    if "--selftest" in argv:
        return selftest()
    net = network()
    if "--json" in argv:
        print(json.dumps({"pieces": {k: {s: sorted(v) for s, v in g.items()} for k, g in net["pieces"].items()},
                          "wires": net["wires"]}, indent=1))
        return 0
    verb = argv[0] if argv else "show"
    if verb == "wires":
        for g, p, n in net["wires"]:
            if len(argv) < 2 or argv[1] in p:
                print(f"{g}  --{p}-->  {n}")
    elif verb == "loose":
        starved, unread = loose(net)
        hand = sorted(p for p in net["needers"] if p not in net["givers"] and person_fills(p, net["needers"][p]))
        print(f"filled by a person or another program, or bench cases ({len(hand)}): {', '.join(hand)}")
        for title, rows in ((f"needed, nothing gives ({len(starved)}):", starved),
                            (f"pieces' outputs nothing reads ({len(unread)}; a report for people, or a feature half built):", unread)):
            print(title)
            for p, who in rows:
                print(f"  {p:36} {', '.join(who[:3])}{' ...' if len(who) > 3 else ''}")
    elif verb == "discover":
        print("near misses (one name read, a close one written):")
        for p, q in near_misses(net):
            print(f"  needs {p:34} closest given: {q}")
        print("\nwires across blocks (the blocks already build together):")
        for g, p, n in across(net):
            print(f"  {g:28} --{p}--> {n}")
    elif verb == "stacks":
        rows = unfed(net, all_unfed())
        for stack, needer, port, givers in rows:
            print(f"{stack}: {needer} needs {port}, given only by {', '.join(givers)}")
        print(f"{len(rows)} unfed pieces in {len(all_unfed())} stacks ({len(EXTRA)} needers do fine without theirs: EXTRA)")
    elif verb == "check":
        faults = check(net)
        for f in faults:
            print(f)
        print("BLOCKS OK" if not faults else f"BLOCKS: {len(faults)} faults")
        return 1 if faults else 0
    else:
        show(net)
    sys.stdout.flush()
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
