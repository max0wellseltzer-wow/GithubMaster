"""preflight: before work starts, is the task already done? Code searches; a small model judges only the matches.

    python .claude/bin/preflight.py "<task words>" [--files F ...] [--base master] [--no-prs]
    python preflight.py --selftest

Code looks in four places for the task's words (3+ letters, common words dropped), and keeps a match only when it
holds at least half of them:
  BASE   commits on origin/<base> whose subject holds the words (`git log --grep`, one fetch; a fetch that fails
         is said, `BASE   not refreshed`, and the last line then names what was not read)
  PR     the newest 200 pull requests, any state, whose title holds them (`gh api`; skipped without gh)
  CARD   lines of the session cards (workshop/vaults/sessions/cards/*.md)
  UNDONE lines of workshop/vaults/sessions/UNDONE.md
  FILES  with --files: already.py's look (commits on the base and open PRs touching those files)
No match: NEW, and no model is asked. Matches: hookkit.ask (haiku, ~2,000 tokens fixed + the matches, capped)
reads only the task and the matched lines and answers DONE, PARTLY or NEW with one line of why.
The last line says it, and the exit code says the same:
    PREFLIGHT NEW: <why>         nothing found doing it: start                                          exit 0
    PREFLIGHT PARTLY: <why>      some of it landed: read the lines above, do only the rest               exit 0
    PREFLIGHT DONE: <why>        it landed already: check the named commit or PR, then stop or ask        exit 3
    PREFLIGHT UNJUDGED: <why>    matches, but no model to judge: read the lines above yourself            exit 0
Why: 7+ session cards found their task already on master (2026-11-29_iEnvLKeP: 2 of 8 "favorite tasks" were real);
the fix queue of 2026-12-13 had to re-check every item by hand. Reads only; writes nothing.
"""
from __future__ import annotations

import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)] + [str(p / "kits") for p in HERE.parents if p.name == "loadout"][:1]
try:
    from hookkit import ask
except ImportError:
    ask = lambda *a, **k: None  # noqa: E731

CARDS = Path("workshop/vaults/sessions/cards")
UNDONE = Path("workshop/vaults/sessions/UNDONE.md")
CAP = 8000                      # characters of matched lines sent to the model
KEEP = 8                        # matches kept per place
STOP = set("the and for with that this from into onto when what which then than have has had not but are was were "
           "its it's all any each every one two out off our your their them they you can could would should will "
           "make made does done do did fix add use new old run get set see".split())
SYSTEM = ("You decide whether a task is already done, from lines found in a repository's commits, pull requests, "
          "session notes and to-do list. Merged PRs and commits on the base count as landed; open PRs, closed-unmerged "
          "PRs and to-do lines do not. Answer with exactly one line: DONE, PARTLY or NEW, a colon, then why in under "
          "25 words naming the commit or PR. When unsure between two, pick the less finished one.")
# The verdict is the word a line opens with, then a colon, dash or stop, or nothing. Anywhere else it is prose:
# "This is not DONE yet" once read as DONE. An answer read wrong skips real work; UNJUDGED only asks to look.
VERDICT = re.compile(r"(?m)^\W*(?:(?i:verdict|answer)\W+)?(DONE|PARTLY|NEW)\b[*_`]*[ \t]*(?:[:.,;\u2013\u2014-]+[ \t]*(.*)|$)")


def words(text: str) -> list[str]:
    seen = []
    for w in re.findall(r"[a-z0-9][a-z0-9_.-]{2,}", text.lower()):
        w = w.strip(".-")
        if len(w) >= 3 and w not in STOP and w not in seen:
            seen.append(w)
    return seen


def score(line: str, want: list[str]) -> float:
    low = line.lower()
    return sum(w in low for w in want) / len(want) if want else 0.0


def best(lines: list[str], want: list[str], floor: float = 0.5) -> list[str]:
    scored = sorted(((score(ln, want), i, ln) for i, ln in enumerate(lines)), key=lambda t: (-t[0], t[1]))
    return [ln for s, _, ln in scored if s >= floor][:KEEP]


def git(repo: Path, *args: str) -> str:
    try:
        done = subprocess.run(["git", *args], cwd=repo, capture_output=True, text=True, encoding="utf-8",
                              errors="replace", timeout=60)
    except (OSError, subprocess.TimeoutExpired):
        return ""
    return done.stdout if done.returncode == 0 else ""


