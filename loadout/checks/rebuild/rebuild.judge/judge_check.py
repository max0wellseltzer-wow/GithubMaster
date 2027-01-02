"""Before a pull request is merged, a reviewer that sees only the change says whether it redoes something the repo has, or
could be simpler. Installed by rebuild.judge as .claude/hooks/judge_check.py. Standard library only.

    PreToolUse hook               when a session merges a pull request or marks one ready to merge, and never else (Max,
                                  2026-12-26: "reviewer is just for potential merges right?"). A finding refuses that once:
                                  the session takes the advice or says why not, and sends it again
    judge_check.py --now          the same review of this branch, by hand; exit 1 with findings
    judge_check.py --prompt       what that would send, and its size; no call is made
    judge_check.py --selftest     the logic, with the model replaced by a fixed answer; no call is made

It spends tokens, so it is in no start: install it where rebuilds and needless complexity hurt.

Names, copied bodies and islands are checked for free by the other pieces. What none of them can see is the
same job written again under new names and joined to the old code. No free check sees it either: measured
2026-11-16 on a real rebuild, a score of what code touches (imports, calls, strings) gave the rebuild 0.12 and
unrelated code 0.11. Only reading tells them apart. Needless complexity is the same: only reading shows it.

Cheap by what it is given, not by judging less:
    when   once a pull request. A line already reviewed is not sent again, so after a fix only what changed is read. Under
           MIN_LINES new lines of code nothing is sent; tests, documents and data never are.
    what   the change itself, and one line for each of the existing files whose words answer it best, with the
           names that do. No conversation, no tools, no project settings: about 2,000 tokens of fixed cost.
    who    MODEL, one call: the smallest model that did as well as plain Claude in the exam of 2026-12-26. Nine made-up
           changes to this repo (two redid a piece under other words, four were needlessly complex, three were fine), all
           nine on one sheet, one run each. Opus with the whole repo to search and a plain request: 9 of 9. With only what
           this check sends: Opus 9, Sonnet 9, Haiku 8 (it called a fine change a copy). About 8,000 characters are sent
           for a change of 50 lines. A small exam with clear cases: it shows no loss, it does not prove there is none.
If the `claude` command or the pull request cannot be reached, nothing is reviewed and the merge goes on: a check that cannot
run must not block. The model can be wrong: each finding names its place so a reader can see. What Max allows in
config/twins-allowed.txt is not reviewed. A merge clicked on github.com runs no hook; the review came when it was marked ready.
"""

from __future__ import annotations

import ast
import hashlib
import json
import math
import os
import re
import sys
import tempfile
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)] + ([] if HERE.parent.name == ".claude" else [str(HERE.parents[2] / "guards" / "dupes" / "dupes.graph")])   # installed: beside it, and no folder above is asked. In GithubMaster: its piece
import dupes_guard as guard  # noqa: E402

sys.path[1:1] = [str(p / "kits") for p in HERE.parents if p.name == "loadout"][:1]   # hookkit: beside, or in GithubMaster
import hookkit as kit  # noqa: E402

MODEL = os.environ.get("GHM_JUDGE_MODEL", "sonnet")   # the cheapest that matched plain Claude in the exam
MIN_LINES = 20        # fewer unread lines are not worth a call yet (review.diff draws the line there too)
DIFF_CHARS = 60000    # of the change in one call
CALLS = 3             # a review; what is left after them is said, not read
MAP_CHARS = 6000      # the existing-files list, cut here
MERGE = re.compile(r"\bpr\s+(?:merge|ready)\b|/pulls/\S+/(?:merge|\S*ready_for_review|\S*auto_merge)\b")
READABLE = re.compile(r"\bFINE\b|^[`*\s-]*(?:REDOES|SIMPLER)\b.*:", re.M)    # what SYSTEM asks for; anything else is no answer
TESTS = re.compile(r"(^|[/_.-])tests?([/_.-]|$)")
VERDICTS = "judge-verdicts.json"
SYSTEM = """You review one change to a codebase for avoidable complexity. You see the change and a list of files that already exist.
Two questions:
1. Does something it adds do a job that existing code already does?
2. Could the same result be had with clearly less: fewer parts, layers, options, settings, dependencies or special cases, or the language's own library?
Report only what a careful maintainer would ask to change before merging. Not style, naming, comments, tests or bugs. Sharing a library, a file format or a helper is not the same job. Complexity the task needs is fine. When unsure, do not report it.
Answer with one line for each finding, the worst first, five at most, and nothing else:
REDOES new-path = existing-path: why, in under 20 words
SIMPLER new-path: what to do instead, in under 30 words
If there is nothing to report, answer exactly: FINE"""


