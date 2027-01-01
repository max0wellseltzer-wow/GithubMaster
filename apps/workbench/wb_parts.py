"""What a repo is made of: every code file as a part, with what it does (its own words), what it uses, what uses it, how to
test it, and how often it has been changed and mended. Read from the draft and git; nothing is run.
"""
from __future__ import annotations

import ast
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

from wb_core import GHM, Repo, git, load, save

# not the person's own code, or a copy of it: .claude/hooks/ and .claude/bin/ hold what GHM installed
SKIP = re.compile(r"(^|/)(archived?|node_modules|vendor|third_party|fixtures|evals|skeleton|templates?|graphify-out|dist|build/lib|\.venv|venv|site-packages)(/|$)"
                  r"|(^|/)workshop/(research|vaults)/|\.min\.js$|(^|/)\.claude/(hooks|bin)/")
CODE = {".py": "python", ".js": "js", ".mjs": "js", ".ts": "js", ".tsx": "js", ".jsx": "js", ".ps1": "shell", ".sh": "shell", ".rs": "other",
        ".go": "other", ".c": "other", ".cpp": "other", ".cs": "other", ".java": "other"}
IS_TEST = re.compile(r"(^|/)(tests?|__tests__)/|(^|/)test_[^/]*$|_test\.\w+$|\.(test|spec)\.\w+$|(^|/)conftest\.py$")
FIX = re.compile(r"\b(fix(e[sd]|ing)?|bugs?|broke[n]?|crash\w*|wrong|revert\w*|hotfix|regression)\b", re.I)
BRANCHES = (ast.If, ast.For, ast.While, ast.IfExp, ast.ExceptHandler, ast.BoolOp, ast.comprehension, ast.Assert)
VERSION = 5            # raise it when look() reads more: old readings are dropped
BIG = 600_000          # bytes: a longer file is data, not code


def first_words(text: str) -> str:
    """The first sentence of a docstring or a top comment."""
    text = " ".join((text or "").strip().split("\n\n")[0].split())
    cut = re.search(r"(?<=[a-z0-9)\]`'\"])[.:](?=\s+[A-Z(`]|\s*$)", text)
    return (text[:cut.start()] if cut else text)[:260]


def look_python(text: str) -> dict:
    tree = ast.parse(text)
    imports, named, funcs = set(), set(), []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            imports |= {(0, a.name) for a in node.names}
        elif isinstance(node, ast.ImportFrom):
            imports.add((node.level, node.module or ""))
            imports |= {(node.level, f"{node.module}.{a.name}" if node.module else a.name) for a in node.names}
        elif isinstance(node, ast.Constant) and isinstance(node.value, str) and node.value.endswith(".py") and len(node.value) < 200:
            named.add(node.value.replace("\\", "/"))
    holders = [(tree, "")] + [(c, c.name + ".") for c in tree.body if isinstance(c, ast.ClassDef)]
    for holder, prefix in holders:
        for f in holder.body:
            if isinstance(f, (ast.FunctionDef, ast.AsyncFunctionDef)):
                funcs.append({"name": prefix + f.name, "line": f.lineno, "end": f.end_lineno, "args": [a.arg for a in f.args.args],
                              "does": first_words(ast.get_docstring(f) or ""), "branches": sum(isinstance(n, BRANCHES) for n in ast.walk(f))})
    return {"does": first_words(ast.get_docstring(tree) or ""), "imports": sorted(imports), "names": sorted(named), "funcs": funcs,
            "branches": sum(isinstance(n, BRANCHES) for n in ast.walk(tree)),
            "selftest": any(f["name"] == "selftest" for f in funcs) and "--selftest" in text, "asks": "--selftest" in text}


def look_other(text: str, kind: str) -> dict:
    top = re.match(r"\s*(?:#!.*\n)?\s*(?:/\*+(.*?)\*/|((?:\s*(?://|#).*\n)+)|<#(.*?)#>)", text, re.S)
    said = re.sub(r"(?m)^\s*(\*|//+|#+)\s?", "", next((g for g in top.groups() if g), "")) if top else ""
    imports = sorted({(0, m) for m in re.findall(r"""(?:from|import|require\()\s*['"](\.[^'"]+)['"]""", text)}) if kind == "js" else []
    funcs = [{"name": m.group(1) or m.group(2), "line": text.count("\n", 0, m.start()) + 1, "end": 0, "args": [], "does": "", "branches": 0}
             for m in re.finditer(r"(?m)^\s*(?:export\s+)?(?:async\s+)?function\s*\*?\s*([\w$-]+)|^(?:pub\s+)?(?:func|fn)\s+(\w+)", text)]
    return {"does": first_words(said), "imports": imports, "names": [], "funcs": funcs, "selftest": False, "asks": False,
            "branches": len(re.findall(r"\b(if|for|while|case|catch|elif)\b", text))}


