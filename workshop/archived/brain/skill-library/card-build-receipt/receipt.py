"""One receipt per built card: red, green, tests.json ids, plants, check, commit - and a commit message made from it.

    python receipt.py start GT39 --repo C:/Autotrade/tv-blend [--dir receipts]   # snapshots tests.json ids + HEAD
    python receipt.py red    GT39 --log red.txt     | --cmd "python -m pytest tests/test_stream.py -q"
    python receipt.py green  GT39 --log green.txt   | --cmd ...
    python receipt.py plants GT39 --log plants.txt  | --cmd "python tools/plant.py tests/plants/gt39.json -- ..."
    python receipt.py tests  GT39                   # tests.json ids added since start
    python receipt.py check  GT39 --log check.txt   # the project check's output (CHECK PASSED / CHECK FAILED)
    python receipt.py commit GT39 [--sha HEAD]      # sha, subject, and whether a remote branch contains it
    python receipt.py show   GT39                   # stages, problems, READY / NOT READY
    python receipt.py msg    GT39 --title "..." [--out msg.txt]   # commit message built only from receipt numbers
    python receipt.py verify GT39 --msg msg.txt     # every number in a message must be a number in the receipt
    python receipt.py audit  --repo DIR --sha SHA [--card GT39]   # rebuild what a landed commit can show (read-only)
    python receipt.py --selftest

Logs are parsed, not trusted: red must show failures (RED_NOT_RED otherwise), green must show passes and no
failures, plants must be all KILLED (plant.py's "N of M killed"), the check must end CHECK PASSED. --cmd runs the
command in the receipt's repo (no shell) and keeps the log's tail. Receipts are JSON files in --dir (default
./receipts); nothing is written anywhere else.
"""
from __future__ import annotations

import json
import re
import shlex
import subprocess
import sys
import time
from pathlib import Path

DEFAULT_DIR = Path("receipts")


def _now() -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%S")


def path_of(card: str, d: Path) -> Path:
    return d / f"{card.upper()}.json"


def load(card: str, d: Path) -> dict:
    p = path_of(card, d)
    if not p.is_file():
        raise SystemExit(f"NO_RECEIPT {card}: run `receipt.py start {card} --repo <repo>` first ({p})")
    return json.loads(p.read_text(encoding="utf-8"))


def save(r: dict, d: Path) -> Path:
    d.mkdir(parents=True, exist_ok=True)
    p = path_of(r["card"], d)
    p.write_text(json.dumps(r, indent=1), encoding="utf-8")
    return p


def git(repo: Path, *args: str) -> str:
    r = subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True, encoding="utf-8",
                       errors="replace")
    return r.stdout if r.returncode == 0 else ""


def test_ids(text: str) -> list[str]:
    try:
        data = json.loads(text)
    except ValueError:
        return []
    rows = data.get("checks", data) if isinstance(data, dict) else data
    return [x["id"] for x in rows if isinstance(x, dict) and "id" in x] if isinstance(rows, list) else []


def parse_pytest(log: str) -> dict:
    def n(word: str) -> int:
        m = re.findall(rf"(\d+) {word}", log)
        return int(m[-1]) if m else 0
    return {"passed": n("passed"), "failed": n("failed"), "errors": n("errors?"),
            "failed_ids": sorted(set(re.findall(r"^(?:FAILED|ERROR) (\S+)", log, re.M)))}


def parse_plants(log: str) -> dict:
    rows = re.findall(r"^(KILLED|SURVIVED|MISSING|FLAKY|TIMEOUT)\s+(.*)$", log, re.M)
    m = re.findall(r"(\d+) of (\d+) killed", log)
    killed, total = (int(m[-1][0]), int(m[-1][1])) if m else (sum(1 for k, _ in rows if k == "KILLED"), len(rows))
    return {"killed": killed, "total": total, "baseline_red": "BASELINE_RED" in log,
            "not_killed": [f"{k} {w.strip()[:100]}" for k, w in rows if k != "KILLED"]}


def parse_check(log: str) -> dict:
    lines = [ln.strip() for ln in log.splitlines() if ln.strip()]
    passed = any(ln == "CHECK PASSED" or ln.endswith("CHECK PASSED") for ln in lines[-3:])
    failed = next((ln for ln in lines if ln.startswith("CHECK FAILED")), None)
    py = parse_pytest(log)
    return {"passed": passed and not failed, "failed_at": failed, "pytest_passed": py["passed"],
            "pytest_failed": py["failed"], "failed_ids": py["failed_ids"]}


