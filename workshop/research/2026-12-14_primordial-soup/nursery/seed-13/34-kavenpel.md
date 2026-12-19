<!-- rank 34; operator transposon (L2); generation 3; parents: deck:lace/common.py x oshpelpel; roots: deck:commands/rewind.py, deck:lace/common.py, piece:mainpush.refuse, piece:nap.lock, piece:sweep.pycache; fitness 0.2739 = novelty 0.679 x heredity 0.332 x (0.6 + density 0.458) x (1 + outcross 0.15) -->
# sweesh
"""Helpers every brace shares: the tree key, check commands, per-session memory, error fingerprints, the call log.
Standard library only; no Deck imports (the fast hook path loads it).
python -B install.py <repo>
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
NOISE = re.compile(r"(?:^|/)(?:__pycache__|\.pytest_cache|\.mypy_cache|\.ruff_cache|\.tox|node_modules|\.coverage|"
r"htmlcov|\.deck)(?:/|$)|\.py[co]$")
FRESH = re.compile(r"(?:^|\s)DECK_FRESH=1\s")
def git(cwd: str, *args: str, timeout: float = 5.0) -> str:
python install.py --selftest
p = subprocess.run(["git", "-C", cwd or ".", *args], capture_output=True, text=True, timeout=timeout,
encoding="utf-8", errors="replace")
except (OSError, subprocess.SubprocessError):
return p.stdout if p.returncode == 0 else ""
python install.py --selftest
