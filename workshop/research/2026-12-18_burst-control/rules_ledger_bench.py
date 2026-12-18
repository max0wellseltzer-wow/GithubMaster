"""rules_ledger_bench: the cut rules-ledger brace (19a5431a^), as it was and with a proposed @when, through
guide_brace.reply on real typed prompts (prompt_replay.prompts). Each prompt the brace wins is printed for judging.
Reads only; the braces live in a temp folder, never in .claude/braces.

    python rules_ledger_bench.py <transcript.jsonl> [...]
"""
import sys, tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path[:0] = [str(HERE), str(ROOT / ".claude" / "hooks")]
import guide_brace, prompt_replay  # noqa: E402

BODY = ("@do copy each rule and each asked part word for word to $TMPDIR/RULES.md (outside the repo) > number them > "
        "before each part and after any compaction read RULES.md, not memory\n"
        "@check every part named which rules bite it? a rule quoted, not paraphrased?\n"
        "@stop when every part is done and RULES.md has no rule left unchecked on the files\n")
WHEN = {"now": "house rules hold every change later session conventions constraints",
        "proposed": "rules conventions constraints constitution contract guidelines invariants"}


def run(when, ps):
    top = Path(tempfile.mkdtemp())
    (top / ".git").mkdir()
    b = top / ".claude" / "braces"
    b.mkdir(parents=True)
    for f in (ROOT / ".claude" / "braces").glob("*.brace"):
        (b / f.name).write_text(f.read_text(encoding="utf-8"), encoding="utf-8")
    (b / "rules-ledger.brace").write_text(f"#BRACE 1\n@when {when}\n{BODY}", encoding="utf-8")
    fires = []
    for t in ps:
        r = guide_brace.reply({"hook_event_name": "UserPromptSubmit", "cwd": str(top), "prompt": t})
        ctx = ((r or {}).get("hookSpecificOutput") or {}).get("additionalContext", "")
        if ctx.startswith("[guide.brace rules-ledger]"):
            fires.append((t, len(ctx.encode())))
    return fires


ps = prompt_replay.prompts(sys.argv[1:])
print(len(ps), "prompts")
for k, w in WHEN.items():
    f = run(w, ps)
    print(f"== {k}: {len(f)} fires, {sum(n for _, n in f)} bytes")
    for t, n in f:
        print("   ", n, repr(guide_brace.kit.own_words(t)[:160]))