def history(repo: Repo) -> tuple[Counter, Counter, dict]:
    """Per file, over the last half year: commits, commits whose words say something was mended, and the last one's date."""
    changes, fixes, last = Counter(), Counter(), {}
    fix = when = None
    for line in git(repo.root, "log", "--since=180.days", "--no-merges", "--name-only", "--format=%x01%cs%x02%s").splitlines():
        if line.startswith("\x01"):
            when, words = line[1:].split("\x02", 1)
            fix = bool(FIX.search(words))
        elif line:
            changes[line] += 1
            fixes[line] += fix
            last.setdefault(line, when)
    return changes, fixes, last


def stacks(folder: Path) -> dict:
    """GHM only: piece name -> the stacks that hold it."""
    out = defaultdict(set)
    for path in (folder / "loadout" / "stacks").glob("*.txt"):
        for line in path.read_text(encoding="utf-8").splitlines():
            word = line.split("#")[0].split()
            if word and word[0] != "stack":
                out[word[0].rsplit("/", 1)[-1]].add(path.stem)
    return out


def file_wires(folder: Path) -> list:
    """GHM only: which part writes a file another reads, by blocksGHM's own reading. A name many share says nothing."""
    sys.path.insert(0, str(GHM / "workshop" / "bench"))
    try:
        import blocksGHM
        net = blocksGHM.network(folder)
    except Exception:                                   # the draft may hold code that does not parse yet
        return []
    finally:
        sys.path.pop(0)
    crowd = Counter(p for _, p, _ in net["wires"])
    return [(g, p, n) for g, p, n in net["wires"] if crowd[p] <= 12]