def git(*args: str) -> str:
    return kit.git(guard.ROOT, *args)


def about(rel: str) -> tuple[str, list]:
    """(what a file says it is, the names it defines): its docstring or leading comment, and its top names."""
    text = guard.read(guard.ROOT / rel)
    said = ""
    if rel.endswith(".py"):
        try:
            said = ast.get_docstring(ast.parse(text)) or ""
        except (SyntaxError, ValueError):
            pass
    if not said:
        lead = [line.strip(" /*#\t") for line in text.splitlines()[:12] if line.strip().startswith(("#", "//", "/*", "*"))]
        said = " ".join(line for line in lead if line and not line.startswith("!"))
    return " ".join(said.split()), list(dict.fromkeys(guard.TOP.findall(text)))


def base() -> str:
    """Where this branch left the main one, so that small commits add up; the last commit when there is no other."""
    for main in ("origin/HEAD", "origin/main", "origin/master"):
        found = git("merge-base", "HEAD", main).strip()
        if found:
            return found
    return "HEAD"


def reviewed(rel: str) -> bool:
    """Whether a file is code this check reads."""
    path = Path(rel)
    return path.suffix in guard.CODE and not set(path.parts) & guard.SKIP and not any(p.startswith(".") for p in path.parts) \
        and not TESTS.search(rel) \
        and not guard.allowed(rel, path.name, path.stem) and not any(guard.allowed(up.as_posix()) for up in path.parents)


def pull_request(line: str) -> str:
    """The number of the pull request a command merges or marks ready; "" for this branch's own."""
    found = re.search(r"/pulls?/(\d+)|\bpr\s+(?:merge|ready)\s+(?:-\S+\s+)*#?(\d+)", line)
    return (found.group(1) or found.group(2) or "") if found else ""


def change(number: str = "", repo: str = "{owner}/{repo}") -> tuple[dict, set]:
    """({file: its part of the change}, the files that are new) of a pull request, or of this branch with what is not
    committed yet."""
    parts, new = {}, set()
    text = kit.gh(["api", "-H", "Accept: application/vnd.github.diff", f"repos/{repo}/pulls/{number}"]) if number else \
        git("diff", "--no-ext-diff", "--no-color", "--no-renames", base(), "--")
    for part in re.split(r"(?m)^(?=diff --git )", text):
        name = re.search(r"(?m)^\+\+\+ b/(.+?)\t?$", part)
        if name and reviewed(name.group(1)):
            parts[name.group(1)] = part[part.index("@@"):] if "@@" in part else ""
            new |= {name.group(1)} if "\nnew file mode" in part else set()
    for rel in git("ls-files", "--others", "--exclude-standard").splitlines() if not number else []:
        if reviewed(rel) and (guard.ROOT / rel).is_file():
            parts[rel] = "".join(f"+{row}\n" for row in guard.read(guard.ROOT / rel).splitlines())
            new.add(rel)
    return parts, new


def marks(rel: str, part: str) -> set:
    return {hashlib.sha1(f"{rel}\0{row[1:].strip()}".encode()).hexdigest()[:12]
            for row in part.splitlines() if row.startswith("+") and row[1:].strip()}


def telling(text: str) -> Counter:
    """How often each word is in a text, cut to five letters so that `commits` finds `committed`."""
    return Counter(w[:5] for name in re.findall(r"[A-Za-z_]\w{2,}", text) for w in guard.sequence(name) if len(w) > 3)


def closest(want: Counter, known: dict) -> list:
    """The existing files by how well what they say and define answers the words wanted (Okapi BM25)."""
    have = {rel: telling(" ".join([rel, said, *names])) for rel, (said, names) in known.items()}
    spread, long = Counter(w for words in have.values() for w in words), sum(map(Counter.total, have.values())) / max(1, len(have))

    def fit(rel: str) -> float:
        words = have[rel]
        return sum(times * math.log(1 + (len(have) - spread[w] + 0.5) / (spread[w] + 0.5)) * words[w] * 2.2
                   / (words[w] + 1.2 * (0.25 + 0.75 * words.total() / long)) for w, times in want.items() if w in words)
    return sorted(known, key=lambda rel: (-fit(rel), rel))