def base_hits(repo: Path, want: list[str], base: str, fetch: bool = True) -> tuple[list[str], bool]:
    """(the matches, whether origin/<base> is as new as asked). git() answers "" for a failed fetch and for a fetch's
    normal silence alike, so the fetch keeps its exit code here: after a failed one the search read whatever this
    checkout last had, and the answer was NEW with the task's commit already on the base (2026-12-26)."""
    fresh = True
    if fetch:
        try:
            # origin/<base> is named as the place to write: a clone that follows one branch has none otherwise
            fresh = subprocess.run(["git", "fetch", "-q", "origin", f"+refs/heads/{base}:refs/remotes/origin/{base}"],
                                   cwd=repo, capture_output=True, timeout=60).returncode == 0
        except (OSError, subprocess.TimeoutExpired):
            fresh = False
    ref = f"origin/{base}" if git(repo, "rev-parse", "--verify", "-q", f"origin/{base}").strip() else base
    greps = [a for w in want for a in ("--grep", w)]
    log = git(repo, "log", ref, "-i", "--format=%h %ad %s", "--date=short", "-n", "400", *greps)
    return best(log.splitlines(), want), fresh


def slug(repo: Path) -> str:
    url = git(repo, "remote", "get-url", "origin").strip().removesuffix(".git")
    m = re.search(r"github\.com[:/]+(?:git/)?([^/]+/[^/]+)$", url) or re.search(r"([^/]+/[^/]+)$", url)
    return m.group(1) if m and "/" in m.group(1) else ""


def pr_hits(repo: Path, want: list[str]) -> list[str] | None:
    """None when gh is missing or answers nothing (said, not hidden)."""
    name = slug(repo)
    if not shutil.which("gh") or not name:
        return None
    rows = []
    for page in (1, 2):
        try:
            done = subprocess.run(["gh", "api", f"repos/{name}/pulls?state=all&per_page=100&page={page}"],
                                  capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=60)
            got = json.loads(done.stdout) if done.returncode == 0 else None
        except (OSError, subprocess.TimeoutExpired, ValueError):
            got = None
        if not isinstance(got, list):
            return None if page == 1 else best(rows, want)
        for pr in got:
            state = "merged" if pr.get("merged_at") else pr.get("state", "?") + ("-draft" if pr.get("draft") else "")
            rows.append(f"#{pr.get('number')} {state} {(pr.get('merged_at') or pr.get('created_at') or '')[:10]} "
                        f"{pr.get('title', '')} [{(pr.get('head') or {}).get('ref', '')}]")
        if len(got) < 100:
            break
    return best(rows, want)


def note_hits(repo: Path, want: list[str]) -> tuple[list[str], list[str]]:
    cards = []
    folder = repo / CARDS
    for card in sorted(folder.glob("*.md")) if folder.is_dir() else []:
        if card.name == "README.md":
            continue
        for line in card.read_text(encoding="utf-8", errors="replace").splitlines():
            if line.startswith("- ") and len(line) > 12:
                cards.append(f"{card.stem}: {line[2:300]}")
    undone = (repo / UNDONE).read_text(encoding="utf-8", errors="replace").splitlines() if (repo / UNDONE).is_file() else []
    return best(cards, want), best([ln[2:400] for ln in undone if ln.startswith("- ")], want)


def file_hits(repo: Path, files: list[str], base: str) -> list[str]:
    """already.py's look, when it is there (this repo's skill), else the base commits touching the files."""
    for place in [repo / ".claude" / "skills" / "already-done"] + [p / ".claude" / "skills" / "already-done" for p in HERE.parents][:6]:
        if (place / "already.py").is_file():
            try:                                     # loaded by path: a skill's script, not a module to import
                spec = importlib.util.spec_from_file_location("already", place / "already.py")
                already = importlib.util.module_from_spec(spec)
                spec.loader.exec_module(already)
                out = [f"base {c}" for c in already.base_commits(files, base, cwd=repo, fetch=False)]
                prs = already.open_prs(files, already.repo_slug(cwd=repo)) or []
                return out[:KEEP] + [f"open {p}" for p in prs][:KEEP]
            except Exception:                        # noqa: BLE001 a borrowed reader that fails is skipped, not fatal
                break
    return [f"base {c}" for c in git(repo, "log", f"HEAD..origin/{base}", "--format=%h %ad %s", "--date=short", "--",
                                      *files).splitlines()][:KEEP]


