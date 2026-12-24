<!-- rank 39; operator epigenetic (L2); generation 1; parents: deck:lace/common.py x preset:t20-list-receipt-cage; roots: deck:lace/common.py, preset:t20-list-receipt-cage; fitness 0.2641 = novelty 0.576 x heredity 0.384 x (0.6 + density 0.437) x (1 + outcross 0.15) -->
# receceipt
## expressed when
PRESET t20-list-receipt-cage (ticket 20 arm on t20-pc plus skills.lang)
1. Locate with cards: `fractal.py find`, then `open` one card down. Read by line range, never a whole big file.
2. Fewer turns: batch independent reads and commands into one message. Every turn re-reads the whole prefix.
3. Wide reading goes to a subagent (haiku) that returns a card, not the files. Library docs through context7.

## genome (unchanged)
"""Helpers every brace shares: the tree key, check commands, per-session memory, error fingerprints, the call log.
Standard library only; no Deck imports (the fast hook path loads it).
# A "check": a command whose result depends only on the files of the tree (tests, linters, type checkers, builds).
r"py(?:thon[\d.]*)?(?:\.exe)?\s+(?:-[A-Za-z]+\s+)*-m\s+(?:pytest|unittest|mypy|ruff|flake8|pyflakes|compileall)"
r"|pytest|py\.test|mypy|ruff\s+check|flake8|pyflakes|tox|nox"
r"|py(?:thon[\d.]*)?(?:\.exe)?\s+(?:-[A-Za-z]+\s+)*\S*(?:test|check|lint|selftest|checkup|surface)\w*\.py"
r"|npm\s+(?:run\s+)?(?:test|lint|typecheck|build)|npx\s+(?:jest|vitest|tsc|eslint)|jest|vitest|tsc|eslint"
r"|cargo\s+(?:test|check|clippy|build)|go\s+(?:test|vet|build)|make\s+(?:test|check|lint)"
r"|deck\s+run\s+[\w.-]*(?:test|check|lint|gate)[\w.-]*"
r")(?=$|[\s;&|)])", re.I)
WRITES = re.compile(r"(?:^|[^\d&>])>{1,2}\s*(?!&)(?!/dev/null)\S|\btee\b|\brm\s|\bmv\s|\bcp\s|\bsed\s+-i|\bgit\s+(?:commit|push|"
r"reset|checkout|merge|rebase|stash|apply|tag)\b|--fix\b|--write\b|-w\b|\bformat\b|--update", re.I)
CHAIN = re.compile(r";|&&|\|\||`|\$\(|\n")
PIPE_OK = re.compile(r"^\s*(?:head|tail|grep|egrep|cat|wc|sort|uniq|cut|tr|sed(?!\s+-i)|awk|less|more)\b")