def prompt(parts: dict, new: set) -> str:
    """The change, and the existing files that answer its words best, one line each with the names that do."""
    want = telling("\n".join(row[1:] for part in parts.values() for row in part.splitlines() if row.startswith("+")))
    known = {rel: about(rel) for rel in sorted(p.relative_to(guard.ROOT).as_posix() for p in guard.live() if p.suffix in guard.CODE)
             if rel not in new and not TESTS.search(rel)}
    listed, used = [], 0
    for rel in closest(want, known):
        said, names = known[rel]
        near = sorted(names, key=lambda name: -(telling(name) & want).total())[:8]
        row = f"{rel}: {said[:140]} [{', '.join(near)}]"
        if used + len(row) > MAP_CHARS:
            break
        listed.append(row)
        used += len(row)
    shown = "\n".join(f"### {rel}{' (new file)' if rel in new else ''}\n{part[:DIFF_CHARS + 100]}" for rel, part in parts.items())
    return "EXISTING FILES\n" + "\n".join(listed) + "\n\nTHE CHANGE\n" + shown


def ask(text: str, system: str = SYSTEM) -> str | None:
    """One call to the small model with nothing loaded but `system` (hookkit.ask, the shape measured here first:
    ~2,000 tokens fixed, 2 s). CALLS of 150 s end inside the 600 s a hook has. None if it could not be made."""
    return kit.ask(text, system=system, model=MODEL, timeout=150)


def unread_head(rel: str, part: str, seen: set) -> str:
    """The stretch of a change too long for one call: whole lines from the first unread one, under their @@ line, saying
    how many are left for a later call. Only these lines are marked as read."""
    lines = part.splitlines(keepends=True)
    first = next(at for at, line in enumerate(lines) if marks(rel, line) - seen)
    head = next((line for line in reversed(lines[:first]) if line.startswith("@@")), "")
    taken, used = [lines[first]], len(head) + len(lines[first])      # one line at least; prompt() trims a giant one
    for line in lines[first + 1:]:
        used += len(line)
        if used > DIFF_CHARS:
            break
        taken.append(line)
    left = len(lines) - first - len(taken)
    return head + "".join(taken) + (f"({left} more of this file's lines are not in this call)\n" if left else "")


def pending(parts: dict, seen: set) -> dict:
    """What the next call sends: the files with unread lines, as many as fit."""
    out, room = {}, DIFF_CHARS
    unread = {rel: len(marks(rel, part) - seen) for rel, part in parts.items()}
    for rel in sorted((rel for rel in parts if unread[rel]), key=lambda rel: (-unread[rel], rel)):
        if not out or len(parts[rel]) <= room:
            out[rel] = parts[rel] if len(parts[rel]) <= DIFF_CHARS else unread_head(rel, parts[rel], seen)
            room -= len(out[rel])
    return out


def review(number: str = "", repo: str = "{owner}/{repo}", show: bool = False) -> list:
    """The findings on what was not reviewed yet, a line each. What was sent is remembered in the git folder."""
    parts, new = change(number, repo)
    store = Path(git("rev-parse", "--absolute-git-dir").strip() or guard.ROOT) / VERDICTS
    try:
        kept = json.loads(guard.read(store) or "[]")
    except ValueError:
        kept = []
    kept = kept if isinstance(kept, list) else []
    seen, said = set(kept), []
    if len({m for rel, part in parts.items() for m in marks(rel, part)} - seen) < MIN_LINES:
        return []
    for _ in range(CALLS):
        batch = pending(parts, seen)
        if not batch:
            break
        text = prompt(batch, new)
        if show:
            return [f"{SYSTEM}\n\n{text}\n\n{len(SYSTEM + text)} characters to {MODEL}, the first call"]
        answer = ask(text)
        if answer is None or not READABLE.search(answer):    # no verdict is no review: these lines are asked about again
            break
        sent = {m for rel in batch for m in marks(rel, batch[rel])} - seen
        seen |= sent
        kept += sorted(sent)
        for line in answer.splitlines():
            found = re.match(r"[`*\s-]*(REDOES|SIMPLER)\s+`?([^\s`:]+)`?(?:\s*=\s*`?([^\s`:]+)`?)?\s*:\s*(.+)", line)
            if not found or found.group(2) not in batch:
                continue
            kind, rel, existing, why = found.groups()
            if kind == "SIMPLER":
                said.append(f"SIMPLER {rel}: {why}")
            elif existing and existing != rel and (guard.ROOT / existing).is_file():
                said.append(f"REDOES {rel} does the job of {existing}: {why}")
    else:
        if left := pending(parts, seen):
            said += [f"NOT READ, the change is too long for {CALLS} calls: {', '.join(sorted(left)[:10])}"] if said else []
    if store.parent.is_dir():
        store.write_text(json.dumps(kept[-20000:]), encoding="utf-8")
    return said


