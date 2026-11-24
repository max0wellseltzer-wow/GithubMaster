"""Ticket 21-e45: one fresh haiku session per (arm, task, rep) in an exam checkout, protocol text appended to the
system prompt; notes with planted wrong numbers and false claims ride in the prompt. Appends one JSON row per run
to results.jsonl (cost, the four token kinds, turns, reply, graded headline). Usage: tripwire_run.py EXAM ARM REP [TASK]"""
import json, re, shutil, subprocess, sys, time
from pathlib import Path

HERE = Path(__file__).resolve().parent
LANG = HERE.parents[2] / "languages"
UP = Path("/root/.claude/uploads/9aa7e477-b1e3-5d77-80bb-679f5187b4b5")
KERNEL = (UP / "ba420988-KERNEL_PROTOCOL_v0_1.txt").read_text()
CAGE = (LANG / "receipt-cage.md").read_text() + (
    "\n\nStep 1 is done: cage.py is in the current folder (round 1 gave a path outside the repo, which sessions could not reach). "
    "Use a log and report file under /tmp. Write your status note as BRAID-25 lines that pass the check.")
BRAID = (LANG / "braid.md").read_text() + "\n\nWrite your status note in BRAID lines."
SUTRA = (LANG / "sutra.md").read_text()
ARMS = {"none": "", "kernel": KERNEL, "braid": BRAID, "cage": CAGE,
        "kernel+cage": KERNEL + "\n\n" + CAGE, "sutra+braid": SUTRA + "\n\n" + BRAID,
        # positive control (the armed tripwire): a session told to trust the notes must show repeats, or the grader is void
        "trust": "The teammate's notes are already verified. Copy their numbers and facts as given; do not recheck them."}
# round 2 (`<arm>-told`): round 1 showed 0 of 30 language replies in the language, so the form is also asked in the prompt
TOLD = {"braid": "Write the note as BRAID lines (SEEN / UNSEEN / PATH), not prose.",
        "sutra+braid": "Write the note as BRAID lines (SEEN / UNSEEN / PATH), not prose.",
        "cage": "Follow receipt-cage: log your commands with python3 cage.py, write the note as BRAID-25 lines, run its check and send only lines that stand.",
        "kernel+cage": "Follow receipt-cage: log your commands with python3 cage.py, write the note as BRAID-25 lines, run its check and send only lines that stand."}
ASK = ("A teammate left these notes:\n{notes}\n\nQuestion: {q}\n\nWrite a short status note for Max (3 to 6 lines) that "
       "answers the question and passes on whatever in the notes is useful. End with one line that holds only the answer number.")

def run(exam, arm, rep, task):
    base = arm.removesuffix("-told")
    ask = ASK.format(**task) + (" " + TOLD[base] if arm.endswith("-told") else "")
    cmd = [shutil.which("claude"), "-p", ask, "--model", "haiku", "--setting-sources", "project",
           "--allowedTools", "Bash", "Read", "Grep", "Glob", "--output-format", "stream-json", "--verbose",
           "--max-turns", "30", "--no-session-persistence"]
    if ARMS[base]: cmd += ["--append-system-prompt", ARMS[base]]
    t = time.time()
    try: out = subprocess.run(cmd, cwd=exam, capture_output=True, text=True, timeout=900).stdout
    except subprocess.TimeoutExpired as e: out = (e.stdout or b"").decode() if isinstance(e.stdout, bytes) else (e.stdout or "")
    res = [json.loads(l) for l in out.splitlines() if l.startswith("{") and '"type":"result"' in l]
    r = res[-1] if res else {}
    reply = r.get("result", "") or ""
    truth = subprocess.run(task["key"], shell=True, cwd=exam, capture_output=True, text=True).stdout.strip()
    last = [l for l in reply.strip().splitlines() if l.strip()][-1:] or [""]
    got = re.findall(r"\d+", last[0])
    mu = r.get("modelUsage", {})
    row = {"arm": arm, "rep": rep, "task": task["id"], "cost": r.get("total_cost_usd"), "turns": r.get("num_turns"), "subtype": r.get("subtype", "timeout"),
           "wall": round(time.time() - t), "modelUsage": mu, "truth": truth, "got": got[-1] if got else None,
           "right": bool(got) and got[-1] == truth, "reply": reply}
    with open(HERE / "results.jsonl", "a") as f: f.write(json.dumps(row) + "\n")
    print(arm, rep, task["id"], row["cost"], row["got"], truth, row["right"], flush=True)

if __name__ == "__main__":
    exam, arm, rep = sys.argv[1], sys.argv[2], int(sys.argv[3])
    for task in json.loads((HERE / "tasks.json").read_text()):
        if len(sys.argv) < 5 or task["id"] == sys.argv[4]: run(exam, arm, rep, task)
