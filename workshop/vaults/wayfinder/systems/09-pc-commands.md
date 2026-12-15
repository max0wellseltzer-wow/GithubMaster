type: task
status: closed 2026-12-15
blocked-by: none

## Question

Build the PC command builder (code only): steps in, single-line PowerShell blocks out, each checking its folder first

Evidence: 34 cards gave Max PC commands; several broke (Unix cp in cmd, run from C:\Users\Max, multi-line pastes
cut: 2026-11-25_Kj9uxzQi.md, 2026-11-19_UiupVGde.md). Answer: `pc <folder> <step>...` prints one PowerShell line per
step, each starting `Set-Location <folder>; if (-not (Test-Path .git)) { throw 'wrong folder' };`. No model. Look
first: loadout/kits/guide/ (guide.steps) so it is not a second steps-writer.

## Resolution

Built `guide.pc` (loadout/kits/guide/guide/guide.pc/: `guide_pc.py` + `install.py`), in the `systems` stack. Code,
no model. guide.steps only injects a rule ("answer as numbered steps"); it writes no commands, so guide.pc sits beside
it in the same kit as the thing that writes the PC lines, not a second steps rule.

    python .claude/hooks/guide_pc.py C:\GithubMaster "git checkout master && git pull" "rm -rf 'old stuff'"
    Set-Location -LiteralPath 'C:\GithubMaster' -ErrorAction Stop; if (-not (Test-Path .git)) { throw 'wrong folder' }; git checkout master; if (-not $?) { throw 'stopped: the command before failed' }; git pull
    Set-Location -LiteralPath 'C:\GithubMaster' -ErrorAction Stop; if (-not (Test-Path .git)) { throw 'wrong folder' }; 'old stuff' | Where-Object { Test-Path -LiteralPath $_ } | ForEach-Object { Remove-Item -LiteralPath $_ -Recurse -Force }

One line per step. The breaks seen, each in its selftest:
- Unix forms in PowerShell 5: cp/mv/rm [-rf]/mkdir -p/touch/cat/export/which/python3//dev/null/`| grep`/`| head`/`| tail`
  translated; sed/awk/xargs/chmod/ln/source/sudo/heredocs/$( ) refused with the reason.
- `&&`/`||`: `a; if (-not $?) { throw ... }; b` and `a; if (-not $?) { b }`; inside quotes they stay text.
- Run from C:\Users\Max: every line goes to the folder and throws 'wrong folder' without .git. A home, a drive root or a
  relative folder is refused before anything is printed (exit 2, stdout empty).
- Multi-line pastes cut: every command is one line; a pasted block (`-` reads stdin) is split into steps, lines
  ending in \ ` ^ joined, blanks and # comments dropped.
- Spaces and quotes: folder and every translated path single-quoted, ' doubled; C:/x/ becomes C:\x.
- One change from the ticket's prefix: `Set-Location -LiteralPath '<folder>' -ErrorAction Stop;` so a mistyped folder
  stops the line rather than running Test-Path in the old folder (which may itself be another repo).

Proof:

    python -B loadout/kits/guide/guide/guide.pc/install.py --selftest      -> guide.pc OK
    python -B loadout/kits/guide/guide/guide.pc/guide_pc.py --selftest     -> GUIDE PC OK
    python -B workshop/bench/benchGHM.py --stack kits/guide/guide/guide.pc kits/limit/breath/breath.ship  -> STACK OK

Open: not run on a real PowerShell 5 (none in the cloud); no bench row of tokens saved yet (wave 5).