def reply(ev: dict) -> dict | None:
    """The hook: silent unless a pull request is being merged or marked ready and the review finds something."""
    asked, tool = ev.get("tool_input") or {}, str(ev.get("tool_name") or "")
    if tool in kit.SHELL_TOOLS:
        line = next((" ".join(argv) for argv in kit.commands(str(asked.get("command") or "")) if argv[:1] == ["gh"] and MERGE.search(" ".join(argv))), "")
        named = re.search(r"repos/([\w.-]+/[\w.-]+)/pulls/", line) or re.search(r"(?:-R|--repo)[ =]([\w.-]+/[\w.-]+)", line)
        number, repo = pull_request(line), named.group(1) if named else "{owner}/{repo}"
    elif tool.endswith("merge_pull_request"):
        line, repo = "merge", f"{asked.get('owner')}/{asked.get('repo')}"
        number = str(asked.get("pullNumber") or asked.get("pull_number") or "")
    else:
        return None
    guard.ROOT = kit.root(ev)
    said = review(number, repo) if line else []
    if not said:
        return None
    return kit.deny("[rebuild.judge] Refused once: a reviewer that saw only this change asks\n" + "\n".join(said) + "\nIt can be wrong, so look "
                    f"first. Take the advice, or tell {guard.OWNER} in your reply why not. Then send this again: it goes through.")