def verdict(task: str, found: dict, unread: tuple = ()) -> tuple[str, str]:
    """(word, why). No matches: NEW without a call, naming only the places that were read (`unread`: BASE when the
    fetch failed, PR when the pull requests were not read). No model: UNJUDGED."""
    if not any(found.values()):
        where = ", ".join(["on the base" + " as last fetched" * ("BASE" in unread)] + ["in PRs"] * ("PR" not in unread))
        skipped = ", ".join(["the base as it is now"] * ("BASE" in unread) + ["PRs"] * ("PR" in unread))
        return "NEW", f"nothing {where}, cards or UNDONE.md holds half the task's words" + f" (not read: {skipped})" * bool(skipped)
    shown = "\n".join(f"{place} {line}" for place, lines in found.items() for line in lines or [])[:CAP]
    answer = ask(f"TASK: {task}\n\nFOUND:\n{shown}", system=SYSTEM) or ""
    m = VERDICT.search(answer)
    if not m:
        return "UNJUDGED", "matches found (above); no model answer to judge them"
    return m.group(1), ((m.group(2) or "").strip() or "the model gave no reason")[:240]


def preflight(task: str, repo: Path = Path("."), files: list[str] | None = None, base: str = "master",
              prs: bool = True, fetch: bool = True) -> tuple[str, list[str]]:
    want = words(task)
    hits, fresh = base_hits(repo, want, base, fetch)
    found = {"BASE": hits, "PR": None, "CARD": [], "UNDONE": []}
    found["PR"] = pr_hits(repo, want) if prs else None
    found["CARD"], found["UNDONE"] = note_hits(repo, want)
    if files:
        found["FILES"] = file_hits(repo, files, base)
    out = [f"preflight: {len(want)} words: {' '.join(want)}"]
    if not fresh:
        out.append(f"  BASE   not refreshed (git fetch failed): origin/{base} is as old as this checkout's last fetch")
    for place, lines in found.items():
        if lines is None:
            out.append(f"  {place:<6} skipped (gh missing or answered nothing)")
        for line in lines or []:
            out.append(f"  {place:<6} {line}")
    unread = ("BASE",) * (not fresh) + ("PR",) * (found["PR"] is None)
    word, why = verdict(task, {k: v for k, v in found.items() if v}, unread)
    out.append(f"PREFLIGHT {word}: {why}")
    return word, out


