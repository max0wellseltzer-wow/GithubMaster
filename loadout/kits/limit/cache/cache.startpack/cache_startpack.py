"""cache.startpack: One SessionStart entry runs the start hooks in parallel and gives back one deduped, stable-first, byte-capped packet, logging each hook's bytes and ms.

    SessionStart hook:  python -S -B .claude/hooks/cache_startpack.py --hook     (the only SessionStart entry)
    python cache_startpack.py show [repo]          the last packet in full, before the cap cut anything
    python cache_startpack.py ledger [repo]        per hook: runs, median ms, timeouts, mean bytes, share unchanged
    python cache_startpack.py demote [repo] [--slow MS] [--rent FILE] [--apply]   hooks to take off the start (#47, #3)
    python cache_startpack.py adopt [repo]         print the list file made from settings.json's SessionStart hooks
                                                   (read only; the integrator moves them, settings_merge wires this one)
    python cache_startpack.py ablate [repo]        APEX's ablate: in a throwaway `git clone` of repo, run each start hook alone
                                                   and print what turning it off removes: bytes of start text, ms, and
                                                   the files it wrote (state other pieces may read). Never touches repo.
    python cache_startpack.py run NAME [repo]      run one listed hook by hand (a demoted one too) and print its text
    python cache_startpack.py --selftest

The list: <repo>/.claude/startpack.txt, one hook command per line, exactly as it stood in settings.json. A line may
start with `@REGEX ` (run only when the start's source, e.g. compact, matches) and/or `first ` (run alone, in list
order, before the rest: for a hook that repairs files the others read, e.g. doctorGHM). `#` starts a comment.
What it answers: every listed hook gets the SessionStart event on stdin, as Claude Code would give it, with a
per-hook timeout (GHM_STARTPACK_TIMEOUT, 30 s). Each hook's additionalContext (or plain stdout) becomes one chunk and
its systemMessage is passed on. A line already given by an earlier chunk is dropped (spacing, case and list marks
aside). Chunks are laid out stable first (the share of past starts in which the hook said the same thing, kept in
<git-dir>/ghm-startpack.json), so the changing text sits last and the prompt-cache prefix survives (idea #13, merged
here). Past GHM_STARTPACK_CAP bytes (6000) the lowest-priority chunks (last in the list) are cut whole and one line
says which, with the command that shows them. The whole packet is kept in <git-dir>/ghm-startpack.md.
The ledger (idea #2): each start appends one row per hook to ~/.githubmaster/startbytes.tsv (GHM_STARTBYTES): date,
`live:<repo>`, hook, bytes given, bytes changed since last start, ms, exit (-1 = timed out), bytes kept in the packet.
Its first five columns mean what cache.hookbytes --ledger writes, so both feed one ledger.
Demotion (ideas #47 and #3, the skill-rent rule): `demote` proposes hooks that timed out, have a median over --slow ms
(1500) over 5+ starts, or that a rent file (cache.unused --acted --tsv: `hook<TAB>sessions seen<TAB>sessions acted`) shows were seen
in 20+ sessions and never acted on. It changes nothing without --apply; --apply writes <git-dir>/ghm-startpack-off.txt,
and the hooks named there are skipped at start, listed on one line with the command that runs them by hand.
A hook that could not start, crashed or timed out is named, with its last error line, in the systemMessage and on the
packet's last line: this entry still exits 0, because any other exit would throw away what the working hooks said.
Silent: no list file, or every hook ran and printed nothing.
Why: this repo fired 16 SessionStart hooks (IDEAS.md 2026-12-18), each a separate Python start and a separate block
of start text that every later turn re-reads; nothing deduped them, ordered them for the cache, or counted them.
Cost every session: one Python start plus the hooks it runs (in parallel, so wall time is the slowest hook, not the
sum); the packet is at most the cap. Measured: in a throwaway clone of this repo (2026-12-18), see build-A.md.
Standard library only (checkup's `stdlib` check): it runs as `python -S`.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import shlex
import shutil
import statistics
import subprocess
import sys
import threading
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)] + [str(p / "kits") for p in HERE.parents if p.name == "loadout"][:1]   # any kind: kits, guards, checks
import hookkit as kit  # noqa: E402

LIST, STATE, FULL, OFF = ".claude/startpack.txt", "ghm-startpack.json", "ghm-startpack.md", "ghm-startpack-off.txt"
TAG = ""        # ledger rows of another list (e.g. PreCompact) are tagged with its name, so they never mix with starts


def configure(list_rel: str) -> None:
    """Use another list (--list FILE): its own state, packet and off-list in the git folder, its own ledger tag."""
    global LIST, STATE, FULL, OFF, TAG
    stem = Path(list_rel).stem
    LIST, STATE, FULL, OFF = list_rel, f"ghm-{stem}.json", f"ghm-{stem}.md", f"ghm-{stem}-off.txt"
    TAG = "" if stem == "startpack" else ":" + stem
STEADY = 0.5   # a hook that said the same thing in at least this share of past starts is laid out first
MARK = re.compile(r"^\s*(?:[-*+>]|\d+[.)])\s*")
SLOW_MS, RENT_SEEN, MIN_STARTS = 1500, 20, 5     # a median from fewer starts says too little


def cap() -> int:
    return int(os.environ.get("GHM_STARTPACK_CAP") or 6000)


def startpack_ledger_path() -> Path:
    return Path(os.environ.get("GHM_STARTBYTES") or Path.home() / ".githubmaster" / "startbytes.tsv")


def hook_name_of(command: str) -> str:
    """A hook's short name: its script's file name plus any words after it (`goal_line.py --start`)."""
    try:
        words = shlex.split(command)
    except ValueError:
        words = command.split()
    for i, word in enumerate(words):
        if word.endswith((".py", ".sh", ".js")):
            rest = [w for w in words[i + 1:] if not w.startswith("$") and "/" not in w and len(w) < 30]
            return " ".join([Path(word).name] + rest)
    return command[:40]


def entries(top: Path) -> list:
    """[{name, command, source (regex or ''), first (bool)}] from the list file, in order."""
    try:
        lines = (Path(top) / LIST).read_text(encoding="utf-8").splitlines()
    except OSError:
        return []
    out = []
    for line in lines:
        line, source, first = line.strip(), "", False
        if not line or line.startswith("#"):
            continue
        if line.startswith("@"):
            source, _, line = line[1:].partition(" ")
            line = line.strip()
        if line.startswith("first "):
            first, line = True, line[6:].strip()
        out.append({"name": hook_name_of(line), "command": line, "source": source, "first": first})
    return out


def parse(stdout: str) -> tuple:
    """(context text, system message) from one hook's stdout: its JSON fields, or the plain text as context.
    A plain line printed before the JSON (graph_map on a fresh clone: graph_fresh's notice, then its owner-only
    systemMessage) stays context, and the JSON on the last line is read as JSON, not shown to the model as text."""
    text = stdout.strip()
    head, _, last = text.rpartition("\n")
    for before, body in ((("", text),) if text.startswith("{") else ()) + (((head.strip(), last.strip()),) if head else ()):
        if not body.startswith("{"):
            continue
        try:
            got = json.loads(body)
        except ValueError:
            continue
        if isinstance(got, dict):
            inner = got.get("hookSpecificOutput") if isinstance(got.get("hookSpecificOutput"), dict) else {}
            said = str(inner.get("additionalContext") or "").strip()
            return "\n".join(t for t in (before, said) if t), str(got.get("systemMessage") or "").strip()
    return text, ""


def startpack_shell(command: str, top: Path) -> tuple:
    """(what to start, shell=) for one listed command. The list is written for a POSIX shell, as Claude Code runs hooks;
    on Windows shell=True means cmd.exe, which leaves $CLAUDE_PROJECT_DIR as it stands, so Git's sh is used there."""
    if os.name != "nt":
        return command, True
    found = shutil.which("sh")
    if found:         # the leading space: without one, Windows hands Git's sh a lone quoted path with its quotes broken
        return [found, "-c", " " + command], False
    return re.sub(r"\$(?:CLAUDE_PROJECT_DIR\b|\{CLAUDE_PROJECT_DIR\})", lambda _: str(top), command), True


