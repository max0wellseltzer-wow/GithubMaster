"""Certify replay.py and table.py on made-up transcripts whose answers are worked out here by hand, not by the pieces.

    python cert.py <GithubMaster>/loadout

Part 1 is replay.py on one session. Part 2 is table.py (and lab.py, lab3.py, lab5.py, lab6.py on its table) on planted
cases, one for each fix of 2026-11-27: the three trim.pointer note forms, a note quoted by a command that is not a cut,
the sweep over the knobs trim.pointer has today, attachments that are not context, a failing and a persisted output
left out of the sweep, applied context edits, the subagent column, the default skip of probe folders and --project,
settings read from the walk's own folders, an unknown model printed as a fault, and lab5/lab6 on a corpus too small.
"""
import json
import os
import pickle
import subprocess
import sys
import tempfile
from pathlib import Path

here, loadout = Path(__file__).parent, sys.argv[1]
rows, n = [], 0
env = {k: v for k, v in os.environ.items() if k != "CLAUDE_PROJECT_DIR"}  # trim.pointer names its file from this


def ask(mid, out, tool=None, read=0, write=0, split=False):
    global n
    n += 1
    use = {"input_tokens": 3, "cache_read_input_tokens": read, "cache_creation_input_tokens": write, "output_tokens": out,
           "cache_creation": {"ephemeral_1h_input_tokens": write, "ephemeral_5m_input_tokens": 0}}
    content = [{"type": "tool_use", "id": f"t{n}", "name": tool[0], "input": tool[1]}] if tool else [{"type": "text", "text": "ok"}]
    if split:                                                   # the same request written twice, first with a partial count
        rows.append({"type": "assistant", "timestamp": "2026-01-01", "message": {"id": mid, "model": "m", "usage": {**use, "output_tokens": 1}, "content": []}})
    rows.append({"type": "assistant", "timestamp": "2026-01-02", "message": {"id": mid, "model": "m", "usage": use, "content": content}})
    return f"t{n}"


def result(tid, shown, res):
    rows.append({"type": "user", "toolUseResult": res, "message": {"content": [{"type": "tool_result", "tool_use_id": tid, "content": shown}]}})


body = "a" * 1000
big = "\n".join(["x" * 49] * 200)                               # 200 lines, 9,999 bytes
kept = "[trim.pointer: 5 lines left out here; the whole 8377 bytes are in scratch/out/z.txt. Read it]" + "y" * 100
read = lambda tid: result(tid, body, {"type": "text", "file": {"filePath": "C:/r/a.py", "content": body, "numLines": 1}})  # noqa: E731
read(ask("r1", 10, ("Read", {"file_path": "C:/r/a.py"}), write=20000))
read(ask("r2", 20, ("Read", {"file_path": "C:/r/a.py"}), read=20000, split=True))          # the repeat: read.once would act
result(ask("r3", 30, ("Bash", {"command": "x"}), read=21000), big, {"stdout": big, "stderr": "", "interrupted": False, "isImage": False})
result(ask("r4", 40, ("PowerShell", {"command": "x"}), read=22000), big, {"stdout": big, "stderr": "", "interrupted": False, "isImage": False})
result(ask("r5", 50, ("Bash", {"command": "y"}), read=23000), kept, {"stdout": kept, "stderr": "", "interrupted": False, "isImage": False})
ask("r6", 60, ("Artifact", {}), write=30000)                                               # a cold request, and a denied tool
rows.append({"type": "system", "subtype": "compact_boundary"})
read(ask("r7", 70, ("Read", {"file_path": "C:/r/a.py"}), read=5000))                       # after a compaction: not a repeat
ask("r8", 80)

note = "[read.once: unchanged since you last read it in this context (1 lines, the same bytes); use that copy. " \
       "If it is not in your context, Read it again with offset 1.]"
# trim.pointer of 2026-11-27 on `big` (KEEP 4000: 40 lines from each end, each 49 bytes and a newline): its header,
# the 40 + 40 lines, one line counting the 120 left out (5,999 bytes), and the 81 newlines between those 82 lines
trim_note = "[trim.pointer: 200 lines, 9999 bytes (~2499 tokens); the middle is left out; the whole text is in scratch/out/XX.txt. " \
            "Read it with offset and limit, or grep it; do not print it whole.]"