def problems(r: dict) -> list[str]:
    p = []
    red, green, pl, ck = r.get("red"), r.get("green"), r.get("plants"), r.get("check")
    if not red:
        p.append("NO_RED: no red run recorded")
    elif red["failed"] + red["errors"] == 0:
        p.append("RED_NOT_RED: the red run shows no failing test")
    if not green:
        p.append("NO_GREEN: no green run recorded")
    elif green["failed"] or green["errors"] or not green["passed"]:
        p.append(f"GREEN_NOT_GREEN: {green['failed']} failed, {green['errors']} errors, {green['passed']} passed")
    if red and green and set(red.get("failed_ids", [])) & set(green.get("failed_ids", [])):
        p.append("RED_STILL_RED: a test red before the change still fails after it")
    if not pl:
        p.append("NO_PLANTS: no plant run recorded")
    elif pl["baseline_red"] or pl["killed"] != pl["total"] or not pl["total"]:
        p.append(f"PLANTS_NOT_ALL_KILLED: {pl['killed']} of {pl['total']}" + (" (BASELINE_RED)" if pl["baseline_red"] else ""))
    if r.get("tests") is None:
        p.append("NO_TESTS_JSON: ids added not recorded")
    elif not r["tests"]["added"]:
        p.append("NO_IDS_ADDED: tests.json gained no id")
    if not ck:
        p.append("NO_CHECK: no project check recorded")
    elif not ck["passed"]:
        p.append(f"CHECK_NOT_PASSED: {ck.get('failed_at') or 'no CHECK PASSED line at the end'}")
    if not r.get("commit"):
        p.append("NO_COMMIT")
    elif not r["commit"].get("pushed"):
        p.append("NOT_PUSHED: no remote branch contains the commit")
    return p


def numbers_of(obj) -> set[str]:
    out: set[str] = set()
    if isinstance(obj, bool):
        return out
    if isinstance(obj, (int, float)):
        out.add(str(obj))
    elif isinstance(obj, str):
        out |= set(re.findall(r"(?<![\w.])\d+(?:\.\d+)?(?![\w.])", obj))
    elif isinstance(obj, dict):
        for v in obj.values():
            out |= numbers_of(v)
    elif isinstance(obj, list):
        out.add(str(len(obj)))
        for v in obj:
            out |= numbers_of(v)
    return out


def message_numbers(msg: str) -> list[str]:
    """Numbers a reader takes as claims: not inside ids (GT39, P10, E84), shas, paths, dates or versions."""
    body = re.sub(r"\b(?:GT|H-|D|E|P|S|W|C|AH|SY-[A-Z]+-)\d+\b", " ", msg)
    body = re.sub(r"\b[0-9a-f]{7,40}\b", " ", body)
    body = re.sub(r"\S+[/\\]\S+|\S+\.(?:py|json|md|toml|txt)\b", " ", body)
    body = re.sub(r"\b\d{4}-\d{2}-\d{2}(?:T[\d:]+)?\b|\b\d+\.\d+\.\d+\b", " ", body)
    body = re.sub(r"Co-Authored-By:.*", " ", body)
    return re.findall(r"(?<![\w.])\d+(?:\.\d+)?(?![\w.])", body)


def verify(r: dict, msg: str) -> list[str]:
    have = numbers_of({k: v for k, v in r.items() if k not in ("title",)})
    return [n for n in message_numbers(msg) if n not in have]


def build_msg(r: dict, title: str) -> str:
    red, green, pl, ck, t = r.get("red") or {}, r.get("green") or {}, r.get("plants") or {}, r.get("check") or {}, \
        r.get("tests") or {}
    parts = []
    if red:
        parts.append(f"Red first: {red['failed']} failed before the change" +
                     (f" ({', '.join(x.split('::')[-1] for x in red['failed_ids'][:4])})" if red.get("failed_ids") else "") + ".")
    if green:
        parts.append(f"Green: {green['passed']} passed, {green['failed']} failed.")
    if t:
        parts.append(f"tests.json: {len(t['added'])} ids added ({t['after']} registered).")
    if pl:
        parts.append(f"Plants {pl['killed']} of {pl['total']} killed.")
    if ck:
        parts.append("CHECK PASSED." if ck.get("passed") else f"CHECK NOT PASSED ({ck.get('failed_at')}).")
    body = " ".join(parts)
    wrapped, line = [], ""
    for w in body.split():
        if len(line) + len(w) + 1 > 110:
            wrapped.append(line)
            line = w
        else:
            line = f"{line} {w}".strip()
    wrapped.append(line)
    return f"{r['card']}: {title}\n\n" + "\n".join(wrapped) + "\n"