def startpack_failure(code: int, err: str) -> str:
    """Why a hook did not do its work, or ''. Exit 2 is a hook speaking to the person, except when Python (which also
    exits 2) could not open the script."""
    last = (err.strip().splitlines() or ["no error text"])[-1][:200]
    if code == -1:
        return "timed out"
    if code == 0 or (code == 2 and "can't open file" not in err):
        return ""
    return f"exit {code}: {last}"


def run_pack_entry(entry: dict, given: str, top: Path, timeout: float) -> dict:
    began = time.perf_counter()
    env = dict(os.environ, CLAUDE_PROJECT_DIR=str(top))
    command, shell = startpack_shell(entry["command"], top)
    try:
        proc = subprocess.Popen(command, shell=shell, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                stderr=subprocess.PIPE, text=True, encoding="utf-8", errors="replace", cwd=str(top),
                                env=env, start_new_session=os.name != "nt")
        try:
            out, err = proc.communicate(given, timeout=timeout)
            code = proc.returncode
        except subprocess.TimeoutExpired:        # kill the whole group: a shell's child would hold the pipes open
            try:                                 # Windows: kill() ends cmd.exe only; /T takes its children too
                os.killpg(proc.pid, 9) if os.name != "nt" else subprocess.run(
                    ["taskkill", "/F", "/T", "/PID", str(proc.pid)], capture_output=True)
            except OSError:
                proc.kill()
            proc.communicate()
            code, out, err = -1, "", ""
    except OSError as fail:
        code, out, err = 127, "", str(fail)
    text, system = parse(out) if code in (0, -1) else ("", "")
    failed = startpack_failure(code, err)
    if code == 2 and err.strip() and not failed:      # SessionStart exit 2: stderr is shown to the person
        system = err.strip()
    return {**entry, "text": text, "system": system, "ms": round((time.perf_counter() - began) * 1000), "exit": code,
            "failed": failed}


