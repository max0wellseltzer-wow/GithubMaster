---
name: pen-run
description: Wrap one command under the writer pen - claim gated on its exit code, run it with no shell and a timeout, release with the claim id in a finally block (also on failure, Ctrl-C and timeout), and print a receipt; refuses and names the holder when a peer has the pen and never forces. Use this whenever Max or a session needs to run one writing command under the pen. Pairs with writer-pen and skills-land.
---

# pen-run

Mined from Max's pen rule (writer-pen skill and the pen-claim-gate memory): run `python -m tv_core.writer claim LABEL` as its own step, gate on its exit code, never chain a claim to writes with `;`, and always release with the claim id. The scar behind it is `shared/writer.chain.jsonl` seq 317 (2026-10-13), where a pen was force-released under a live holder. This tool turns the rule into one call that cannot forget the release.

## The tool (ships with this skill)

`pen_run.py` - pure stdlib.

```
python pen_run.py --label "max-a1 rebuild pages" [--timeout 600] [--cwd DIR] -- python -m tv_screener.pages
python pen_run.py --pen-cmd "python fake_pen.py" --pen-cwd TMP --label x -- python -c "print(1)"
python pen_run.py --selftest
```

- What it does:
  1. Claims the pen. If the claim exits non-zero, it exits 3 and prints the holder from `status`. Nothing runs.
  2. Runs the command with `shell=False` and the timeout.
  3. Releases with the claim id in `finally`, so it also releases on failure, timeout (exit 124), Ctrl-C (exit 130) and a missing binary (exit 127).
  4. Prints a receipt with the command, exit code, seconds, claim id and whether it released.
- If the claim prints no claim id, it exits 4 and runs nothing, so a pen claimed that way has to be released by hand.
- The pen CLI comes from `--pen-cmd` (default `python -m tv_core.writer`), run in `--pen-cwd` (default `$AUTOTRADE_ROOT`, else the Autotrade folder at the home drive's root).
- **It never sends `--force`.** An assert guards the pen call, and the selftest checks the fake pen's whole call log.
- Library use, as skills-land does it: `pen_run.claim(label, pen_cmd, pen_cwd)` / `pen_run.release(cid, ...)` / `pen_run.pen_run(cmd, label, ...)`. `write_fake_pen(dir)` writes the JSON-file fake pen that tests use.

## Uses and limits

- One command per claim. For a multi-step landing, use skills-land or land-a-change, which claim once around the whole sequence.
- The build was tested only against the fake pen in a temp dir. The real pen was never claimed.
- A refusal is the answer, not an obstacle. Ask the holder on #41 (writer-pen). pen-run will not wait, retry or force.
- If the release itself fails (the pen changed hands, or the CLI broke), the receipt says `RELEASE FAILED` with the claim id so you can release by hand.
