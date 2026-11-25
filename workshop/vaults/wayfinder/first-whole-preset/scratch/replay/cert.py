"""Certify replay.py on one made-up transcript whose answers are worked out here by hand, not by the pieces."""
import json
import subprocess
import sys
import tempfile
from pathlib import Path

here, loadout = Path(__file__).parent, sys.argv[1]
rows, n = [], 0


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
trim_note = "[trim.pointer: 120 lines left out here; the whole 9999 bytes are in scratch/out/XX.txt. " \
            "Read it with offset and limit, or grep it; do not print it whole.]"
once_gain = 1000 - len(note)
trim_gain = lambda tid: 9999 - (80 * 49 + 80 + len(trim_note.replace("XX", tid)))  # noqa: E731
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
with tempfile.TemporaryDirectory() as tmp:
    (Path(tmp) / "s.jsonl").write_text("\n".join(map(json.dumps, rows)), encoding="utf-8")
    done = subprocess.run([sys.executable, "-B", str(here / "replay.py"), loadout, "--root", tmp], capture_output=True, text=True, encoding="utf-8")
got, bad = json.loads(done.stdout) if done.returncode == 0 else {}, 0
print(done.stderr[-1500:])
for key, value in want.items():
    ok = got.get(key) == value
    bad += not ok
    print("ok  " if ok else "BAD ", key, "" if ok else f"\n     want {value}\n     got  {got.get(key)}")
print("CERTIFIED" if not bad else f"{bad} WRONG")