def run_pack(todo: list, given: str, top: Path, timeout: float) -> list:
    """Each entry's result, in list order: the `first` ones one by one, then the rest in parallel."""
    results: dict = {}
    for i, entry in enumerate(todo):
        if entry["first"]:
            results[i] = run_pack_entry(entry, given, top, timeout)
    threads = []
    for i, entry in enumerate(todo):
        if not entry["first"]:
            t = threading.Thread(target=lambda i=i, e=entry: results.__setitem__(i, run_pack_entry(e, given, top, timeout)))
            t.start()
            threads.append(t)
    for t in threads:
        t.join()
    return [results[i] for i in range(len(todo))]


def key(line: str) -> str:
    return " ".join(MARK.sub("", line).replace("**", "").replace("`", "").lower().split())


def pack(results: list, stable: dict, limit: int, pointer: str) -> tuple:
    """(packet text, full text, {name: bytes kept}). Dedupe by line, cut by list order, lay out stable first.
    A line some hook also gave as its systemMessage is dropped: the session sees that message already."""
    seen = {key(part) for got in results for part in got["system"].splitlines() if len(key(part)) >= 12}
    chunks = []
    for rank, got in enumerate(results):
        kept = []
        for line in got["text"].splitlines():
            k = key(line)
            if k and len(k) >= 12 and k in seen:
                continue
            seen.add(k) if k else None
            kept.append(line)
        body = "\n".join(kept).strip()
        if body:
            chunks.append((rank, got["name"], body))
    full = "\n\n".join(body for _, _, body in chunks)
    keep, total, cut = [], 0, []
    for rank, name, body in chunks:                       # list order = priority: what fits first stays
        size = len(body.encode("utf-8")) + 2
        if total + size > limit:
            cut.append(name)
            continue
        keep.append((rank, name, body))
        total += size
    # steady first, then list order. Two tiers, not the raw share: a share that moves 0.67 -> 0.75 at each start
    # reordered the chunks, so two starts in a row never gave the same bytes and the prompt-cache prefix broke.
    keep.sort(key=lambda c: (stable.get(c[1], 0.0) < STEADY, c[0]))
    text = "\n\n".join(body for _, _, body in keep)
    if cut:
        text += f"\n\n[startpack: {', '.join(cut)} cut past {limit} B; all of it: {pointer}]"
    return text.strip(), full, {name: len(body.encode("utf-8")) for _, name, body in keep}


