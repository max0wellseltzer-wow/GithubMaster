---
type: facts
date: 2026-12-26T07:47:46Z
generated: { by: claude-code, at: 2026-12-26T07:47:46Z }
verified:
sources:
  - read again 2026-12-31 on master 5de1d3db: the proof holds, and the files below are stamped as they are there
  - checked 2026-12-26: each reader named here was read for hooks_in_force or switchboard.json
  - the hook lines of .claude/settings.json: 9 run switchboard.py, 1 runs idle_handoff.py --wait
stale_after: 
replaces: memory/facts/2026/2026-12-18_1908_ask-hookkit-hooks-in-force-top-which-hooks-run-edit-ghm-only.md
files: loadout/kits/hookkit.py@f0463a32
proof: python -S -B -c "import json; h = json.load(open('.claude/settings.json', encoding='utf-8'))['hooks']; c = [x['command'] for e in h.values() for g in e for x in g['hooks']]; odd = [x for x in c if 'switchboard.py' not in x and 'idle_handoff.py' not in x]; assert c and not odd, odd; assert 'def hooks_in_force(' in open('loadout/kits/hookkit.py', encoding='utf-8').read(), 'hookkit.py has no hooks_in_force'; print(len(c), 'hook lines in settings.json, all switchboard.py or idle_handoff.py; hookkit.py has hooks_in_force')"
half: 7d
---
# Ask hookkit.hooks_in_force(top) which hooks run

Hooks are listed in four places: .claude/settings.json, .claude/settings.local.json, the slots of .claude/switchboard.json and the lines of .claude/startpack.txt. hooks_in_force(top) in loadout/kits/hookkit.py reads all four. Never read settings.json alone to ask whether a hook is wired: GithubMaster's own holds only switchboard.py lines and idle_handoff.py --wait. Still reading the settings files alone on 2026-12-26: bypass_probe.py --hooks (skill deny-bypass-audit) and the uninstall notice of skill-maestro's maestro.py. No longer settings-only, though the 2026-12-18 note listed them: settings_merge.start_hook mends the tool's path in a slot or a start-list line, rewire takes the slot an older install left on another matcher out of switchboard.json, rule_guard skips an event a slot holds, and hook_preflight, subagent_start and ghm_strings ask hooks_in_force. The layout guard refuses an Edit, and a shell write, in GithubMaster's main folder: work in .claude/worktrees/<name>, commit there, then merge in the main folder.