def selftest() -> int:
    import tempfile
    bad = []
    with tempfile.TemporaryDirectory() as t:
        repo = Path(t)
        env = {**os.environ, "GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_NOSYSTEM": "1"}
        for args in (["init", "-q"], ["config", "user.email", "t@t"], ["config", "user.name", "t"],
                     ["config", "commit.gpgsign", "false"]):
            subprocess.run(["git", *args], cwd=repo, env=env, check=True)
        (repo / CARDS).mkdir(parents=True)
        (repo / CARDS / "2026-12-01_abcdefgh.md").write_text(
            "# x\n- id: s\n\n## Done\n- Taught the widget parser to read nested braces\n", encoding="utf-8")
        (repo / UNDONE).write_text("# u\n- Make the exporter write CSV headers once\n", encoding="utf-8")
        (repo / "a.txt").write_text("a", encoding="utf-8")
        subprocess.run(["git", "add", "-A"], cwd=repo, env=env, check=True)
        subprocess.run(["git", "commit", "-qm", "widget parser: nested braces read"], cwd=repo, env=env, check=True)
        branch = git(repo, "branch", "--show-current").strip()
        os.environ["GHM_ASK_STUB"] = "DONE: commit on the base reads nested braces"
        word, out = preflight("widget parser nested braces", repo, base=branch, prs=False, fetch=False)
        bad += ["a landed task was not DONE"] * (word != "DONE")
        bad += ["the base commit was not shown"] * (not any(ln.startswith("  BASE") and "nested braces" in ln for ln in out))
        bad += ["the card line was not shown"] * (not any(ln.startswith("  CARD") for ln in out))
        os.environ["GHM_ASK_STUB"] = "should not be asked"
        word, out = preflight("rewrite the quantum scheduler", repo, base=branch, prs=False, fetch=False)
        bad += ["no matches was not NEW without a call"] * (word != "NEW" or "should not" in out[-1])
        os.environ["GHM_ASK_STUB"] = "PARTLY: listed as undone"
        word, out = preflight("exporter CSV headers", repo, base=branch, prs=False, fetch=False)
        bad += ["an UNDONE line was not found"] * (not any(ln.startswith("  UNDONE") for ln in out) or word != "PARTLY")
        os.environ["GHM_ASK_STUB"] = "hmm"
        word, _ = preflight("exporter CSV headers", repo, base=branch, prs=False, fetch=False)
        bad += ["an answer with no verdict was not UNJUDGED"] * (word != "UNJUDGED")
        # the verdict is the word a line opens with: "This is not DONE yet" read as DONE, and the work was skipped
        for said, right in (("This is not DONE yet, so NEW: nothing landed", "UNJUDGED"),
                            ("DONE is more than these lines show; PARTLY: one PR open", "UNJUDGED"),
                            ("I cannot say it is DONE.", "UNJUDGED"), ("**DONE**: commit abc", "DONE"),
                            ("Verdict: PARTLY - only the parser", "PARTLY"), ("NEW", "NEW"),
                            ("The lines show a commit.\nDONE: commit abc", "DONE")):
            os.environ["GHM_ASK_STUB"] = said
            got = verdict("t", {"BASE": ["x"]})
            bad += [f"{said!r} was read as {got[0]}, not {right}"] * (got[0] != right)
        # a fetch that fails is said, and NEW names only what was read (2026-12-26: NEW "on the base, in PRs" after
        # a failed fetch and a skipped PR read). This repo has no origin yet, so its fetch fails on every machine.
        os.environ["GHM_ASK_STUB"] = "should not be asked"
        word, out = preflight("rewrite the quantum scheduler", repo, base=branch, prs=False)
        bad += [f"a failed fetch was not said: {out[1:]}"] * (
            word != "NEW" or not out[1].startswith("  BASE   not refreshed (git fetch failed)")
            or "on the base as last fetched, cards" not in out[-1] or "(not read: the base as it is now, PRs)" not in out[-1])
        far = repo / ".git" / "far.git"
        for args in (["init", "-q", "--bare", str(far)], ["remote", "add", "origin", str(far)],
                     ["push", "-q", "origin", f"HEAD:refs/heads/{branch}"]):
            subprocess.run(["git", *args], cwd=repo, env=env, check=True)
        word, out = preflight("rewrite the quantum scheduler", repo, base=branch, prs=False)
        bad += [f"after a fetch that worked: {out[1:]}"] * (
            any("not refreshed" in ln for ln in out) or "on the base, cards" not in out[-1] or "(not read: PRs)" not in out[-1])
        os.environ.pop("GHM_ASK_STUB", None)
    bad += ["NEW with every place read does not name them all"] * (
        verdict("x", {})[1] != "nothing on the base, in PRs, cards or UNDONE.md holds half the task's words")
    bad += ["common words were kept"] * (words("Fix the CSV exporter, and add headers") != ["csv", "exporter", "headers"])
    for item in bad:
        print("  - " + item)
    print("PREFLIGHT FAILED" if bad else "PREFLIGHT OK (base, cards, UNDONE found; no match asks nothing; no verdict is UNJUDGED)")
    return 1 if bad else 0


if __name__ == "__main__":
    args = sys.argv[1:]
    if args[:1] == ["--selftest"]:
        sys.exit(selftest())
    if not args or args[0].startswith("-"):
        print(__doc__)
        sys.exit(2)
    task, files, base, prs = args[0], [], "master", "--no-prs" not in args
    if "--base" in args:
        base = args[args.index("--base") + 1]
    if "--files" in args:
        rest = args[args.index("--files") + 1:]
        files = rest[: next((i for i, a in enumerate(rest) if a.startswith("--")), len(rest))]
    top = git(Path("."), "rev-parse", "--show-toplevel").strip()
    word, lines = preflight(task, Path(top or "."), files, base, prs)
    print("\n".join(lines))
    sys.exit(3 if word == "DONE" else 0)
