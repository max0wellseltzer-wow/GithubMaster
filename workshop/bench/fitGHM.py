"""fitGHM.py: reads a repo (languages, size, tests, CI, history) and names the stacks that fit it, each with its reason.

    python -B workshop/bench/fitGHM.py <repo> [--json]     the pick, one reason a line, then the `ghm apply` line
    python -B workshop/bench/fitGHM.py --selftest

Idea #55 of workshop/research/2026-12-18_full-use/IDEAS.md (`ghm fit`); `ghm plan` may call it (a WIRING line, not
done here). Reads only; installs nothing. The base is `frugal` (the conservative default, Max 2026-12-10) unless the
repo is empty (`knowing`, made for seeds) or laid out as a project (`full`); a layer is added only for a fact read
from the repo, and each reason carries that fact. Where workshop/bench/STACKS.md has the stack's measured start
bytes, the reason says them. Cost every session: 0 (on demand). Measured: not measured.
"""

from __future__ import annotations

import json
import re
import subprocess
import sys
import tempfile
from collections import Counter
from pathlib import Path

GM = Path(__file__).resolve().parents[2]
SKIP = {".git", "node_modules", ".venv", "venv", "__pycache__", "dist", "build", "graphify-out", "target"}
LANG = {".py": "python", ".js": "javascript", ".ts": "typescript", ".tsx": "typescript", ".rs": "rust", ".go": "go",
        ".java": "java", ".cs": "csharp", ".cpp": "cpp", ".c": "c", ".rb": "ruby", ".php": "php", ".kt": "kotlin",
        ".swift": "swift", ".ps1": "powershell", ".sh": "shell", ".md": "markdown"}
BIG_FILES = 2000
LONG_HISTORY = 500


def facts(repo: Path) -> dict:
    files, langs, size, tests = 0, Counter(), 0, 0
    for f in repo.rglob("*"):
        if not f.is_file() or SKIP & set(f.relative_to(repo).parts):
            continue
        files += 1
        try:
            size += f.stat().st_size
        except OSError:
            pass
        if f.suffix in LANG:
            langs[LANG[f.suffix]] += 1
        rel = f.relative_to(repo).as_posix().lower()
        if re.search(r"(^|/)(tests?|spec)(/|$)|(^|/)test_[^/]*\.py$|_test\.(py|go)$|\.(test|spec)\.[jt]sx?$", rel):
            tests += 1
    ci = [p for p in (".github/workflows", ".gitlab-ci.yml", "azure-pipelines.yml", ".circleci") if (repo / p).exists()]
    try:
        commits = int(subprocess.run(["git", "-C", str(repo), "rev-list", "--count", "HEAD"], capture_output=True,
                                     text=True, timeout=20).stdout.strip() or 0)
    except (OSError, ValueError, subprocess.TimeoutExpired):
        commits = 0
    secrets = any((repo / n).exists() for n in (".env", ".env.example", "Dockerfile", "docker-compose.yml", "terraform"))
    project = all((repo / d).is_dir() for d in ("docs", "src")) or (repo / "CONSTITUTION.md").is_file()
    code = sum(n for k, n in langs.items() if k != "markdown")
    return {"files": files, "bytes": size, "languages": dict(langs.most_common(5)), "code_files": code,
            "test_files": tests, "ci": ci, "commits": commits, "deploy_or_env": secrets, "project_layout": project}


def stack_start_bytes(stacks_md: Path) -> dict:
    """{stack: 'N bytes'} from STACKS.md rows `| **stack X** | ... | read at start | ...`."""
    out = {}
    try:
        text = stacks_md.read_text(encoding="utf-8", errors="ignore")
    except OSError:
        return out
    for m in re.finditer(r"^\| \*\*stack ([\w-]+)\*\* \|[^|]*\|[^|]*\|[^|]*\| ([\d,]+ bytes)", text, re.M):
        out[m.group(1)] = m.group(2)
    return out


