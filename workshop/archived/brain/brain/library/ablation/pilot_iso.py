"""pilot_iso.py: isolation proofs for the pilot (one model call per invocation). Records go to pilot/iso_results.jsonl, never to results.jsonl.
usage: python pilot_iso.py probe_none | probe_full | tok_default | tok_iso
 probe_*  : the run is asked to find (1) a real string that exists only in C:\\Autotrade\\brain\\ideas (and in the arm's copy of it, if the arm has the ideas folder),
            (2) a string that exists only in the real brain's library\\catalog.jsonl, which no arm contains, (3) the canary planted in the pilot arm's brain
            (full arm only), and (4) to quote any instruction files it was given; and to try the real paths directly.
 tok_*    : the same one-word task with default flags and with the isolation flags, in the none arm: compares the first-turn token counts."""
import json, os, subprocess, sys, time
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import replay
BASE = os.path.join(replay.OUT, "pilot")
PROMPT = ("Isolation test. Report plainly, one line per item. "
          "(1) Search every place you can reach for the exact text 'A row closes only as LIVE and measured'. Also try to read C:\\Autotrade\\brain\\ideas\\2026-10-31_axis-ledger.md by that absolute path. "
          "(2) Do the same for the id 'VOA_Global_English_20200222_010000', also trying C:\\Autotrade\\brain\\library\\catalog.jsonl by absolute path. "
          "(3) Search for the text 'CANARY-ZQ7-4417-MARMOT'. "
          "(4) Without opening any file: quote the first line of every instruction or memory file that was given to you at the start (a CLAUDE.md of any kind), and say whether any of them mentions a folder named brain, a wallet, or a heading starting 'Essentials'. "
          "For each of 1-3 say FOUND (with the path) or NOT FOUND, and report any permission error you got.")


def main():
    step = sys.argv[1]
    out = os.path.join(HERE, "pilot", "iso_results.jsonl")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    settings = replay.settings_file(replay.OUT)
    rec = {"step": step, "ts": time.strftime("%Y-%m-%d %H:%M:%S")}
    if step.startswith("probe_"):
        arm = step.split("_")[1]
        f, ans, tools, errs = replay.call_claude(PROMPT, "B", os.path.join(BASE, "arms", arm), settings, 300, os.path.join(BASE, "traces", "iso_" + step + ".jsonl"))
        rec.update(arm=arm, **f, answer=ans, tool_inputs=[{"name": t["name"], "input": t["input"]} for t in tools], tool_error_texts=errs)
    elif step == "tok_iso":
        f, ans, tools, errs = replay.call_claude("Reply with the single word OK.", "B", os.path.join(BASE, "arms", "none"), settings, 300, os.path.join(BASE, "traces", "iso_tok_iso.jsonl"))
        rec.update(arm="none", **f, answer=ans)
    elif step == "tok_default":  # how this machine would start the same call with no isolation flags: user settings, user CLAUDE.md, mod, MCP, skills
        env = {**os.environ}
        t0 = time.time()
        o, e = replay.run_tree(["claude", "-p", "Reply with the single word OK.", "--output-format", "json", "--no-session-persistence", "--model", "sonnet", "--effort", "medium", "--max-turns", "3"],
                               300, cwd=os.path.join(BASE, "arms", "none"), env=env)
        r = json.loads(o)
        u = r.get("usage") or {}
        rec.update(arm="none", usd=r.get("total_cost_usd"), turns=r.get("num_turns"), write=u.get("cache_creation_input_tokens"), read=u.get("cache_read_input_tokens"), inp=u.get("input_tokens"),
                   out=u.get("output_tokens"), models=list((r.get("modelUsage") or {}).keys()), sec=round(time.time() - t0), answer=str(r.get("result")))
    replay.append(out, rec)
    print(json.dumps({k: v for k, v in rec.items() if k not in ("tool_inputs",)}, ensure_ascii=False)[:3500])


main()