def scan(repo: Repo) -> dict:
    """{path: part}. Readings are kept per file and made again only for a file that changed."""
    keep = repo.data / "readings.json"
    kept = load(keep, {})
    kept = kept if kept.get("version") == VERSION else {"version": VERSION, "files": {}}
    names = [n for n in git(repo.draft, "ls-files", "-z").split("\0") if n]
    names += [n for n in repo.changed() if n not in names]
    looked = {}
    for rel in names:
        kind = CODE.get(Path(rel).suffix)
        path = repo.draft / rel
        if not kind or SKIP.search(rel) or not path.is_file():
            continue
        stat = path.stat()
        if stat.st_size > BIG:
            continue
        mark = [stat.st_mtime_ns, stat.st_size]
        old = kept["files"].get(rel)
        if old and old["mark"] == mark:
            looked[rel] = old
            continue
        text = path.read_text(encoding="utf-8", errors="replace")
        try:
            got = look_python(text) if kind == "python" else look_other(text, kind)
        except (SyntaxError, ValueError, RecursionError) as error:
            got = {**look_other("", kind), "broken": f"line {getattr(error, 'lineno', '?')}: {getattr(error, 'msg', error)}"}
        looked[rel] = {**got, "mark": mark, "kind": kind, "lines": text.count("\n") + 1}
    save(keep, {"version": VERSION, "files": looked})

    head = git(repo.root, "rev-parse", "HEAD").strip()
    slow = load(repo.data / "slow.json", {})                # git's history and the file wires: read again only for a new commit
    if slow.get("head") != head:
        slow = {"head": head, "history": history(repo), "wires": file_wires(repo.draft) if repo.is_ghm else []}
        save(repo.data / "slow.json", slow)
    changes, fixes, last = Counter(slow["history"][0]), Counter(slow["history"][1]), slow["history"][2]
    parts, stem, dotted = {}, defaultdict(list), {}
    held = stacks(repo.draft) if repo.is_ghm else {}
    installs = {str(Path(r).parent.as_posix()) for r in looked if r.endswith("/install.py")} if repo.is_ghm else set()
    for rel, got in looked.items():
        folder, file = str(Path(rel).parent.as_posix()), Path(rel).name
        piece = folder.rsplit("/", 1)[-1] if folder in installs else ""
        name = f"{piece}" if piece and file != "install.py" else f"{piece} (installer)" if piece else file
        if piece and file != "install.py" and sum(1 for r in looked if r.startswith(folder + "/") and r.count("/") == rel.count("/")) > 2:
            name = f"{piece} / {file}"
        test = bool(IS_TEST.search(rel))
        parts[rel] = {"path": rel, "name": name, "piece": piece, "block": "/".join(rel.split("/")[:-1][:3]) or "(top)", "kind": got["kind"], "does": got["does"],
                      "lines": got["lines"], "branches": got["branches"], "funcs": got["funcs"], "broken": got.get("broken", ""), "is_test": test,
                      "selftest": got["selftest"], "changes": changes[rel], "fixes": fixes[rel], "last": last.get(rel, ""), "stacks": sorted(held.get(piece, ())),
                      "uses": [], "used_by": [], "tests": [], "door": ""}
        stem[Path(rel).stem].append(rel)
        if rel.endswith(".py"):
            path = rel[:-3].removesuffix("/__init__")
            for ahead in ("", "src/"):
                if path.startswith(ahead):
                    dotted[path[len(ahead):].replace("/", ".")] = rel

    links = set()
    for rel, got in looked.items():
        here = Path(rel).parent
        for level, module in got["imports"]:
            if got["kind"] == "js":
                target = (repo.draft / here / module).resolve()
                for end in ("", ".js", ".ts", ".tsx", ".mjs", "/index.js", "/index.ts"):
                    try:
                        to = Path(str(target) + end).relative_to(repo.draft.resolve()).as_posix()
                    except ValueError:
                        break
                    if to in parts:
                        links.add((rel, to, "imports"))
                        break
                continue
            if level:
                base = here
                for _ in range(level - 1):
                    base = base.parent
                spot = (base / module.replace(".", "/")).as_posix() if module else base.as_posix()
                to = next((c for c in (spot + ".py", spot + "/__init__.py") if c in parts), None)
            else:
                beside = (here / (module.replace(".", "/") + ".py")).as_posix()
                same = stem.get(module, []) if "." not in module else []
                to = beside if beside in parts else dotted.get(module) or (same[0] if len(same) == 1 else None)
            if to and to != rel:
                links.add((rel, to, "imports"))
        for named in got["names"]:
            tail = named.split("/")[-1]
            fits = [r for r in stem.get(tail[:-3], []) if r.endswith("/" + named.lstrip("./")) or r == named]
            if len(fits) == 1 and fits[0] != rel and tail != "install.py":
                links.add((rel, fits[0], "runs"))
    if repo.is_ghm:
        links |= {(n, g, f"reads {p} from") for g, p, n in slow["wires"] if g in parts and n in parts}
    seen = {}
    for a, b, how in sorted(links):
        seen.setdefault((a, b), how)
    for (a, b), how in seen.items():
        parts[a]["uses"].append([b, how])
        parts[b]["used_by"].append([a, how])
        if parts[a]["is_test"] and how == "imports":
            parts[b]["tests"].append(a)
    for rel, part in parts.items():
        if part["is_test"] and rel.endswith(".py"):                  # a test named for its part, however it loads it
            fits = [r for r in stem.get(re.sub(r"^test_|_test$", "", Path(rel).stem), []) if not parts[r]["is_test"]]
            if len(fits) == 1 and rel not in parts[fits[0]]["tests"]:
                parts[fits[0]]["tests"].append(rel)
    for rel, part in parts.items():
        # a selftest kept in a file of its own and started through a part beside it (the workbench's is): it tests what it imports there
        proof = next((to for to, how in part["uses"] if how == "imports" and Path(to).stem.endswith("selftest") and Path(to).parent == Path(rel).parent), "")
        if proof and looked[rel].get("asks") and not part["selftest"]:
            parts[proof]["is_test"], parts[proof]["door"], part["door"] = True, rel, rel
            for to, how in [*parts[proof]["uses"], *(u for u in part["uses"] if u[1] == "runs")]:
                if how in ("imports", "runs") and Path(to).parent == Path(rel).parent and not parts[to]["selftest"]:
                    parts[to]["door"] = rel
    for part in parts.values():
        part["heat"] = round((1 + part["fixes"]) * (1 + part["changes"]) ** 0.5 * (1 + part["branches"]) ** 0.5, 1)
        part["test"] = test_of(repo, part)[1]
    return parts


def test_of(repo: Repo, part: dict) -> tuple[list, str]:
    """The narrowest command that says whether a part works, and its name. An empty command: nothing tests it."""
    rel, python = part["path"], repo.python()
    if part["selftest"]:
        return [python, "-B", rel, "--selftest"], "its own selftest"
    if part.get("door"):
        return [python, "-B", part["door"], "--selftest"], f"the selftest of {Path(part['door']).name}"
    if part["kind"] == "python":
        tests = [rel] if part["is_test"] and Path(rel).name != "conftest.py" else part["tests"][:6]
        if tests:
            many = f"{len(tests)} test files" if len(tests) > 1 else Path(tests[0]).name
            return [python, "-B", "-m", "pytest", "-x", "-q", "-p", "no:cacheprovider", *tests], many
    return [], ""
