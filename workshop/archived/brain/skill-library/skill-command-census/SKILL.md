---
name: skill-command-census
description: Counts soup-born skills by whether any numbered step carries a runnable command, a PowerShell-only command, or no command, so the share the harvester can never test is known. Use this whenever the soup's keep count is quoted as capability.
---

# skill-command-census

1. Run `python3 -I -c "import glob,re;R=re.compile(r'ConvertFrom-Json|Select-String|Get-Content');n=dict(run=0,ps=0,none=0)
for f in glob.glob('skill-library/*/SKILL.md'):
  t=open(f,encoding='utf-8',errors='replace').read()
  if 'Born from:' not in t: continue
  cs=[m for l in t.splitlines() if re.match(r'\\d+\\. ',l) for m in re.findall(r'\x60([^\x60]+)\x60',l) if ' ' in m]
  n['none' if not cs else 'ps' if all(R.search(c) for c in cs) else 'run']+=1
print(n)"`.
2. A zero in none and ps means every soup-born skill can be harvested here; the count still says nothing about what the commands prove.
3. Report the three counts and name five skills from the none bucket whose steps could gain one command. Edit nothing.

Born from: birth-by-use. Lens: Darwin's golden rule. Parents: jsonl-rows-without-clock, stated-vs-revealed.

Status: Method judged by a living Claude (session_012R3CnbBysR87cJLVKjk7Xs (living Claude, cloud), 2026-11-05; useful 3, fascinating 2; Max spot-checks a sample). Its commands ran, status PASS. Not yet shown to help on a real task.