def run_cmd(cmd: str, repo: Path) -> str:
    import os
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1")
    r = subprocess.run(shlex.split(cmd, posix=True), cwd=repo, capture_output=True, text=True, encoding="utf-8",
                       errors="replace", env=env)
    return (r.stdout + "\n" + r.stderr)[-20000:]


def audit(repo: Path, sha: str, card: str | None, plan: Path | None) -> dict:
    """What a landed commit shows by itself: files, tests.json ids added and the total, plant cases committed,
    whether it is pushed, and the message's numbers checked against those facts."""
    msg = git(repo, "log", "-1", "--format=%B", sha)
    full = git(repo, "rev-parse", sha).strip()
    files = [ln.split("\t")[-1] for ln in git(repo, "show", "--name-status", "--format=", sha).splitlines() if ln]
    before = test_ids(git(repo, "show", f"{sha}^:tests.json"))
    after = test_ids(git(repo, "show", f"{sha}:tests.json"))
    plant_cases = 0
    for f in files:
        if "tests/plants/" in f and f.endswith(".json"):
            try:
                plant_cases += len(json.loads(git(repo, "show", f"{sha}:{f}") or "[]"))
            except ValueError:
                pass
    pushed = [b.strip() for b in git(repo, "branch", "-r", "--contains", full).splitlines() if b.strip()]
    if not card:
        m0 = re.match(r"(GT\d+|H-[A-Z])\b", msg)
        card = m0.group(1) if m0 else None
    r = {"card": card or "?", "repo": str(repo), "sha": full[:12], "subject": msg.splitlines()[0] if msg else "",
         "files": files, "tests": {"before": len(before), "after": len(after),
                                    "added": sorted(set(after) - set(before))},
         "plant_cases_committed": plant_cases, "pushed": bool(pushed)}
    if plan and card:
        text = plan.read_text(encoding="utf-8")
        m = re.search(rf"^### {re.escape(card)}:[^\n]*\n(.*?)(?=^### |^## |\Z)", text, re.M | re.S)
        reds = sorted(set(re.findall(r"`(test_\w+)", m.group(1)))) if m else []
        r["card_red_tests"] = {t: any(a.endswith(t[5:]) or a == t for a in after) for t in reds}
    claims = []
    for m in re.finditer(r"[Pp]lants? (\d+) of (\d+) killed", msg):
        claims.append((m.group(0), int(m.group(2)) == plant_cases))
    for m in re.finditer(r"\((\d+) registered tests\)", msg):
        claims.append((m.group(0), int(m.group(1)) == len(after)))
    r["claims_checked"] = [f"{'MATCH' if ok else 'DIFFERS'}: {c}" for c, ok in claims]
    r["unbacked_numbers"] = [n for n in message_numbers(msg) if n not in numbers_of(r) and
                             not any(n in c for c, ok in claims if ok)]
    return r


