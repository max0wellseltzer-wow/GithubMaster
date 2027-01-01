---
type: facts
date: 2026-12-26T06:41:20Z
generated: { by: claude-code, at: 2026-12-26T06:41:20Z }
verified:
sources:
  - read again 2026-12-31 on master 5de1d3db: the proof holds, and the files below are stamped as they are there
  - checked 2026-12-26: guard.py --selftest (its main-folder cases), rent() in switchboard.py, unwire() in ghmGHM.py, physiotherapistGHM.py
  - git grep -w as_run in loadout, .claude and workshop/bench finds no file
stale_after: 
replaces: memory/facts/2026/2026-12-18_1858_layout-guard-refuses-shell-writes-to-the-main-folder-rent-co.md
files: loadout/guards/layout/guard.py@4cbb060b loadout/ghmGHM.py@759b72f8 loadout/physiotherapistGHM.py@71a27cf9
proof: python -S -B -c "g = open('loadout/guards/layout/guard.py', encoding='utf-8').read(); d = open('loadout/doctorGHM.py', encoding='utf-8').read(); assert 'def main_refusal(' in g, 'guard.py has no main_refusal'; assert 'as_run' not in d, 'doctorGHM.py names as_run again'; print('guard.py has main_refusal; doctorGHM.py has no as_run')"
half: 7d
---
# Layout guard refuses shell writes to the main folder; rent counts only hook content

(1) main_refusal() in loadout/guards/layout/guard.py answers for the editing tools and for a shell command alike: a redirect or a Python heredoc onto a tracked path of GithubMaster's main folder is refused, also when a worktree's session reaches back into the main folder by an absolute path or ../. Git commands, scratch/ and a worktree under .claude/worktrees/ stay free. Edit in a worktree, commit there, then merge in the main folder. (2) A hook's stdout in a transcript never reaches the model's context; its content field does, and so does a refusal's blockingError text. `switchboard.py rent` counts those two (usage deltas, 2026-12-18). (3) A selftest that builds a shell command from a temp path must shlex.quote it: the bench runs each selftest in a temp folder with a space in its name. (4) `ghm uninstall` in a workspace with a switchboard is mended (8801ecee, 2026-12-26): off_the_board() in loadout/ghmGHM.py puts the board's hooks back as plain ones first, then unwire() takes the piece's out. Two lines of the 2026-12-18 note no longer hold: doctorGHM.as_run was taken out (ask hookkit.hooks_in_force(top) for the hooks as they run), and loadout/physiotherapistGHM.py examines each slot and each start-list line alone, not the board as one command.