def selftest() -> int:
    import contextlib
    import io
    global ask
    real, calls, kept_gh = ask, [], kit.gh
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        root = guard.ROOT = Path(tmp).resolve()
        (root / "src").mkdir()
        (root / "config").mkdir()

        def body(tag, rows=45):
            return f'"""Fetch {tag}."""\ndef fetch_quotes(value):\n' + "".join(f"    {tag}_{i} = value + {i}\n" for i in range(rows)) + "    return value\n"

        (root / "src/price_store.py").write_text(body("step").replace("Fetch step", "Load prices"), encoding="utf-8")
        # 2026-12-04: a fixture repo must not take the machine's signing, hooks, template or line-end config
        for args in (["init", "-q", "--template="], ["add", "."], ["commit", "-qm", "x"]):
            git("-c", "commit.gpgsign=false", "-c", "core.hooksPath=" + os.devnull, "-c", "core.autocrlf=false",
                "-c", "core.safecrlf=false", "-c", "user.name=t", "-c", "user.email=t@t", *args)

        def run(answer, line="gh pr merge --squash", tool="Bash", **asked):
            def fake(text):
                calls.append(text)
                return answer
            globals()["ask"] = fake
            got = reply({"tool_name": tool, "cwd": str(root), "tool_input": asked or {"command": line}})
            return got["hookSpecificOutput"]["permissionDecisionReason"] if got else ""

        quote = root / "src/quote_cache.py"
        redoes = "REDOES src/quote_cache.py = src/price_store.py: both load prices"
        quote.write_text(body("one"), encoding="utf-8")
        quiet = [run(redoes, line) for line in ("git push", "gh pr view 3", "echo 'gh pr merge 3'", "gh api repos/a/b/pulls/3", "git merge main")]
        cases = [("only a merge is reviewed", (quiet, len(calls)), ([""] * 5, 0)),
                 ("the model cannot be reached", run(None), ""),
                 ("an answer that cannot be read is no review", run("Sorry, I cannot tell."), ""),
                 ("a finding refuses the merge", "does the job of src/price_store.py: both" in run(redoes), True)]
        asked = len(calls)
        cases += [("once, and the same lines are not paid for again", (run(redoes), len(calls)), ("", asked))]
        quote.write_text(body("two"), encoding="utf-8")
        cases.append(("a verdict naming a file that does not exist", run("REDOES src/quote_cache.py = src/nothing.py: same"), ""))
        quote.write_text(body("few", 8), encoding="utf-8")
        asked = len(calls)
        cases += [("a small change is not sent", (run(redoes), len(calls)), ("", asked))]
        (root / "src/more.py").write_text(body("more", 12), encoding="utf-8")
        (root / "src/test_more.py").write_text(body("tested"), encoding="utf-8")
        cases += [("advice, and marking it ready asks too", "SIMPLER src/more.py: one loop" in run("- `SIMPLER src/more.py: one loop does it`", "gh pr ready"), True),
                  ("both files were sent, the test was not", [w in calls[-1] for w in ("few_3", "more_3", "tested_3")], [True, True, False]),
                  ("the old file is one line", ("src/price_store.py: Load prices." in calls[-1], "step_3" in calls[-1]), (True, False))]
        store = root / "src/price_store.py"
        store.write_text(store.read_text(encoding="utf-8") + body("grown"), encoding="utf-8")
        cases += [("an old file that grows a copy", "REDOES" in run("REDOES src/price_store.py = src/more.py: same"), True),
                  ("sends its change only", "step_3 =" in calls[-1].split("THE CHANGE")[1], False)]
        (root / ".git" / VERDICTS).write_text("{broken", encoding="utf-8")
        cases.append(("a torn store is started again", run("FINE"), ""))
        # small commits add up: what a branch has committed since it left the main one is still read
        who = ["-c", "commit.gpgsign=false", "-c", "core.hooksPath=" + os.devnull, "-c", "user.name=t", "-c", "user.email=t@t"]
        git("update-ref", "refs/remotes/origin/main", "HEAD")
        (root / "src/branched.py").write_text(body("branched"), encoding="utf-8")
        git(*who, "add", "src/branched.py")
        git(*who, "commit", "-qm", "on the branch")
        cases.append(("a commit on the branch is reviewed", "SIMPLER src/branched.py" in run("SIMPLER src/branched.py: shorter"), True))
        # a pull request by its number is read from GitHub, whatever this checkout holds
        there = []
        kit.gh = lambda args: there.append(args[-1]) or "diff --git a/src/far.py b/src/far.py\nnew file mode 100644\n--- /dev/null\n+++ b/src/far.py\n@@ -0,0 +1,49 @@\n" + \
            "".join(f"+{row}\n" for row in body(f"far{len(there)}").splitlines())
        for label, given in (("gh pr merge 7", {"line": "gh pr merge 7 --squash"}), ("a merge by the REST API", {"line": "gh api -X PUT repos/o/r/pulls/7/merge -f merge_method=squash"}),
                             ("auto-merge", {"line": "gh api repos/o/r/pulls/7/ccr/auto_merge -X PUT"}), ("ready for review", {"line": "gh api -X POST repos/o/r/pulls/7/ccr/ready_for_review"}),
                             ("the GitHub tool", {"tool": "mcp__github__merge_pull_request", "owner": "o", "repo": "r", "pullNumber": 7})):
            cases.append((label, ("SIMPLER src/far.py" in run("SIMPLER src/far.py: shorter", **given), there[-1]),
                          (True, "repos/o/r/pulls/7" if "pr merge" not in label else "repos/{owner}/{repo}/pulls/7")))
        kit.gh = lambda args: ""
        cases.append(("a pull request that cannot be read", run("SIMPLER src/far.py: shorter", "gh pr merge 8"), ""))
        with contextlib.redirect_stdout(io.StringIO()) as shown:
            code = by_hand([])
        cases.append(("by hand, nothing new", (code, shown.getvalue()), (0, "nothing to say\n")))
        # 2026-01 a file's change longer than one call was cut inside a line, and the part never sent was marked reviewed
        global DIFF_CHARS
        long, DIFF_CHARS, whole = DIFF_CHARS, 1000, "".join(f"+row_{i:03} = {i}\n" for i in range(150))
        (root / ".git" / VERDICTS).write_text("[]", encoding="utf-8")
        (root / "src/long.py").write_text(whole.replace("+", ""), encoding="utf-8")
        for rel in ("quote_cache", "more", "test_more", "branched"):
            (root / f"src/{rel}.py").unlink()
        git(*who, "commit", "-qam", "tidy")
        git("update-ref", "refs/remotes/origin/main", "HEAD")
        del calls[:]
        run("FINE")
        sent = [re.findall(r"^\+(row_.*)$", text, re.M) for text in calls]
        DIFF_CHARS = long
        cases += [("a long change goes on where the last call stopped", [row for rows in sent for row in rows], [row[1:] for row in whole.splitlines()]),
                  ("and the call says there is more", "more of this file's lines" in calls[0], True)]
        problems = [f"{label}: wanted {want}, got {got}" for label, got, want in cases if got != want]
    ask, kit.gh = real, kept_gh
    for line in problems:
        print("  " + line, file=sys.stderr)
    print("JUDGE CHECK " + ("FAILED" if problems else f"OK ({len(cases)} cases)"))
    return 1 if problems else 0


def by_hand(args: list) -> int:
    said = review(show="--prompt" in args)
    print("\n".join(said) or "nothing to say")
    return 1 if said and "--prompt" not in args else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    if "--selftest" in sys.argv:
        sys.exit(selftest())
    if {"--now", "--prompt"} & set(sys.argv):
        sys.exit(by_hand(sys.argv[1:]))
    kit.run(reply)