def _selftest() -> bool:
    import tempfile
    ok: list[bool] = []
    red_log = ("tests/test_x.py F.\nFAILED tests/test_x.py::test_new_thing - AssertionError\n"
               "1 failed, 1 passed in 0.12s\n")
    green_log = "tests/test_x.py ..\n2 passed in 0.10s\n"
    plants_log = ("baseline green in 1.0 s; timeout per case 30 s\nKILLED   tv/x.py | 'return 0'\n"
                  "KILLED   tv/x.py | 'pass'\nSURVIVED tv/x.py | 'x'\n2 of 3 killed; 1 to look at\n")
    check_log = "All checks passed!\nSuccess: no issues found\n305 passed in 60s\nCHECK PASSED\n"
    ok.append(parse_pytest(red_log) == {"passed": 1, "failed": 1, "errors": 0,
                                        "failed_ids": ["tests/test_x.py::test_new_thing"]})
    ok.append(parse_plants(plants_log)["killed"] == 2 and parse_plants(plants_log)["total"] == 3
              and parse_plants(plants_log)["not_killed"] == ["SURVIVED tv/x.py | 'x'"])
    ok.append(parse_check(check_log)["passed"] and not parse_check("CHECK FAILED: mypy\n")["passed"]
              and not parse_check("echo CHECK PASSED was quoted\nmore\nlines\n1 failed\n")["passed"])
    with tempfile.TemporaryDirectory() as td:
        d = Path(td)
        repo = d / "repo"
        repo.mkdir()
        (repo / "tests.json").write_text(json.dumps({"checks": [{"id": "a"}, {"id": "b"}]}), encoding="utf-8")
        g = ["git", "-C", str(repo)]
        subprocess.run(g + ["init", "-q"], check=True)
        subprocess.run(g + ["-c", "user.email=t@t", "-c", "user.name=t", "add", "."], check=True)
        subprocess.run(g + ["-c", "user.email=t@t", "-c", "user.name=t", "commit", "-qm", "base"], check=True)
        rd = d / "rc"
        main(["start", "GT7", "--repo", str(repo), "--dir", str(rd)])
        (repo / "tests.json").write_text(json.dumps({"checks": [{"id": "a"}, {"id": "b"}, {"id": "new_thing"}]}),
                                         encoding="utf-8")
        (repo / "tests" / "plants").mkdir(parents=True)
        (repo / "tests" / "plants" / "gt7.json").write_text(json.dumps([{"file": "x", "old": "a", "new": "b"}] * 3),
                                                             encoding="utf-8")
        for stage, log in (("red", red_log), ("green", green_log), ("plants", plants_log), ("check", check_log)):
            (d / f"{stage}.txt").write_text(log, encoding="utf-8")
            main([stage, "GT7", "--log", str(d / f"{stage}.txt"), "--dir", str(rd)])
        main(["tests", "GT7", "--dir", str(rd)])
        r = load("GT7", rd)
        probs = problems(r)
        ok.append(any(p.startswith("PLANTS_NOT_ALL_KILLED: 2 of 3") for p in probs) and "NO_COMMIT" in probs
                  and not any(p.startswith(("RED_NOT_RED", "GREEN_NOT", "CHECK_NOT", "NO_IDS")) for p in probs)
                  and r["tests"]["added"] == ["new_thing"])
        msg = build_msg(r, "a new thing")
        ok.append(verify(r, msg) == [] and "Plants 2 of 3 killed" in msg and msg.startswith("GT7: a new thing"))
        bad = msg + "\nPlants 4 of 4 killed. 999 trees.\n"
        ok.append(sorted(set(verify(r, bad))) == ["4", "999"])
        ok.append(message_numbers("GT39 at f6fbd2f on 2026-10-19 in tv_blend/stream.py v2.5.3: 7 tests") == ["7"])
        (d / "red2.txt").write_text(green_log, encoding="utf-8")
        main(["red", "GT7", "--log", str(d / "red2.txt"), "--dir", str(rd)])
        ok.append("RED_NOT_RED: the red run shows no failing test" in problems(load("GT7", rd)))
        subprocess.run(g + ["-c", "user.email=t@t", "-c", "user.name=t", "add", "."], check=True)
        subprocess.run(g + ["-c", "user.email=t@t", "-c", "user.name=t", "commit", "-qm",
                            "GT7: thing\n\nPlants 3 of 3 killed. CHECK PASSED (3 registered tests). n=407"], check=True)
        a = audit(repo, "HEAD", None, None)
        ok.append(a["card"] == "GT7" and a["tests"]["added"] == ["new_thing"] and a["plant_cases_committed"] == 3
                  and a["claims_checked"] == ["MATCH: Plants 3 of 3 killed", "MATCH: (3 registered tests)"]
                  and a["unbacked_numbers"] == ["407"] and a["pushed"] is False)
    print(f"SELFTEST {'PASS' if all(ok) else 'FAIL'} {sum(ok)}/{len(ok)}")
    return all(ok)


def _opt(argv: list[str], flag: str, default: str | None = None) -> str | None:
    return argv[argv.index(flag) + 1] if flag in argv and argv.index(flag) + 1 < len(argv) else default