gone_line = "… 120 lines, 5999 bytes left out here …"
size = lambda text: len(text.encode("utf-8"))  # noqa: E731
once_gain = 1000 - len(note)
trim_gain = lambda tid: 9999 - (size(trim_note.replace("XX", tid)) + 80 * 49 + size(gone_line) + 81)  # noqa: E731
want = {
    "requests": 8, "compactions": 1, "tool_calls": 7, "denied_tools_called": {"Artifact": 1},
    "usage_total": {"requests": 8, "input": 24, "cache_write": 50000, "cache_write_1h": 50000, "cache_read": 91000, "output": 360},
    "cold_requests_after_first": {"n": 1, "cache_write_tokens": 30000},
    "saved": {"reads.once | replay": [1, once_gain, once_gain * 4],                # after r2: r3 r4 r5 r6 follow
              "trim.pointer | replay": [1, trim_gain("t3"), trim_gain("t3") * 3],
              "trim.pointer | gap: PowerShell": [1, trim_gain("t4"), trim_gain("t4") * 2],
              "trim.pointer | real": [1, 8377 - len(kept), (8377 - len(kept)) * 1]},
    "results_in_all": [6, 3 * 1000 + 2 * 9999 + len(kept), 1000 * 5 + 1000 * 4 + 9999 * 3 + 9999 * 2 + len(kept) * 1 + 1000 * 1],
}
bad = 0


def check(name, got, value):
    global bad
    ok = got == value
    bad += not ok
    print("ok  " if ok else "BAD ", name, "" if ok else f"\n     want {value}\n     got  {got}")


def run(*args, cwd=None):
    return subprocess.run([sys.executable, "-B", *map(str, args)], capture_output=True, text=True, encoding="utf-8", env=env, cwd=cwd)


print("part 1: replay.py")
with tempfile.TemporaryDirectory() as tmp:
    (Path(tmp) / "s.jsonl").write_text("\n".join(map(json.dumps, rows)), encoding="utf-8")
    done = run(here / "replay.py", loadout, "--root", tmp)
got = json.loads(done.stdout) if done.returncode == 0 else {}
print(done.stderr[-1500:])
for key, value in want.items():
    check(key, got.get(key), value)

# part 2: table.py --------------------------------------------------------------------------------------------------
print("part 2: table.py and the labs on its table")
t2, sub = [], []
stamp = lambda i: f"2026-11-27T10:{i:02d}:00Z"  # noqa: E731


def said(rows_, mid, i, tool=None, model="claude-new-9", base=(3, 100, 500), cm=None, text=None):
    content = [{"type": "tool_use", "id": tool[0], "name": tool[1], "input": {"command": "c"}}] if tool else [{"type": "text", "text": text or "ok"}]
    m = {"id": mid, "model": model, "content": content,
         "usage": {"input_tokens": base[0], "cache_read_input_tokens": base[1], "cache_creation_input_tokens": base[2], "output_tokens": 10}}
    if cm:
        m["context_management"] = cm
    rows_.append({"type": "assistant", "timestamp": stamp(i), "cwd": WORK, "message": m})


def gave(rows_, tid, shown, res, error=False):
    block = {"type": "tool_result", "tool_use_id": tid, "content": shown}
    if error:
        block["is_error"] = True
    row = {"type": "user", "uuid": f"u-{tid}", "message": {"content": [block]}}
    if res is not None:
        row["toolUseResult"] = res
    rows_.append(row)


lines_note = ("[trim.pointer: 300 lines, 20000 bytes (~5000 tokens); the middle is left out; the whole text is in scratch/out/b1.txt. "
              "Read it with offset and limit, or grep it; do not print it whole.]\n" + "z" * 500)
