# Fact-check: workshop/research/2026-11-30_cpp-floor/README.md

The note names no outside sources: no URLs, docs or logs. The only sources it points to are its own two files, `ghm_guard.cpp` and `compare.py` (README.md:10-11), and an unlogged run of `compare.py`. I checked each claim against those files and the three Python guards they port. I can't run commands, so every measured number is NOT CHECKED. The note doesn't save any run output I could read instead.

## Claims about the code

| # | Claim (README line) | Source named | Verdict | What the source says |
|---|---|---|---|---|
| 1 | `ghm_guard.cpp` holds mainpush.refuse, envdump.refuse and bigwrite.cap in one program (:10) | ghm_guard.cpp | SUPPORTED | "three of ghm-guard's PreToolUse guards (mainpush.refuse, envdump.refuse, bigwrite.cap) in one // native program" (ghm_guard.cpp:1-2). The dispatch is at ghm_guard.cpp:311-313. |
| 2 | C++17, standard library only, one file (:10) | ghm_guard.cpp | SUPPORTED | "C++17, standard // library only, one file." (ghm_guard.cpp:2-3). The includes are all standard headers (ghm_guard.cpp:12-19). |
| 3 | It has its own JSON reader (:10) | ghm_guard.cpp | SUPPORTED | "// ---- the smallest JSON reader that reads a hook event" (ghm_guard.cpp:21). `struct Reader` is at ghm_guard.cpp:35-119. |
| 4 | `compare.py` builds it, runs it and the three Python guards on the same events, then times both (:11) | compare.py | SUPPORTED, with a gap | It builds at compare.py:27-33, compares answers at compare.py:74-78 and times both at compare.py:81-87. **Gap:** timing only uses events shorter than 10,000 characters (`if len(json.dumps(ev)) < 10_000`, compare.py:81). That drops the two 1,000,001-byte Write events (compare.py:47-48), so the timing covers 33 events, not 35. |
| 5 | The event set has 35 events (:11, :19) | compare.py | SUPPORTED (I counted by hand) | compare.py:40-46 lists 29 Bash commands and compare.py:47-49 lists 6 Write events, for 35 in total. |
| 6 | Needs g++ or clang++ (:13) | compare.py | SUPPORTED | `cxx = shutil.which("g++") or shutil.which("clang++")` / `sys.exit("no g++ or clang++ on PATH")` (compare.py:29-31) |
| 7 | Python is timed "as the plugin runs it" (:17) | compare.py / the guards | PARTLY SUPPORTED | compare.py starts one `python -S -B` process per guard whose matcher fits (compare.py:5, :56), the same command the guards' docstrings give: "PreToolUse hook (Bash): python -S -B .claude/hooks/mainpush_refuse.py" (mainpush_refuse.py:3). **But** `python_answer` stops at the first guard that answers (compare.py:58-59) and runs guards "one after another" (compare.py:87), not all at once. I did not check how the plugin actually launches hooks (its `run.sh` or hooks config). I also could not find the plugin's files: `plugins/ghm-guard/hooks/hooks.json` does not exist. |

## Claims from the run (not logged)

| # | Claim (README line) | Source named | Verdict |
|---|---|---|---|
| 8 | 35 of 35 match, 0 mismatches, 18 denied (:19) | a compare.py run | NOT CHECKED. No output was saved and I can't run it. compare.py would print this as `"{n} events, {denied} denied, {bad} mismatches"` (compare.py:80). |
| 9 | Python takes 85-91 ms an event, C++ 3.5-4.2 ms (:20) | a compare.py run | NOT CHECKED, same reason. |
| 10 | Most of the C++ time is `git`, run by mainpush (:20) | none | NOT CHECKED. The code does start `git` through `popen` in mainpush (ghm_guard.cpp:217, :239). bigwrite also calls `top_of`, which runs git (ghm_guard.cpp:295). Nothing measured shows how the time splits. |
| 11 | g++ and clang++ with `-Wall -Wextra` give no warning and a 215 KB binary (:21) | none | NOT CHECKED. compare.py builds with `-O2 -std=c++17` and no warning flags (compare.py:32), so it does not reproduce this claim. |
| 12 | A MinGW `-static` cross-compile gives no warning and a 2.6 MB `.exe`, not run (:22) | none | NOT CHECKED. The code does have `_WIN32` branches (ghm_guard.cpp:183-195, :200-206), and the header names MinGW (ghm_guard.cpp:5), but no build record exists. |
| 13 | macOS and ARM were not tried (:23) | none | NOT CHECKED. It is a statement of what was not done. |

## Claims drawn from the results

| # | Claim (README line) | Source named | Verdict |
|---|---|---|---|
| 14 | The program's answer is "the same text as Python's" (:25) | compare.py / ghm_guard.cpp | PARTLY SUPPORTED. compare.py checks that the parsed JSON is equal, not that the text is byte-for-byte equal: `if json.loads(py or "{}") != json.loads(cc or "{}")` (compare.py:76). The deny strings and their shape do match: compare ghm_guard.cpp:133-134, :252, :282-283 and :299-300 with hookkit.py:138-140, mainpush_refuse.py:60, envdump_refuse.py:56-57 and bigwrite_cap.py:39-40. |
| 15 | About 22 times faster (:29) | derived from #9 | NOT CHECKED, because the numbers in #9 are not checked. The arithmetic itself holds: about 88 / 4 ≈ 22. Also, this compares guards run one after another (compare.py:87), while :30-31 says hooks run at once. |
| 16 | The gain is about 0.08 s per tool call (:30) | derived from #9 | NOT CHECKED. It is consistent with 85-91 ms minus about 4 ms. |
| 17 | Claude Code runs a tool call's hooks at once (:30-31) | none | NOT CHECKED. No source is named and nothing in the repo I read says this. |
| 18 | Unsigned binaries warn on Windows (SmartScreen) and macOS (Gatekeeper) (:33) | none | NOT CHECKED. No source is named. |
| 19 | ghm-guard has 12 hot PreToolUse guards (:39) | none | NOT CHECKED. I could not find the plugin's hook list (see #7). |
| 20 | Asked by Max, with the quoted words (:3) | none | NOT CHECKED. There is no record to check it against. |

## Rule differences between the C++ and Python guards
The 35 events may not hit these, but they could cause mismatches on other input:
- **Byte count in bigwrite:** Python counts UTF-8 bytes with `"replace"` (bigwrite_cap.py:35). C++ counts the raw bytes of the string (ghm_guard.cpp:292). These should agree on valid UTF-8.
- **Exempt paths in bigwrite:** Python resolves the path and compares its first folder name (bigwrite_cap.py:25-28). C++ compares the text prefix `top + "/scratch/"` or `"/data/"` (ghm_guard.cpp:297-298), with no resolving, so `..` and symlinks are handled differently.
- **Windows backslashes in mainpush:** Python turns backslashes into `/` on Windows before splitting (mainpush_refuse.py:49-50). C++ does not (ghm_guard.cpp:224-226).

All the code-structure claims check out against the files. None of the measured numbers (match count, timings, binary sizes) or the claims about Claude Code and OS signing are backed by any source the note names or that I could reach.
