"""twins: functions copied between repos (deck, brain, forge, GithubMaster, assay, ...), so a fix to one copy
is not lost in the others.

Companion to the duplicate-code ratchet: the ratchet keeps deck's own copies going down; this looks ACROSS repos,
where no one repo's ratchet can see. Two functions are twins when their bodies have the same syntax tree once the
docstring is dropped (names, comments and spacing kept out of it: only the tree's shape and its names count).

  python -m deck.companions twins [REPO|FOLDER ...] [--min-lines 8] [--within] [--json]

Twins that sit in the same set of files are folded into one row (a copied file). By default a group counts only when it spans two or more repos; --within also lists copies inside one repo.
"""
import ast
import collections
import hashlib
import json
import sys
import warnings

from deck.companions import _scan


def shapes(text: str, min_lines: int) -> list | None:
    """(name, first line, hash) for each function at least min_lines long; None when the file does not parse."""
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")  # old files' invalid escapes are not our finding
            tree = ast.parse(text)
    except (SyntaxError, ValueError):
        return None
    out = []
    for node in ast.walk(tree):
        if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            continue
        if (node.end_lineno or node.lineno) - node.lineno + 1 < min_lines:
            continue
        body = node.body
        if body and isinstance(body[0], ast.Expr) and isinstance(getattr(body[0], "value", None), ast.Constant) \
                and isinstance(body[0].value.value, str):
            body = body[1:]
        if not body:
            continue
        sig = ast.dump(node.args) + "".join(ast.dump(s) for s in body)
        out.append((node.name, node.lineno, hashlib.sha1(sig.encode("utf-8")).hexdigest()[:12]))
    return out


def scan(found: dict, min_lines: int = 8, within: bool = False, unparsed: list | None = None) -> list:
    groups = collections.defaultdict(list)
    for repo, root in found.items():
        for rel in _scan.files(root, (".py",)):
            got = shapes(_scan.read(root, rel), min_lines)
            if got is None:
                if unparsed is not None:
                    unparsed.append(f"{repo}/{rel}")
                continue
            for name, line, h in got:
                groups[h].append({"repo": repo, "file": rel, "line": line, "name": name})
    # twins that live in the same set of files are one copied FILE, reported once with every function it shares
    byfiles = collections.defaultdict(list)
    for h, sites in groups.items():
        repos = {s["repo"] for s in sites}
        if len(sites) > 1 and (within or len(repos) > 1):
            byfiles[tuple(sorted({(s["repo"], s["file"]) for s in sites}))].append(sites)
    rows = []
    for files, sets in byfiles.items():
        rows.append({"repos": sorted({r for r, _ in files}), "files": [f"{r}/{f}" for r, f in files],
                     "functions": sorted({s["name"] for sites in sets for s in sites}),
                     "sites": [s for sites in sets for s in sites]})
    rows.sort(key=lambda r: (-len(r["functions"]), -len(r["files"]), r["files"][0]))
    return rows


def main(argv: list) -> int:
    min_lines = int(argv[argv.index("--min-lines") + 1]) if "--min-lines" in argv else 8
    names = [a for i, a in enumerate(argv) if not a.startswith("--") and (i == 0 or argv[i - 1] != "--min-lines")]
    unparsed = []
    rows = scan(_scan.roots(names), min_lines, "--within" in argv, unparsed)
    if "--json" in argv:
        print(json.dumps(rows, indent=1))
        return 0
    print(f"{len(rows)} sets of files sharing twin functions ({min_lines}+ lines each)"
          + (f"; {len(unparsed)} files skipped, not valid Python 3 (first: {unparsed[0]})" if unparsed else ""))
    for r in rows[:25]:
        names = ", ".join(r["functions"][:6]) + (f" +{len(r['functions']) - 6}" if len(r["functions"]) > 6 else "")
        print(f"  {len(r['functions']):3} functions in {len(r['files'])} files: {names}")
        for f in r["files"][:4]:
            print(f"        {f}")
    if len(rows) > 25:
        print(f"  ... {len(rows) - 25} more (--json for all)")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