wide_note = "[trim.pointer: 3 lines, 9000 bytes (~2250 tokens); long lines cut; the whole text is in scratch/out/b2.txt]\n" + "q" * 300
test_note = "E   assert 1 == 2\nFAILED t.py::x\n[trim.pointer: pytest cut to its failures; the whole 7000 bytes are in scratch/out/b3.txt]"
quoted = "log.txt:4: [trim.pointer: 9 lines, 99999 bytes (~1 tokens); the middle is left out; the whole text is in scratch/out/old.txt."
preview = "<persisted-output>\nOutput too large (12.0KB). Full output saved to: /x/tool-results/b7.txt\n\nPreview (first 2KB):\n" + "p" * 2000
cut_kept = ("<persisted-output>\nOutput too large (9.0KB). Full output saved to: /x/tool-results/b8.txt\n\nPreview (first 2KB):\n"
            + lines_note.replace("b1.txt", "b8.txt")[:2000])
bash = lambda text: {"stdout": text, "stderr": "", "interrupted": False, "isImage": False}  # noqa: E731
with tempfile.TemporaryDirectory() as tmp:
    root, WORK = Path(tmp) / "projects", Path(tmp) / "repo"
    (WORK / ".claude").mkdir(parents=True)
    (WORK / ".claude" / "settings.json").write_text(json.dumps({"autoCompactWindow": 300000}), encoding="utf-8")
    WORK = str(WORK)
    t2.append({"type": "attachment", "uuid": "a1", "attachment": {"type": "prompt_snapshot", "systemPrompt": "s" * 50000}})
    t2.append({"type": "attachment", "uuid": "a2", "attachment": {"type": "structured_output", "data": {"x": "d" * 9000}}})
    t2.append({"type": "attachment", "uuid": "a3", "attachment": {"type": "hook_success", "hookEvent": "SessionStart", "content": "hello there"}})
    for i, (tid, shown, res, err) in enumerate([("b1", lines_note, bash(lines_note), False), ("b2", wide_note, None, False),
                                                ("b3", test_note, bash(test_note), False), ("b4", quoted, bash(quoted), False),
                                                ("b5", big, bash(big), False), ("b6", big, None, True),
                                                ("b7", preview, {**bash(""), "persistedOutputPath": "/x/b7.txt"}, False),
                                                ("b8", cut_kept, None, False)]):
        said(t2, f"m{i}", i, (tid, "Bash"), cm={"applied_edits": [{"type": "clear_tool_uses_20250919", "cleared_input_tokens": 8541,
                                                                 "cleared_tool_uses": 3}]} if tid == "b4" else None)
        gave(t2, tid, shown, res, err)
    said(t2, "m9", 9)
    said(sub, "s1", 20, ("c1", "Bash"), base=(3, 100, 500))
    gave(sub, "c1", "fine", None)
    said(sub, "s2", 21, base=(3, 603, 20), text="done!")
    probe = [{"type": "system", "subtype": "compact_boundary", "compactMetadata": {"trigger": "auto", "preTokens": 1}}]
    for name, rows_ in (("work/s.jsonl", t2), ("work/s/subagents/agent-x.jsonl", sub), ("x-probe-y/p.jsonl", probe)):
        (root / name).parent.mkdir(parents=True, exist_ok=True)
        (root / name).write_text("\n".join(map(json.dumps, rows_)), encoding="utf-8")
    (root / "work/s/subagents/agent-x.meta.json").write_text(json.dumps({"agentType": "Explore"}), encoding="utf-8")
    pkl = Path(tmp) / "t.pkl"
    done = run(here / "table.py", loadout, pkl, "--root", root)
    print(done.stderr[-1500:])
    table = pickle.loads(pkl.read_bytes()) if done.returncode == 0 else []
    every = run(here / "table.py", loadout, Path(tmp) / "all.pkl", "--root", root, "--skip", "none")
    only = run(here / "table.py", loadout, Path(tmp) / "only.pkl", "--root", root, "--project", "x-*", "--skip", "none")
    main = next((c for c in table if c["where"] == "main"), {"items": [], "requests": [], "cwd": None})
    agent = next((c for c in table if c["where"] == "subagent"), {})
    extra = {label_id: x[5] for label_id, x in zip(["b1", "b2", "b3", "b4", "b5", "b6", "b7", "b8"], [x for x in main["items"] if x[1] == "tool"])}
    real = lambda tid: (extra.get(tid) or {}).get("real")  # noqa: E731
    check("trim note, head-and-tail form: bytes saved", real("b1"), 20000 - size(lines_note))
    check("trim note, long-lines form, a transcript with no toolUseResult", real("b2"), 9000 - size(wide_note))
    check("trim note, pytest form", real("b3"), 7000 - size(test_note))
    check("a note quoted by a command is not a cut", extra.get("b4"), None)
    sweep = (extra.get("b5") or {}).get("sweep") or {}
    check("sweep keyed by trim.pointer's knobs of today (LIMIT, KEEP)", sorted(sweep),
          sorted([(6000, 4000), (4000, 3000), (3000, 2000), (2000, 1500), (8000, 4000), (6000, 2000)]))
    check("sweep at LIMIT 6000 KEEP 4000 saves what trim.pointer would", sweep.get((6000, 4000)), trim_gain("b5"))
    check("a failing command is not swept", extra.get("b6"), {"error": True})
    check("an output the CLI already persisted is not swept", extra.get("b7"), {"persisted": True})
    check("a cut the CLI then persisted is not a real cut", extra.get("b8"),
          {"persisted": True, "kept": "b8.txt", "cuts": {"b8.txt": 20000}, "readback": False})
    check("attachments in context: only the hook", [x[2] for x in main["items"] if x[1] == "att"], ["hook:SessionStart:hello there"])
    check("not counted, printed", "'prompt_snapshot': 1" in done.stdout and "'structured_output': 1" in done.stdout, True)
    check("applied edits read", [r.get("cleared") for r in main["requests"]][3:5], [(3, 8541), (0, 0)])
    check("subagent column", agent.get("sub"), {"model": "claude-new-9", "base": 603, "requests": 2, "return_bytes": 5})
    check("probe folder skipped by default; compactions 0", "0 compactions" in done.stdout and "skipped: 1 projects" in done.stdout, True)
    check("--skip none keeps it; compactions 1", "1 compactions" in every.stdout, True)
    check("--project keeps only its glob", only.stdout.split(" contexts")[0], "1")
    check("walk's cwd recorded", main["cwd"], WORK)
    lab3 = run(here / "lab3.py", pkl)
    check("lab3 reads settings from the walk's own folder", f'"{Path(WORK) / ".claude" / "settings.json"}"' in lab3.stdout
          and '"autoCompactWindow": 300000' in lab3.stdout, True)
    lab = run(here / "lab.py", pkl, Path(tmp) / "lab.json")
    check("lab.py exits 0 on a tiny table", lab.returncode, 0)
    labbed = json.loads((Path(tmp) / "lab.json").read_text(encoding="utf-8")) if lab.returncode == 0 else {}
    check("E6 real cuts leave out the persisted one", labbed.get("E6 real cuts: n, bytes saved, whole output read back later"),
          [3, real("b1") + real("b2") + real("b3"), 0])
    check("E6 cut then persisted, apart", labbed.get("E6 cuts the CLI then persisted anyway (the model saw a preview either way): n, whole bytes"),
          [1, 20000])
    check("unknown model is a printed fault", "FAULT: model 'claude-new-9'" in lab.stderr, True)
    stub = Path(tmp) / "fit.json"
    stub.write_text(json.dumps({"E4 fit, all models": {"tokens per unit": {"user text bytes": 0.25, "tool result bytes": 0.3}}}), encoding="utf-8")
    (Path(tmp) / "comps.json").write_text("[]", encoding="utf-8")
    for name in ("lab5.py", "lab6.py"):
        done = run(here / name, pkl, Path(tmp) / "comps.json", stub)
        check(f"{name} on a corpus too small: exit 0, 'not enough data: n=0'", (done.returncode, "not enough data: n=0" in done.stdout), (0, True))
print("CERTIFIED" if not bad else f"{bad} WRONG")