def sha(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()[:12]


def off_list(top: Path) -> list:
    try:
        return [n.strip() for n in (kit.home(top) / OFF).read_text(encoding="utf-8").splitlines() if n.strip()]
    except OSError:
        return []


def reply(ev: dict) -> dict | None:
    top = kit.root(ev)
    source = str(ev.get("source") or "startup")
    listed = [e for e in entries(top) if not e["source"] or re.search(e["source"], source)]
    off = set(off_list(top))
    todo = [e for e in listed if e["name"] not in off]
    if not listed:
        return None
    timeout = float(os.environ.get("GHM_STARTPACK_TIMEOUT") or 30)
    results = run_pack(todo, json.dumps(ev), top, timeout)
    state = kit.load(top, STATE)
    stable = {n: s.get("same", 0) / max(1, s.get("runs", 1) - 1) for n, s in state.items() if isinstance(s, dict)}
    me = Path(__file__).resolve()
    text, full, kept = pack(results, stable, cap(), f"python -S -B {me.as_posix()} show")
    skipped = [e["name"] for e in listed if e["name"] in off]
    if skipped:
        text += f"\n[startpack: off the start (demoted): {', '.join(skipped)}; run one: python -S -B {me.as_posix()} run NAME]"
    broken = [f"{r['name']} ({r['failed']})" for r in results if r["failed"]]
    failed = f"[startpack: {len(broken)} of {len(results)} start hooks FAILED: {'; '.join(broken)}]" if broken else ""
    text = "\n".join(part for part in (text, failed) if part)
    rows, day = [], time.strftime("%Y-%m-%d")
    for got in results:
        size, digest = len(got["text"].encode("utf-8")), sha(got["text"])
        old = state.get(got["name"]) if isinstance(state.get(got["name"]), dict) else {}
        same = old.get("sha") == digest
        head = next((key(line) for line in got["text"].splitlines() if key(line)), old.get("head", ""))
        state[got["name"]] = {"sha": digest, "runs": old.get("runs", 0) + 1, "same": old.get("same", 0) + same,
                              "head": head}       # its first line: cache.unused --acted --names maps a packet back to hooks
        rows.append(f"{day}\tlive:{top.name}{TAG}\t{got['name']}\t{size}\t{0 if same else size}\t{got['ms']}\t{got['exit']}"
                    f"\t{kept.get(got['name'], 0)}\n")
    if os.environ.get("GHM_SUBAGENT") == "1":    # subagent_start.py replays the start for a helper: not a start
        rows, state = [], None
    try:
        if state is not None:
            kit.save(top, STATE, state)
        (kit.home(top) / FULL).write_text(full + "\n", encoding="utf-8")
        if rows:
            startpack_ledger_path().parent.mkdir(parents=True, exist_ok=True)
            with startpack_ledger_path().open("a", encoding="utf-8") as out:
                out.writelines(rows)
    except OSError:
        pass
    system = " | ".join([r["system"] for r in results if r["system"]] + ([failed] if failed else []))
    answer = kit.context(str(ev.get("hook_event_name") or "SessionStart"), text) if text.strip() else {}
    if system:
        answer["systemMessage"] = system
    return answer or None


def startpack_rows(top: Path) -> dict:
    """{hook: [(bytes, changed, ms, exit), ...]} from this repo's live rows in the ledger, oldest first."""
    out: dict = {}
    try:
        lines = startpack_ledger_path().read_text(encoding="utf-8").splitlines()
    except OSError:
        return out
    for line in lines:
        cols = line.split("\t")
        if len(cols) >= 7 and cols[1] == f"live:{Path(top).name}{TAG}":
            try:
                out.setdefault(cols[2], []).append((int(cols[3]), int(cols[4]), int(cols[5]), int(cols[6])))
            except ValueError:
                continue
    return out


def demote(top: Path, slow: int = SLOW_MS, rent: Path | None = None) -> list:
    """[(hook, why)] for hooks to take off the start."""
    found = []
    for hook, rows in sorted(startpack_rows(top).items()):
        timeouts = sum(1 for r in rows if r[3] == -1)
        median = statistics.median(r[2] for r in rows)
        if timeouts:
            found.append((hook, f"timed out in {timeouts} of {len(rows)} starts"))
        elif median > slow and len(rows) >= MIN_STARTS:
            found.append((hook, f"median {median:.0f} ms over {slow} ms in {len(rows)} starts"))
    try:
        rent_lines = Path(rent).read_text(encoding="utf-8").splitlines() if rent else []
    except OSError:
        rent_lines = []
    for line in rent_lines:
        cols = line.split("\t")
        if len(cols) >= 3 and cols[1].isdigit() and cols[2].isdigit():
            if int(cols[1]) >= RENT_SEEN and int(cols[2]) == 0 and cols[0] not in {h for h, _ in found}:
                found.append((cols[0], f"seen in {cols[1]} sessions, acted on in none (rent)"))
    return found


def adopt(top: Path) -> str:
    """startpack.txt text for the SessionStart hooks in top's settings.json (itself left out)."""
    try:
        groups = json.loads((Path(top) / ".claude" / "settings.json").read_text(encoding="utf-8"))["hooks"]["SessionStart"]
    except (OSError, ValueError, KeyError, TypeError):
        return ""
    out = ["# cache.startpack list: one SessionStart hook per line (from settings.json by `adopt`)"]
    for group in groups:
        matcher = str(group.get("matcher") or "")
        for hook in group.get("hooks", []):
            command = str(hook.get("command") or "")
            if command and "cache_startpack.py" not in command and "switchboard.py" not in command:   # not the runners
                first = "first " if "doctorGHM" in command else ""
                out.append((f"@{matcher} " if matcher and matcher != "*" else "") + first + command)
    return "\n".join(out) + "\n"


def snapshot(top: Path) -> dict:
    out = {}
    for root, dirs, files in os.walk(top):
        dirs[:] = [d for d in dirs if d not in ("objects", "__pycache__", "node_modules")]
        for f in files:
            path = Path(root) / f
            try:
                st = path.stat()
            except OSError:
                continue
            out[path.relative_to(top).as_posix()] = (st.st_mtime_ns, st.st_size)
    return out


def settle(top: Path, longest: float = 180) -> None:
    """Wait while a lock file a background job holds is there (graphify-out/*.lock, .git/*.lock), up to longest s."""
    end = time.time() + longest
    while time.time() < end and any(next(Path(top).glob(pat), None) for pat in ("graphify-out/*.lock", "graphify-out/.*.lock", ".git/*.lock")):
        time.sleep(0.5)


def ablate(repo: Path, timeout: float = 120) -> list:
    """[(hook, bytes, ms, exit, [files written])] for each start hook, each run alone in a fresh clone of repo."""
    import shutil
    import tempfile
    rows = []
    with tempfile.TemporaryDirectory(prefix="startpack-ablate-") as tmp:
        clone = Path(tmp) / "c"
        cloned = subprocess.run(["git", "clone", "-q", "--local", str(repo), str(clone)], capture_output=True,
                                text=True, errors="replace")
        if cloned.returncode:
            print(f"ablate: git clone failed: {cloned.stderr.strip()[-300:]}", file=sys.stderr)
            return rows
        if (Path(repo) / LIST).is_file():
            (clone / ".claude").mkdir(exist_ok=True)
            shutil.copy(Path(repo) / LIST, clone / LIST)
        todo = [e for e in entries(clone) if not e["source"]]
        if not todo:
            (clone / ".claude").mkdir(exist_ok=True)
            (clone / LIST).write_text(adopt(clone), encoding="utf-8")
            todo = [e for e in entries(clone) if not e["source"]]
        given = json.dumps({"hook_event_name": "SessionStart", "source": "startup", "cwd": str(clone),
                            "session_id": "ablate"})
        for entry in todo:
            before = snapshot(clone)
            got = run_pack_entry(entry, given, clone, timeout)
            settle(clone)          # a hook's background job (a graph rebuild) is charged to that hook, not the next
            after = snapshot(clone)
            wrote = sorted(p for p in after if before.get(p) != after[p])
            rows.append((entry["name"], len((got["text"] + got["system"]).encode("utf-8")), got["ms"], got["exit"], wrote))
    return rows


def main(argv: list) -> int:
    args = [a for a in argv if not a.startswith("--")]
    flags = {a.split("=")[0]: (a.split("=", 1)[1] if "=" in a else "") for a in argv if a.startswith("--")}
    verb = args[0] if args else ""
    if verb == "run":
        top = Path(args[2] if len(args) > 2 else ".").resolve()
        hit = [e for e in entries(top) if e["name"] == (args[1] if len(args) > 1 else "")]
        if not hit:
            print("startpack: no listed hook by that name: " + ", ".join(e["name"] for e in entries(top)))
            return 1
        got = run_pack_entry(hit[0], json.dumps({"hook_event_name": "SessionStart", "source": "startup", "cwd": str(top)}),
                      top, 60)
        print(got["text"] or "(said nothing)")
        return 0
    top = Path(args[1] if len(args) > 1 else ".").resolve()
    if verb == "ablate":
        rows = ablate(top)
        for hook, size, ms, code, wrote in rows:
            print(f"{size:6d} B {ms:6d} ms exit {code:3d}  {hook}" + (f"  wrote: {', '.join(wrote[:6])}"
                  + (f" (+{len(wrote) - 6})" if len(wrote) > 6 else "") if wrote else ""))
        print(f"off, all {len(rows)} hooks would remove {sum(r[1] for r in rows)} B of start text and "
              f"{sum(r[2] for r in rows)} ms of hook time; {sum(1 for r in rows if r[4])} of them write state")
        return 0 if rows else 1
    if verb == "adopt":
        print(adopt(top), end="")
        return 0
    if verb == "show":
        path = kit.home(top) / FULL
        print(path.read_text(encoding="utf-8") if path.is_file() else "startpack: no packet kept yet")
        return 0
    if verb == "ledger":
        for hook, rows in sorted(startpack_rows(top).items(), key=lambda kv: -sum(r[0] for r in kv[1])):
            print(f"{hook}: {len(rows)} starts, median {statistics.median(r[2] for r in rows):.0f} ms, "
                  f"{sum(1 for r in rows if r[3] == -1)} timeouts, mean {sum(r[0] for r in rows) / len(rows):.0f} B, "
                  f"{sum(1 for r in rows if r[1] == 0) / len(rows):.0%} unchanged")
        return 0
    if verb == "demote":
        slow = int(flags.get("--slow") or SLOW_MS)
        found = demote(top, slow, Path(flags["--rent"]) if flags.get("--rent") else None)
        for hook, why in found:
            print(f"demote {hook}: {why}")
        if not found:
            print("startpack: nothing to demote")
        if "--apply" in flags and found:
            path = kit.home(top) / OFF
            path.write_text("\n".join(sorted(set(off_list(top)) | {h for h, _ in found})) + "\n", encoding="utf-8")
            print(f"written: {path}")
        return 0
    print(__doc__.split("\n\n")[0])
    return 2


def selftest() -> int:
    mixed = parse('graph rebuilding\n{"systemMessage": "for Max", "suppressOutput": true}')
    if mixed != ("graph rebuilding", "for Max") or parse('{"systemMessage": "x"}') != ("", "x") or parse("a\n{b") != ("a\n{b", ""):
        print(f"  a plain line then a JSON line was not split into context and system message: {mixed!r}", file=sys.stderr)
        return 1
    top = kit.sandbox()
    os.environ["GHM_STARTBYTES"] = str(top / "ledger.tsv")
    py = f'"{Path(sys.executable).as_posix()}"'            # quoted: C:/Program Files has a space
    hooks = top / "h"
    hooks.mkdir()
    (hooks / "rules.py").write_text("print('Batch independent calls in one message.')\nprint('rule two is long enough')\nprint('hello Max, the start')\n")
    (hooks / "twin.py").write_text("import json\nprint(json.dumps({'hookSpecificOutput': {'hookEventName': 'SessionStart',"
                                   " 'additionalContext': '- **batch** independent calls in one message.\\nown line here'},"
                                   " 'systemMessage': 'hello Max, the start'}))\n")
    (hooks / "clock.py").write_text("import time\nprint('now', time.time())\n")
    (hooks / "compact.py").write_text("print('only after a compaction')\n")
    (hooks / "big.py").write_text("print('x' * 400)\n")
    (hooks / "slow.py").write_text("import time\ntime.sleep(5)\nprint('late')\n")
    (top / ".claude").mkdir()
    (top / LIST).write_text(f"# list\nfirst {py} h/rules.py\n{py} h/clock.py\n{py} h/twin.py\n@compact {py} h/compact.py\n"
                            f"{py} h/big.py\n{py} h/slow.py\n", encoding="utf-8")
    bad = []
    os.environ["GHM_STARTPACK_TIMEOUT"], os.environ["GHM_STARTPACK_CAP"] = "2", "300"
    ev = {"hook_event_name": "SessionStart", "source": "startup", "cwd": str(top)}
    began = time.perf_counter()
    first = reply(ev) or {}
    took = time.perf_counter() - began
    text = (first.get("hookSpecificOutput") or {}).get("additionalContext", "")
    bad += ["the twin line was not deduped"] * (text.lower().count("independent calls") != 1)
    bad += ["the twin's own line was lost"] * ("own line here" not in text)
    bad += ["systemMessage not passed on"] * (not first.get("systemMessage", "").startswith("hello Max, the start"))
    bad += ["the timed-out hook was not reported"] * any("1 of 5 start hooks FAILED: slow.py (timed out)" not in said
                                                       for said in (text, first.get("systemMessage", "")))
    bad += ["a systemMessage line was given twice"] * ("hello max, the start" in text.lower())
    bad += ["a compact-only hook ran at startup"] * ("only after a compaction" in text)
    bad += ["the cap did not cut big.py with a pointer"] * ("x" * 400 in text or "big.py cut past 300 B" not in text)
    bad += ["the full packet lost big.py"] * ("x" * 400 not in (kit.home(top) / FULL).read_text())
    bad += [f"the slow hook was waited out: {took:.1f} s"] * (took > 4.5 or "late" in text.splitlines())
    reply(ev)
    again = (reply(ev) or {}).get("hookSpecificOutput", {}).get("additionalContext", "")
    bad += ["stable text not laid out before the clock"] * (not again.startswith("Batch") or again.find("now ") < again.find("own line"))
    twins = [{"name": n, "text": f"{n} says the same long line", "system": ""} for n in ("a.py", "b.py", "c.py")]
    orders = {pack(twins, shares, 9999, "")[0] for shares in ({"a.py": 0.67, "b.py": 0.75}, {"a.py": 0.75, "b.py": 0.8})}
    bad += [f"a moving share reordered two steady hooks: {orders}"] * (len(orders) != 1 or not orders.pop().startswith("a.py"))
    rows = startpack_rows(top)
    bad += [f"ledger rows wrong: {sorted(rows)}"] * (len(rows.get("clock.py", [])) != 3 or len(rows) != 5)
    heads = {n: v.get("head") for n, v in kit.load(top, STATE).items()}
    bad += [f"no first line kept per hook: {heads}"] * (heads.get("rules.py") != "batch independent calls in one message.")
    bad += ["the clock was logged as unchanged"] * (any(r[1] == 0 for r in rows.get("clock.py", [])))
    bad += ["the stable hook was logged as changed on start 2"] * (rows.get("rules.py", [(0, 1)] * 2)[1][1] != 0)
    os.environ["GHM_SUBAGENT"] = "1"
    reply(ev)
    del os.environ["GHM_SUBAGENT"]
    bad += ["a subagent's replay was logged as a start"] * (len(startpack_rows(top).get("clock.py", [])) != 3)
    found = dict(demote(top, slow=1))
    bad += ["a slow hook was proposed after under MIN_STARTS starts"] * any("median" in why for why in found.values())
    bad += ["the timed-out hook was not proposed"] * ("timed out" not in found.get("slow.py", ""))
    rent = top / "rent.tsv"
    rent.write_text("twin.py\t25\t0\nrules.py\t25\t3\n")
    found = dict(demote(top, rent=rent))
    bad += ["rent: an unused hook was not proposed"] * ("rent" not in found.get("twin.py", ""))
    bad += ["rent: a used hook was proposed"] * ("rules.py" in found)
    bad += ["something demoted without --apply"] * bool(off_list(top))
    (kit.home(top) / OFF).write_text("twin.py\n")
    off = (reply(ev) or {}).get("hookSpecificOutput", {}).get("additionalContext", "")
    bad += ["a demoted hook still ran"] * ("own line here" in off or "demoted): twin.py" not in off)
    (top / ".claude" / "settings.json").write_text(json.dumps({"hooks": {"SessionStart": [
        {"hooks": [{"type": "command", "command": "python a.py"}, {"command": "python x/cache_startpack.py --hook"}]},
        {"matcher": "compact", "hooks": [{"command": "python b.py --after"}]}]}}))
    made = adopt(top)
    bad += [f"adopt wrong: {made!r}"] * ("\npython a.py\n@compact python b.py --after\n" not in made or "cache_startpack" in made)
    git = lambda *a: subprocess.run(["git", *a], cwd=top, capture_output=True)
    (top / LIST).write_text(f"{py} h/rules.py\n{py} -c \"open('made.txt','w').write('x')\"\n", encoding="utf-8")
    git("add", "-A"), git("commit", "-q", "--no-verify", "-m", "list")
    (top / "graphify-out").mkdir(exist_ok=True)
    (top / "graphify-out" / ".fresh.lock").write_text("")
    began = time.time()
    settle(top, 1.0)
    bad += ["settle did not wait for a held lock"] * (time.time() - began < 0.9)
    (top / "graphify-out" / ".fresh.lock").unlink()
    began = time.time()
    settle(top, 1.0)
    bad += ["settle waited with no lock held"] * (time.time() - began > 0.5)
    rows = {r[0]: r for r in ablate(top)}
    bad += [f"ablate rows wrong: {rows}"] * (len(rows) != 2 or rows.get("rules.py", (0, 0))[1] < 40)
    bad += ["ablate missed the file a hook wrote"] * (not any(r[4] == ["made.txt"] for r in rows.values()))
    bad += ["ablate wrote into the repo itself"] * (top / "made.txt").exists()
    (top / LIST).unlink()
    (top / ".claude" / "compactpack.txt").write_text(f"{py} h/rules.py\n{py} h/twin.py\n", encoding="utf-8")
    me = [sys.executable, "-S", "-B", str(Path(__file__).resolve())]
    done = subprocess.run(me + ["--list", ".claude/compactpack.txt", "--hook"], cwd=top, capture_output=True, text=True,
                          input=json.dumps({"hook_event_name": "PreCompact", "cwd": str(top)}))
    bad += [f"PreCompact packet wrong: {done.stdout!r}"] * (not done.stdout.startswith("Batch independent calls")
                                                         or done.stdout.lower().count("independent calls") != 1)
    bad += ["PreCompact rows mixed into the start ledger"] * (len(startpack_rows(top).get("rules.py", [])) != 4)
    configure(".claude/compactpack.txt")
    bad += ["PreCompact rows not under their own tag"] * (len(startpack_rows(top).get("rules.py", [])) != 1)
    configure(".claude/startpack.txt")
    (hooks / "crash.py").write_text("print('half done')\nraise SystemExit('it broke')\n")
    (hooks / "tell.py").write_text("import sys\nprint('a word to Max', file=sys.stderr)\nsys.exit(2)\n")
    (top / LIST).write_text(f'{py} "$CLAUDE_PROJECT_DIR/h/big.py"\n{py} "$CLAUDE_PROJECT_DIR/h/gone.py"\n'
                            f'{py} "${{CLAUDE_PROJECT_DIR}}/h/crash.py"\n{py} h/tell.py\n', encoding="utf-8")
    os.environ["GHM_STARTPACK_CAP"], os.environ["GHM_STARTPACK_TIMEOUT"] = "6000", "30"
    which = shutil.which
    for find in (which, lambda name: None):              # with a shell, and (Windows) with no Git sh to be found
        shutil.which = find
        try:
            got = reply(ev) or {}
        finally:
            shutil.which = which
        said, told = (got.get("hookSpecificOutput") or {}).get("additionalContext", ""), got.get("systemMessage", "")
        bad += [f"$CLAUDE_PROJECT_DIR was not filled in: {said!r}"] * ("x" * 400 not in said)
        bad += [f"failed hooks not named: {told!r}"] * any(
            part not in where for where in (said, told)
            for part in ("2 of 4 start hooks FAILED", "gone.py (exit 2: ", "crash.py (exit 1: it broke)"))
        bad += [f"an exit 2 message was lost or called a failure: {told!r}"] * ("a word to Max" not in told or "tell.py (" in told)
    (top / LIST).unlink()
    bad += ["spoke with no list file"] * (reply(ev) is not None)
    return kit.report("cache.startpack", bad)


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    if "--list" in sys.argv[1:-1]:
        at = sys.argv.index("--list")
        configure(sys.argv[at + 1])
        del sys.argv[at:at + 2]
    if sys.argv[1:2] == ["--hook"]:
        hooked = kit.event()
        if str(hooked.get("hook_event_name") or "SessionStart") in ("SessionStart", "UserPromptSubmit", "SubagentStart"):
            kit.run(lambda _ev: reply(hooked))
        try:                     # PreCompact and the rest read plain stdout: the packet as text (idea #10)
            said = reply(hooked) or {}
            text = (said.get("hookSpecificOutput") or {}).get("additionalContext", "")
            print(text) if text else None
        except Exception as err:
            kit.swallowed(hooked, err)
        sys.exit(0)
    sys.exit(main(sys.argv[1:]))