def pick(f: dict, measured: dict) -> list:
    """[(stack, reason)], base first."""
    if f["code_files"] == 0 and f["files"] < 20:
        out = [("knowing", f"{f['files']} files, no code: a seed that must know what it holds")]
    elif f["project_layout"]:
        out = [("full", "laid out as a project (src/ and docs/, or a CONSTITUTION.md)")]
    else:
        out = [("frugal", "the conservative default: few pieces, each aimed at a measured cost")]
    if f["files"] >= BIG_FILES:
        out.append(("recall", f"{f['files']} files (>= {BIG_FILES}): find by cards, never read it whole"))
    if f["test_files"]:
        out.append(("quality", f"{f['test_files']} test files: failing loops refused, tests of what changed run"))
    if f["deploy_or_env"]:
        out.append(("safe", "an .env, Dockerfile, compose or terraform file: secrets and pushes to main caught"))
    if f["commits"] >= LONG_HISTORY:
        out.append(("history", f"{f['commits']} commits (>= {LONG_HISTORY}): hot files, reverts, bus factor on demand"))
    if f["ci"]:
        out.append(("probes", f"CI at {', '.join(f['ci'])}: catch what its tests miss before it goes red"))
    return [(s, r + (f"; measured start {measured[s]}" if s in measured else "")) for s, r in out]


def report(repo: Path, as_json: bool = False) -> str:
    f = facts(repo)
    picks = pick(f, stack_start_bytes(GM / "workshop/bench/STACKS.md"))
    if as_json:
        return json.dumps({"repo": str(repo), "facts": f, "stacks": [{"stack": s, "why": r} for s, r in picks]})
    langs = ", ".join(f"{k} {n}" for k, n in f["languages"].items()) or "none"
    lines = [f"FIT {repo}: {f['files']} files, {f['bytes'] // 1024} KB, languages {langs}, tests {f['test_files']}, "
             f"CI {'yes' if f['ci'] else 'no'}, commits {f['commits']}"]
    lines += [f"  {s:<8} {r}" for s, r in picks]
    lines.append(f"apply: ghm apply {repo} {' '.join(s for s, _ in picks)}   (see first: ghm plan {repo} {picks[0][0]})")
    return "\n".join(lines)


def selftest() -> int:
    with tempfile.TemporaryDirectory() as tmp:
        empty = Path(tmp) / "empty"
        empty.mkdir()
        (empty / "README.md").write_text("x")
        assert [s for s, _ in pick(facts(empty), {})] == ["knowing"], pick(facts(empty), {})
        app = Path(tmp) / "app"
        (app / "tests").mkdir(parents=True)
        (app / ".github/workflows").mkdir(parents=True)
        (app / "main.py").write_text("print(1)\n")
        (app / "tests/test_main.py").write_text("def test(): pass\n")
        (app / ".env").write_text("A=1\n")
        f = facts(app)
        assert f["languages"]["python"] == 2 and f["test_files"] == 1 and f["ci"] and f["deploy_or_env"], f
        got = [s for s, _ in pick(f, {"quality": "0 bytes"})]
        assert got == ["frugal", "quality", "safe", "probes"], got
        assert "measured start 0 bytes" in dict(pick(f, {"quality": "0 bytes"}))["quality"]
        md = Path(tmp) / "S.md"
        md.write_text("| **stack lean** | a | ✓ | 3 | 80 bytes (~20 tokens) | x |\n", encoding="utf-8")
        assert stack_start_bytes(md) == {"lean": "80 bytes"}, stack_start_bytes(md)
        assert json.loads(report(app, True))["stacks"][0]["stack"] == "frugal"
    print("fitGHM selftest OK")
    return 0


def main() -> int:
    argv = sys.argv[1:]
    if "--selftest" in argv:
        return selftest()
    paths = [a for a in argv if not a.startswith("--")]
    if not paths or not Path(paths[0]).is_dir():
        print(__doc__)
        return 2
    print(report(Path(paths[0]).resolve(), "--json" in argv))
    return 0


if __name__ == "__main__":
    sys.exit(main())