def main(argv: list[str]) -> int:
    if not argv or argv[0] in ("-h", "--help"):
        print(__doc__)
        return 0
    if argv[0] == "--selftest":
        return 0 if _selftest() else 1
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    cmd = argv[0]
    d = Path(_opt(argv, "--dir", str(DEFAULT_DIR)))
    if cmd == "audit":
        repo = Path(_opt(argv, "--repo", "."))
        plan = _opt(argv, "--plan")
        a = audit(repo, _opt(argv, "--sha", "HEAD"), _opt(argv, "--card"), Path(plan) if plan else None)
        if "--json" in argv:
            print(json.dumps(a, indent=1))
        else:
            print(f"AUDIT {a['card']} {a['sha']} {a['subject'][:90]}")
            print(f"  files {len(a['files'])}: {', '.join(a['files'])[:200]}")
            print(f"  tests.json {a['tests']['before']} -> {a['tests']['after']} (+{len(a['tests']['added'])})")
            print(f"  plant cases committed {a['plant_cases_committed']}; pushed {a['pushed']}")
            for k, v in (a.get("card_red_tests") or {}).items():
                print(f"  card red test {k}: {'registered' if v else 'NOT REGISTERED'}")
            for c in a["claims_checked"]:
                print(f"  {c}")
            print(f"  numbers in the message the commit cannot show (need a run log): {a['unbacked_numbers'] or '-'}")
        return 1 if any(c.startswith("DIFFERS") for c in a["claims_checked"]) else 0
    card = argv[1].upper() if len(argv) > 1 and not argv[1].startswith("--") else None
    if not card:
        print(__doc__)
        return 2
    if cmd == "start":
        repo = Path(_opt(argv, "--repo", "."))
        ids = test_ids((repo / "tests.json").read_text(encoding="utf-8")) if (repo / "tests.json").is_file() else []
        r = {"card": card, "repo": str(repo.resolve()), "started": _now(), "base": git(repo, "rev-parse", "HEAD").strip()[:12],
             "ids_at_start": ids}
        print(f"STARTED {card}: {save(r, d)} (base {r['base'] or '-'}, {len(ids)} tests.json ids)")
        return 0
    r = load(card, d)
    repo = Path(r["repo"])
    if cmd in ("red", "green", "plants", "check"):
        log = Path(_opt(argv, "--log")).read_text(encoding="utf-8", errors="replace") if _opt(argv, "--log") \
            else run_cmd(_opt(argv, "--cmd", ""), repo) if _opt(argv, "--cmd") else None
        if log is None:
            print(f"{cmd} needs --log FILE or --cmd \"...\"")
            return 2
        parsed = parse_plants(log) if cmd == "plants" else parse_check(log) if cmd == "check" else parse_pytest(log)
        r[cmd] = dict(parsed, at=_now(), tail=log.strip().splitlines()[-3:])
        save(r, d)
        print(f"{cmd.upper()} {card}: " + json.dumps({k: v for k, v in parsed.items() if k != "tail"}))
        return 0
    if cmd == "tests":
        now = test_ids((repo / "tests.json").read_text(encoding="utf-8")) if (repo / "tests.json").is_file() else []
        r["tests"] = {"before": len(r.get("ids_at_start", [])), "after": len(now),
                      "added": sorted(set(now) - set(r.get("ids_at_start", [])))}
        save(r, d)
        print(f"TESTS {card}: +{len(r['tests']['added'])} ids ({r['tests']['before']} -> {r['tests']['after']})")
        return 0
    if cmd == "commit":
        sha = git(repo, "rev-parse", _opt(argv, "--sha", "HEAD")).strip()
        pushed = bool(git(repo, "branch", "-r", "--contains", sha).strip()) if sha else False
        r["commit"] = {"sha": sha[:12], "subject": git(repo, "log", "-1", "--format=%s", sha).strip(), "pushed": pushed}
        save(r, d)
        print(f"COMMIT {card}: {r['commit']}")
        return 0
    if cmd == "show":
        probs = problems(r)
        for k in ("red", "green", "tests", "plants", "check", "commit"):
            v = r.get(k)
            print(f"  {k:<7} {json.dumps({x: y for x, y in v.items() if x not in ('tail',)})[:160] if v else '-'}")
        for p in probs:
            print(f"  {p}")
        print(f"{'READY' if not probs else 'NOT READY'} {card}: {len(probs)} problems")
        return 0 if not probs else 1
    if cmd == "msg":
        text = build_msg(r, _opt(argv, "--title", "(title)"))
        if _opt(argv, "--out"):
            Path(_opt(argv, "--out")).write_text(text, encoding="utf-8")
        print(text)
        return 0
    if cmd == "verify":
        bad = verify(r, Path(_opt(argv, "--msg")).read_text(encoding="utf-8"))
        print(f"VERIFY {card}: " + ("every number is in the receipt" if not bad else f"UNBACKED {bad}"))
        return 1 if bad else 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
