type: result (ticket 29: a mutation gate that measures selftests, and a Windows-trap lint)
status: built and measured; not committed to the checks list (Max decides)
files: `workshop/bench/mutantsGHM.py`, `workshop/bench/wintrapsGHM.py`

# 29-selftests-that-can-fail: do the selftests fail when the code is wrong?

**GOAL ANCHOR:** "Cut a long multi-session project's billed tokens by more than 50% against bare, with answers still
right, proven 5 v 5."

## What was asked, and what exists
- Searched first: `loadout/`, `workshop/bench/` and `loadout/starts/project/project.base/skeleton/tests/plants.py`
  (a hand-written list of plants for a new project; not a gate, not AST). No mutation tool existed, so a new one was
  built: `workshop/bench/mutantsGHM.py`. `tests`, `lift`, `bisect` and the bench were read; nothing there plants code.
- Ticket 19's correction stands: three readers' planted bugs were missed by the pieces' own selftests (14 of 16,
  28 of 44, 20 of 53). This run measures that across every piece with a selftest.

## 1. The mutation gate (`workshop/bench/mutantsGHM.py`)
- Usage: `python -B workshop/bench/mutantsGHM.py <piece folder, file, or name>` (`--sample N --seed S`, `N=0` tries all);
  `--all` runs every piece with a selftest into one table (`--budget`, `--jobs`, `--json`); `--selftest` runs its own check.
- Plants (ast finds each site; text changed at its position): `cmp` (`<`/`<=`, `>`/`>=`, `==`/`!=`), `not` dropped,
  `num` (int or float literal +1), `andor`, `retnone`, `cond` (if/elif/while/ternary test forced True and False), `stmt`
  (simple statement replaced by `pass`). Skipped: docstrings, the `if __name__` block, any function named `selftest`,
  annotations, f-strings. A mutant that does not compile is dropped and another drawn (none were dropped in the run).
- Runs each piece's selftest files as `python -B <file> --selftest` in a copy of all of `loadout/` (about 4 MB). Why
  the whole folder and not the piece alone: pieces read files beside them (`stacks/`, `presets/`); a piece-only copy
  failed that way while testing (`applyGHM.py` needs `stacks/`). Only the piece's own `.py` files are planted.
- Its own selftest: a made-up piece, `good()` checked on every branch, `loose()` never called. Pass means every
  mutant of `good()` is caught, every mutant of `loose()` survives, no mutant lands in `selftest()`, all seven kinds
  are planted, the file is unchanged afterwards, and a seed gives the same draw.
- Broken three ways in scratch copies outside the repo (`scratchpad/brk`), each run exits non-zero:
  1. the `selftest` skip removed (mutants land in `selftest()`): FAIL, reported;
  2. verdicts forced to pass (nothing caught): FAIL, reported;
  3. caught inverted: FAIL, reported.
  Note: break 2 of the scratch run ended in a Python traceback rather than a clean FAIL line; still exit 1.
- Bugs found while measuring, and fixed before the run: a method call (`p.read_text`) was not matched by name; a
  top-level tool's copy path was wrong (`applyGHM.py/applyGHM.py`); a piece-only copy missed data files. A function
  name (`run_all`) was shared with `check_gate.py`, so it was renamed (the dupes check found it).

### Run
- Command: `python -B workshop/bench/mutantsGHM.py --all --sample 25 --seed 1 --budget 1500 --jobs 4`
- 108 pieces scored; 9 not measured (below). 2589 mutants tried, 1660 caught, **64% pooled**. 9 selftest timeouts were
  counted as caught. 0 mutants dropped as not compiling. 0 pieces cut by the 1500 s budget (the run took 11 min 39 s).
- Selftests over 60 s: none (the slowest baseline ran in under 5 s; `lift.changed` was 5.0 s in the timing pass).

### Table: every piece (sample 25, seed 1)
Share = caught / tried. "Survivors" = mutants the selftest still passed. A survivor is a candidate hole, not a
verdict: an equivalent mutant (same behaviour) looks the same as a missed bug, and only a person can judge which.

| piece | tried | caught | share | survivors |
|---|---:|---:|---:|---:|
| applyGHM.py | 25 | 16 | 64% | 9 |
| blessGHM.py | 25 | 15 | 60% | 10 |
| checks/dupes/dupes.clones | 25 | 19 | 76% | 6 |
| checks/dupes/dupes.hooks | 25 | 16 | 64% | 9 |
| checks/gate/gate.base | 25 | 5 | 20% | 20 |
| checks/rebuild/rebuild.island | 25 | 17 | 68% | 8 |
| checks/rebuild/rebuild.judge | 25 | 17 | 68% | 8 |
| doctorGHM.py | 25 | 9 | 36% | 16 |
| guards/breaker/breaker.trip | 25 | 16 | 64% | 9 |
| guards/dupes/dupes.graph | 25 | 12 | 48% | 13 |
| guards/herdr/herdr.verbs | 25 | 17 | 68% | 8 |
| guards/loop/loop.cycle | 25 | 20 | 80% | 5 |
| guards/rebuild/rebuild.notice | 25 | 11 | 44% | 14 |
| kits/find/fractal/fractal.base | 25 | 12 | 48% | 13 |
| kits/find/fractal/fractal.herdr | 25 | 8 | 32% | 17 |
| kits/find/fractal/fractal.obsidian | 25 | 14 | 56% | 11 |
| kits/find/fractal/fractal.rules | 25 | 10 | 40% | 15 |
| kits/find/graphify/graphify.base | 25 | 12 | 48% | 13 |
| kits/find/graphify/graphify.base+map | 25 | 9 | 36% | 16 |
| kits/find/graphify/graphify.cloud | 25 | 8 | 32% | 17 |
| kits/find/graphify/graphify.nomcp | 22 | 16 | 73% | 6 |
| kits/find/index/index.bloom | 25 | 19 | 76% | 6 |
| kits/find/index/index.chunk | 25 | 13 | 52% | 12 |
| kits/find/index/index.cold | 25 | 9 | 36% | 16 |
| kits/find/index/index.count | 25 | 14 | 56% | 11 |
| kits/find/index/index.defs | 25 | 17 | 68% | 8 |
| kits/find/index/index.trigram | 25 | 20 | 80% | 5 |
| kits/find/reads/reads.fence | 7 | 6 | 86% | 1 |
| kits/find/reads/reads.once | 25 | 14 | 56% | 11 |
| kits/find/reads/reads.outline | 25 | 15 | 60% | 10 |
| kits/find/reads/reads.search | 25 | 17 | 68% | 8 |
| kits/find/recall/recall.absent | 25 | 20 | 80% | 5 |
| kits/find/recall/recall.ledger | 25 | 20 | 80% | 5 |
| kits/find/route/route.allowance | 25 | 21 | 84% | 4 |
| kits/limit/budget/budget.bill | 25 | 14 | 56% | 11 |
| kits/limit/budget/budget.cap | 25 | 20 | 80% | 5 |
| kits/limit/budget/budget.count | 25 | 21 | 84% | 4 |
| kits/limit/budget/budget.fresh | 25 | 17 | 68% | 8 |
| kits/limit/budget/budget.lean | 24 | 18 | 75% | 6 |
| kits/limit/budget/budget.meter | 25 | 20 | 80% | 5 |
| kits/limit/budget/budget.price | 25 | 18 | 72% | 7 |
| kits/limit/budget/budget.window | 25 | 16 | 64% | 9 |
| kits/limit/cache/cache.handoff | 25 | 17 | 68% | 8 |
| kits/limit/cache/cache.keep | 25 | 16 | 64% | 9 |
| kits/limit/cache/cache.lint | 25 | 18 | 72% | 7 |
| kits/limit/cache/cache.probe | 25 | 19 | 76% | 6 |
| kits/limit/goal/goal.line | 25 | 16 | 64% | 9 |
| kits/limit/plugins/plugins.on | 17 | 14 | 82% | 3 |
| kits/limit/run/run.lean | 25 | 14 | 56% | 11 |
| kits/limit/skills/skills.cap | 25 | 23 | 92% | 2 |
| kits/limit/skills/skills.harness | 25 | 23 | 92% | 2 |
| kits/limit/skills/skills.skeleton | 18 | 13 | 72% | 5 |
| kits/limit/subagents/subagents.base | 25 | 9 | 36% | 16 |
| kits/limit/subagents/subagents.lean | 15 | 14 | 93% | 1 |
| kits/limit/tools/tools.connectors | 25 | 23 | 92% | 2 |
| kits/limit/tools/tools.core | 12 | 11 | 92% | 1 |
| kits/limit/tools/tools.lean | 25 | 19 | 76% | 6 |
| kits/remember/compact/compact.base | 25 | 18 | 72% | 7 |
| kits/remember/compact/compact.drop | 25 | 17 | 68% | 8 |
| kits/remember/compact/compact.indra | 12 | 9 | 75% | 3 |
| kits/remember/compact/compact.rejected | 25 | 17 | 68% | 8 |
| kits/remember/compact/compact.seal | 25 | 22 | 88% | 3 |
| kits/remember/compact/compact.window | 15 | 11 | 73% | 4 |
| kits/remember/memory/memory.base | 25 | 7 | 28% | 18 |
| kits/remember/memory/memory.changelog | 25 | 21 | 84% | 4 |
| kits/remember/memory/memory.clock | 25 | 23 | 92% | 2 |
| kits/remember/memory/memory.decay | 25 | 17 | 68% | 8 |
| kits/remember/memory/memory.errors | 25 | 15 | 60% | 10 |
| kits/remember/memory/memory.graph | 25 | 12 | 48% | 13 |
| kits/remember/memory/memory.indra | 25 | 20 | 80% | 5 |
| kits/remember/memory/memory.recipes | 25 | 12 | 48% | 13 |
| kits/remember/memory/memory.tiers | 25 | 20 | 80% | 5 |
| kits/remember/packet/packet.delta | 25 | 22 | 88% | 3 |
| kits/remember/packet/packet.handbrief | 15 | 12 | 80% | 3 |
| kits/remember/packet/packet.receipts | 25 | 19 | 76% | 6 |
| kits/remember/packet/packet.state | 25 | 7 | 28% | 18 |
| kits/remember/savepoint/savepoint.prompt | 25 | 13 | 52% | 12 |
| kits/remember/shutdown/shutdown.stub | 25 | 14 | 56% | 11 |
| kits/shrink/caveman | 25 | 9 | 36% | 16 |
| kits/shrink/trim/trim.blob | 25 | 13 | 52% | 12 |
| kits/shrink/trim/trim.checkline | 25 | 20 | 80% | 5 |
| kits/shrink/trim/trim.diff | 25 | 13 | 52% | 12 |
| kits/shrink/trim/trim.echo | 25 | 17 | 68% | 8 |
| kits/shrink/trim/trim.install | 25 | 16 | 64% | 9 |
| kits/shrink/trim/trim.novel | 25 | 14 | 56% | 11 |
| kits/shrink/trim/trim.paths | 25 | 17 | 68% | 8 |
| kits/shrink/trim/trim.pointer | 25 | 17 | 68% | 8 |
| kits/shrink/trim/trim.predict | 25 | 18 | 72% | 7 |
| kits/shrink/trim/trim.quiet | 25 | 16 | 64% | 9 |
| kits/shrink/trim/trim.same | 25 | 13 | 52% | 12 |
| kits/shrink/trim/trim.shell | 25 | 19 | 76% | 6 |
| kits/test/bisect/bisect.gallop | 25 | 14 | 56% | 11 |
| kits/test/ledger/ledger.cite | 25 | 21 | 84% | 4 |
| kits/test/ledger/ledger.record | 25 | 24 | 96% | 1 |
| kits/test/ledger/ledger.warm | 25 | 21 | 84% | 4 |
| kits/test/lift/lift.changed | 25 | 18 | 72% | 7 |
| kits/test/lift/lift.decider | 25 | 22 | 88% | 3 |
| kits/test/stop/stop.decider | 25 | 21 | 84% | 4 |
| kits/test/tests/tests.autotest | 25 | 7 | 28% | 18 |
| kits/test/tests/tests.prefetch | 7 | 6 | 86% | 1 |
| kits/test/tests/tests.syntax | 25 | 18 | 72% | 7 |
| mergeGHM.py | 25 | 16 | 64% | 9 |
| presets | 25 | 16 | 64% | 9 |
| readyGHM.py | 25 | 9 | 36% | 16 |
| settings_merge.py | 25 | 12 | 48% | 13 |
| starts/prototype/prototype.base | 25 | 12 | 48% | 13 |
| starts/seed/seed.base | 25 | 3 | 12% | 22 |
| usageGHM.py | 25 | 13 | 52% | 12 |

### Not measured (9 pieces)
## Not measured (baseline fails in the copy, no score)

- kits/find/index/index.hash: install.py exit 1: subprocess.CalledProcessError: Command '['git', 'clone', '-q', '--depth', '1', 'file:///tmp/mutants-t1eqjemf', '/tmp/tmp
- kits/find/recall/recall.focus: install.py exit 1: FileNotFoundError: [Errno 2] No such file or directory: '/tmp/mutants-3tk2we7z/README.md'
- kits/find/recall/recall.situate: install.py exit 1: FileNotFoundError: [Errno 2] No such file or directory: '/tmp/mutants-9p2bku12/README.md'
- kits/find/recall/recall.sugram: install.py exit 1: FileNotFoundError: [Errno 2] No such file or directory: '/tmp/mutants-hqvs8i8a/README.md'
- kits/limit/skills/skills.forced: install.py exit 1: REFUSED: not in /tmp/mutants-f_f4qyt8/workshop/vaults/languages or /tmp/mutants-f_f4qyt8/workshop/vaults/rules: sutra. L
- kits/limit/skills/skills.lang: install.py exit 1: REFUSED: not in /tmp/mutants-4c0wnf9j/workshop/vaults/languages: sutra. It has: .
- kits/limit/skills/skills.shelf: install.py exit 1: ModuleNotFoundError: No module named 'benchGHM'
- kits/limit/tools/tools.unused: install.py exit 1: ModuleNotFoundError: No module named 'benchGHM'
- kits/remember/compact/compact.probe: install.py exit 1: no output

### The 15 weakest, with their survivors
## The 15 weakest, with their survivors

### starts/seed/seed.base: 3 of 25 caught (12%)

- loadout/starts/seed/seed.base/seed.py:626 cond `done.returncode != 0` -> `True`
- loadout/starts/seed/seed.base/seed.py:931 stmt `twin = package if package in have else (dupes.version_of(pac...` -> `pass`
- loadout/starts/seed/seed.base/seed.py:927 not `not` -> `(deleted)`
- loadout/starts/seed/seed.base/seed.py:937 cond `"for script in scripts" not in gate.read_text(encoding="utf-...` -> `False`
- loadout/starts/seed/seed.base/seed.py:940 stmt `print("added " + ", ".join(made) + "\nname it in README.md's...` -> `pass`
- loadout/starts/seed/seed.base/seed.py:886 stmt `parser.add_argument("--doctor", action="store_true",` -> `pass`
- loadout/starts/seed/seed.base/seed.py:930 stmt `dupes = sibling("dupes_guard", "guards/dupes/dupes.graph")` -> `pass`
- loadout/starts/seed/seed.base/seed.py:954 not `not` -> `(deleted)`
- loadout/starts/seed/seed.base/seed.py:701 stmt `print("doctor: " + str(folder))` -> `pass`
- loadout/starts/seed/seed.base/seed.py:909 andor `and` -> `or`
- loadout/starts/seed/seed.base/seed.py:735 andor `or` -> `and`
- loadout/starts/seed/seed.base/seed.py:952 stmt `parser.error("--purpose is required: one sentence saying wha...` -> `pass`
- loadout/starts/seed/seed.base/seed.py:687 stmt `sys.stdout.write(done.stdout)` -> `pass`
- loadout/starts/seed/seed.base/seed.py:909 cond `guard.is_file() and stamp.is_file() and not args.force` -> `False`
- loadout/starts/seed/seed.base/seed.py:735 andor `or` -> `and`
- loadout/starts/seed/seed.base/seed.py:964 stmt `print("first read: README.md, then docs/60-plans/ACTIVE.md")` -> `pass`
- loadout/starts/seed/seed.base/seed.py:931 cond `package in have` -> `True`
- loadout/starts/seed/seed.base/seed.py:914 stmt `parser.error("the guard has been edited since it was stamped...` -> `pass`
- loadout/starts/seed/seed.base/seed.py:920 cond `args.add` -> `True`
- loadout/starts/seed/seed.base/seed.py:719 stmt `print("  stamp        " + ("matches" if stamp == now else` -> `pass`
- loadout/starts/seed/seed.base/seed.py:885 stmt `parser.add_argument("--remote", default="", help="set origin...` -> `pass`
- loadout/starts/seed/seed.base/seed.py:732 stmt `print("  startup      " + str(load) + " of " + str(live.STAR...` -> `pass`

### checks/gate/gate.base: 5 of 25 caught (20%)

- loadout/checks/gate/gate.base/check_gate.py:135 num `0` -> `1`
- loadout/checks/gate/gate.base/check_gate.py:105 stmt `return 0` -> `pass`
- loadout/checks/gate/gate.base/check_gate.py:80 num `1` -> `2`
- loadout/checks/gate/gate.base/check_gate.py:79 stmt `return Path(named) if named else dot if dot.is_dir() else Pa...` -> `pass`
- loadout/checks/gate/gate.base/check_gate.py:79 cond `dot.is_dir()` -> `True`
- loadout/checks/gate/gate.base/install.py:75 num `0` -> `1`
- loadout/checks/gate/gate.base/install.py:39 stmt `settings_merge.check(repo, list(checks), by)` -> `pass`
- loadout/checks/gate/gate.base/check_gate.py:40 cond `path.is_file()` -> `True`
- loadout/checks/gate/gate.base/check_gate.py:97 stmt `(folder / "gate-sent-back.json").write_text(json.dumps({sess...` -> `pass`
- loadout/checks/gate/gate.base/check_gate.py:57 retnone `done.returncode == 0, "\n".join(hidden + lines[-TAIL:])` -> `None`
- loadout/checks/gate/gate.base/check_gate.py:53 stmt `done = subprocess.run(command, cwd=ROOT, shell=True, capture...` -> `pass`
- loadout/checks/gate/gate.base/check_gate.py:121 num `0` -> `1`
- loadout/checks/gate/gate.base/install.py:45 stmt `raise SystemExit(f"REFUSED: {repo} already runs its git hook...` -> `pass`
- loadout/checks/gate/gate.base/check_gate.py:118 stmt `print(json.dumps({"continue": False, "stopReason":` -> `pass`
- loadout/checks/gate/gate.base/check_gate.py:137 retnone `run_all()` -> `None`
- loadout/checks/gate/gate.base/install.py:62 cond `other.is_file() and other.suffix != ".sample" and not (hook....` -> `True`
- loadout/checks/gate/gate.base/install.py:58 cond `not gate.is_file() or gate.read_text(encoding="utf-8", error...` -> `True`
- loadout/checks/gate/gate.base/check_gate.py:69 retnone `1 if failed else 0` -> `None`
- loadout/checks/gate/gate.base/check_gate.py:136 cond `"--run" in sys.argv` -> `True`
- loadout/checks/gate/gate.base/check_gate.py:65 not `not` -> `(deleted)`

### kits/remember/memory/memory.base: 7 of 25 caught (28%)

- loadout/kits/remember/memory/memory.base/memory.py:263 stmt `one.add_argument("--body")` -> `pass`
- loadout/kits/remember/memory/memory.base/install.py:31 stmt `dest = repo / ".claude" / "hooks" / "memory.py"` -> `pass`
- loadout/kits/remember/memory/memory.base/install.py:19 cmp `==` -> `!=`
- loadout/kits/remember/memory/memory.base/memory.py:231 retnone `2` -> `None`
- loadout/kits/remember/memory/memory.base/install.py:35 stmt `have = {line.split("=")[0].strip() for line in (target.read_...` -> `pass`
- loadout/kits/remember/memory/memory.base/memory.py:99 cond `a.body is not None` -> `False`
- loadout/kits/remember/memory/memory.base/memory.py:77 not `not` -> `(deleted)`
- loadout/kits/remember/memory/memory.base/memory.py:281 cond `note["replaced"]` -> `True`
- loadout/kits/remember/memory/memory.base/memory.py:106 cond `a.type not in FREE` -> `False`
- loadout/kits/remember/memory/memory.base/memory.py:120 cond `clean` -> `False`
- loadout/kits/remember/memory/memory.base/memory.py:120 num `3` -> `4`
- loadout/kits/remember/memory/memory.base/memory.py:112 stmt `print(path.relative_to(ROOT).as_posix())` -> `pass`
- loadout/kits/remember/memory/memory.base/memory.py:108 num `1` -> `2`
- loadout/kits/remember/memory/memory.base/memory.py:275 stmt `return add(a)` -> `pass`
- loadout/kits/remember/memory/memory.base/install.py:18 stmt `HERE = Path(__file__).resolve().parent` -> `pass`
- loadout/kits/remember/memory/memory.base/memory.py:181 stmt `return 0` -> `pass`
- loadout/kits/remember/memory/memory.base/memory.py:270 stmt `two.add_argument("type", nargs="?", default="")` -> `pass`
- loadout/kits/remember/memory/memory.base/memory.py:103 cond `a.replaces` -> `False`

### kits/remember/packet/packet.state: 7 of 25 caught (28%)

- loadout/kits/remember/packet/packet.state/install.py:26 stmt `dest.parent.mkdir(parents=True, exist_ok=True)` -> `pass`
- loadout/kits/remember/packet/packet.state/state_packet.py:164 num `300` -> `301`
- loadout/kits/remember/packet/packet.state/state_packet.py:87 stmt `edited.append(name)` -> `pass`
- loadout/kits/remember/packet/packet.state/state_packet.py:153 stmt `saved = saved_at(repo)` -> `pass`
- loadout/kits/remember/packet/packet.state/state_packet.py:35 num `2000` -> `2001`
- loadout/kits/remember/packet/packet.state/state_packet.py:86 cond `name and name not in edited` -> `False`
- loadout/kits/remember/packet/packet.state/state_packet.py:62 stmt `lines = []` -> `pass`
- loadout/kits/remember/packet/packet.state/state_packet.py:84 cond `block.get("type") == "tool_use" and block.get("name") in ("E...` -> `False`
- loadout/kits/remember/packet/packet.state/state_packet.py:172 num `1` -> `2`
- loadout/kits/remember/packet/packet.state/state_packet.py:45 stmt `return ""` -> `pass`
- loadout/kits/remember/packet/packet.state/state_packet.py:86 andor `and` -> `or`
- loadout/kits/remember/packet/packet.state/state_packet.py:166 cond `plan.is_file()` -> `False`
- loadout/kits/remember/packet/packet.state/install.py:27 stmt `shutil.copyfile(HERE / "state_packet.py", dest)` -> `pass`
- loadout/kits/remember/packet/packet.state/install.py:17 num `0` -> `1`
- loadout/kits/remember/packet/packet.state/state_packet.py:177 cond `len(text) <= CAP` -> `False`
- loadout/kits/remember/packet/packet.state/install.py:25 stmt `dest = repo / ".claude" / "hooks" / "state_packet.py"` -> `pass`
- loadout/kits/remember/packet/packet.state/state_packet.py:45 retnone `""` -> `None`
- loadout/kits/remember/packet/packet.state/state_packet.py:100 stmt `return ""` -> `pass`

### kits/test/tests/tests.autotest: 7 of 25 caught (28%)

- loadout/kits/test/tests/tests.autotest/tests_hook.py:86 cond `"--edit" in sys.argv` -> `True`
- loadout/kits/test/tests/tests.autotest/tests_hook.py:41 stmt `return f"the tests ran past {seconds} seconds and were stopp...` -> `pass`
- loadout/kits/test/tests/tests.autotest/tests_hook.py:44 cmp `==` -> `!=`
- loadout/kits/test/tests/tests.autotest/install.py:27 num `0` -> `1`
- loadout/kits/test/tests/tests.autotest/tests_hook.py:97 cond `result and not result[1]` -> `False`
- loadout/kits/test/tests/tests.autotest/tests_hook.py:97 num `1` -> `2`
- loadout/kits/test/tests/tests.autotest/tests_hook.py:68 cond `option.is_file() and repo in option.resolve().parents` -> `True`
- loadout/kits/test/tests/tests.autotest/tests_hook.py:97 andor `and` -> `or`
- loadout/kits/test/tests/tests.autotest/tests_hook.py:73 stmt `return found[:20]` -> `pass`
- loadout/kits/test/tests/tests.autotest/tests_hook.py:100 cond `files` -> `False`
- loadout/kits/test/tests/tests.autotest/tests_hook.py:57 stmt `text = path.read_text(encoding="utf-8", errors="replace")` -> `pass`
- loadout/kits/test/tests/tests.autotest/tests_hook.py:101 num `0` -> `1`
- loadout/kits/test/tests/tests.autotest/tests_hook.py:52 stmt `todo = [(repo / t if not Path(t).is_absolute() else Path(t))...` -> `pass`
- loadout/kits/test/tests/tests.autotest/tests_hook.py:93 cond `"--start" in sys.argv` -> `True`
- loadout/kits/test/tests/tests.autotest/tests_hook.py:89 retnone `0` -> `None`
- loadout/kits/test/tests/tests.autotest/tests_hook.py:66 stmt `options += [base / dotted / f"{item.strip()}.py" for item in...` -> `pass`
- loadout/kits/test/tests/tests.autotest/tests_hook.py:60 stmt `names = re.findall(r"^\s*from\s+([\w.]+)\s+import\s+([\w, ]+...` -> `pass`
- loadout/kits/test/tests/tests.autotest/tests_hook.py:54 cond `len(found) >= 20` -> `True`

### kits/find/fractal/fractal.herdr: 8 of 25 caught (32%)

- loadout/kits/find/fractal/fractal.herdr/fractal_helper.py:113 num `3` -> `4`
- loadout/kits/find/fractal/fractal.herdr/fractal_helper.py:120 cond `not file.is_file()` -> `False`
- loadout/kits/find/fractal/fractal.herdr/fractal_helper.py:116 stmt `print(f"brief: {path.as_posix()} ({path.stat().st_size} byte...` -> `pass`
- loadout/kits/find/fractal/fractal.herdr/fractal_helper.py:111 num `3` -> `4`
- loadout/kits/find/fractal/fractal.herdr/fractal_helper.py:114 stmt `then = (f"hc wait --children any ; python .claude/hooks/frac...` -> `pass`
- loadout/kits/find/fractal/fractal.herdr/fractal_helper.py:111 cmp `>=` -> `>`
- loadout/kits/find/fractal/fractal.herdr/fractal_helper.py:104 cmp `==` -> `!=`
- loadout/kits/find/fractal/fractal.herdr/fractal_helper.py:122 stmt `return 2` -> `pass`
- loadout/kits/find/fractal/fractal.herdr/install.py:24 stmt `shutil.copyfile(HERE.parent / "fractal.base" / "fractal.py",...` -> `pass`
- loadout/kits/find/fractal/fractal.herdr/fractal_helper.py:118 cond `argv[:1] == ["fold"] and len(argv) >= 2` -> `True`
- loadout/kits/find/fractal/fractal.herdr/fractal_helper.py:123 stmt `print(fold(file.read_text(encoding="utf-8", errors="replace"...` -> `pass`
- loadout/kits/find/fractal/fractal.herdr/fractal_helper.py:104 num `1` -> `2`
- loadout/kits/find/fractal/fractal.herdr/fractal_helper.py:124 num `0` -> `1`
- loadout/kits/find/fractal/fractal.herdr/fractal_helper.py:118 cond `argv[:1] == ["fold"] and len(argv) >= 2` -> `False`
- loadout/kits/find/fractal/fractal.herdr/install.py:22 stmt `shutil.copyfile(HERE / "fractal_helper.py", hooks / "fractal...` -> `pass`
- loadout/kits/find/fractal/fractal.herdr/install.py:23 cond `not (hooks / "fractal.py").is_file()` -> `True`
- loadout/kits/find/fractal/fractal.herdr/fractal_helper.py:112 stmt `name = opts.get("--name") or re.sub(r"[^a-z0-9_-]+", "-", fr...` -> `pass`

### kits/find/graphify/graphify.cloud: 8 of 25 caught (32%)

- loadout/kits/find/graphify/graphify.cloud/install.py:56 stmt `f.write("graphify-out/\n")` -> `pass`
- loadout/kits/find/graphify/graphify.cloud/install.py:41 num `0` -> `1`
- loadout/kits/find/graphify/graphify.cloud/install.py:40 stmt `return subprocess.run(["git", "-C", str(folder), "ls-files",...` -> `pass`
- loadout/kits/find/graphify/graphify.cloud/install.py:29 stmt `sys.path.insert(0, str(Path(__file__).resolve().parents[1] /...` -> `pass`
- loadout/kits/find/graphify/graphify.cloud/install.py:32 not `not` -> `(deleted)`
- loadout/kits/find/graphify/graphify.cloud/install.py:60 cond `(repo / "graphify-out" / "graph.json").is_file()` -> `False`
- loadout/kits/find/graphify/graphify.cloud/install.py:36 stmt `return py` -> `pass`
- loadout/kits/find/graphify/graphify.cloud/install.py:47 andor `and` -> `or`
- loadout/kits/find/graphify/graphify.cloud/install.py:29 num `0` -> `1`
- loadout/kits/find/graphify/graphify.cloud/install.py:53 stmt `exclude = repo / ".git" / "info" / "exclude"` -> `pass`
- loadout/kits/find/graphify/graphify.cloud/install.py:82 cond `tracked(folder, ".mcp.json")` -> `True`
- loadout/kits/find/graphify/graphify.cloud/install.py:82 cond `tracked(folder, ".mcp.json")` -> `False`
- loadout/kits/find/graphify/graphify.cloud/install.py:54 cond `exclude.is_file()` -> `True`
- loadout/kits/find/graphify/graphify.cloud/install.py:33 stmt `raise SystemExit("MISSING graphify: uv tool install 'graphif...` -> `pass`
- loadout/kits/find/graphify/graphify.cloud/install.py:57 cond `(repo / "graphify-out" / "graph.json").is_file()` -> `True`
- loadout/kits/find/graphify/graphify.cloud/install.py:60 stmt `return "built" if (repo / "graphify-out" / "graph.json").is_...` -> `pass`
- loadout/kits/find/graphify/graphify.cloud/install.py:71 cond `do_build` -> `True`

### doctorGHM.py: 9 of 25 caught (36%)

- loadout/doctorGHM.py:211 stmt `text = path.read_text(encoding="utf-8", errors="replace")` -> `pass`
- loadout/doctorGHM.py:150 num `0` -> `1`
- loadout/doctorGHM.py:187 cond `isinstance(groups, list)` -> `True`
- loadout/doctorGHM.py:143 andor `and` -> `or`
- loadout/doctorGHM.py:213 stmt `docs = {id(node.body[0].value) for node in ast.walk(tree)` -> `pass`
- loadout/doctorGHM.py:225 stmt `inside = {name: files for name, files in named.items() if na...` -> `pass`
- loadout/doctorGHM.py:260 cmp `<` -> `<=`
- loadout/doctorGHM.py:93 cond `not (repo / ".claude").is_dir()` -> `False`
- loadout/doctorGHM.py:71 stmt `TOOLS = ("python", *ready.PROGRAMS)` -> `pass`
- loadout/doctorGHM.py:156 not `not` -> `(deleted)`
- loadout/doctorGHM.py:78 stmt `runs = [subprocess.Popen(["git", "-C", str(repo), *args], st...` -> `pass`
- loadout/doctorGHM.py:284 cond `repo and event.get("source") == "startup"` -> `True`
- loadout/doctorGHM.py:163 stmt `out.append("tool        the code graph's last rebuild failed...` -> `pass`
- loadout/doctorGHM.py:297 cond `path.name in RENAMED` -> `False`
- loadout/doctorGHM.py:95 cond `settings.is_file()` -> `True`
- loadout/doctorGHM.py:260 cond `isinstance(told, dict)` -> `True`

### kits/find/graphify/graphify.base+map: 9 of 25 caught (36%)

- loadout/kits/find/graphify/graphify.base+map/graph_map.py:106 cond `more > 0` -> `False`
- loadout/kits/find/graphify/graphify.base+map/install.py:31 retnone `module` -> `None`
- loadout/kits/find/graphify/graphify.base+map/graph_map.py:68 stmt `return ["THIS REPO: " + said[:300] + "  README.md says what ...` -> `pass`
- loadout/kits/find/graphify/graphify.base+map/install.py:20 cmp `==` -> `!=`
- loadout/kits/find/graphify/graphify.base+map/graph_map.py:79 stmt `degree[link.get("source")] += 1` -> `pass`
- loadout/kits/find/graphify/graphify.base+map/install.py:35 stmt `repo = Path(repo).resolve()` -> `pass`
- loadout/kits/find/graphify/graphify.base+map/graph_map.py:96 num `0` -> `1`
- loadout/kits/find/graphify/graphify.base+map/graph_map.py:64 cond `readme.is_file()` -> `False`
- loadout/kits/find/graphify/graphify.base+map/graph_map.py:115 stmt `tail += [] if held == GRAPH else ["(This is the main checkou...` -> `pass`
- loadout/kits/find/graphify/graphify.base+map/install.py:37 stmt `dest = repo / ".claude" / "hooks" / "graph_map.py"` -> `pass`
- loadout/kits/find/graphify/graphify.base+map/graph_map.py:107 andor `or` -> `and`
- loadout/kits/find/graphify/graphify.base+map/install.py:30 stmt `spec.loader.exec_module(module)` -> `pass`
- loadout/kits/find/graphify/graphify.base+map/graph_map.py:108 num `1` -> `2`
- loadout/kits/find/graphify/graphify.base+map/graph_map.py:96 num `0` -> `1`
- loadout/kits/find/graphify/graphify.base+map/graph_map.py:107 cond `folder == last` -> `True`
- loadout/kits/find/graphify/graphify.base+map/install.py:39 stmt `shutil.copyfile(HERE / "graph_map.py", dest)` -> `pass`

### kits/find/index/index.cold: 9 of 25 caught (36%)

- loadout/kits/find/index/index.cold/cold_files.py:78 stmt `return False` -> `pass`
- loadout/kits/find/index/index.cold/cold_files.py:52 cmp `>=` -> `>`
- loadout/kits/find/index/index.cold/cold_files.py:80 cond `rest` -> `True`
- loadout/kits/find/index/index.cold/cold_files.py:35 num `0.0` -> `1.0`
- loadout/kits/find/index/index.cold/cold_files.py:59 num `1` -> `2`
- loadout/kits/find/index/index.cold/cold_files.py:77 not `not` -> `(deleted)`
- loadout/kits/find/index/index.cold/cold_files.py:69 retnone `path` -> `None`
- loadout/kits/find/index/index.cold/cold_files.py:25 num `365` -> `366`
- loadout/kits/find/index/index.cold/cold_files.py:39 andor `and` -> `or`
- loadout/kits/find/index/index.cold/cold_files.py:74 cond `not path.is_file()` -> `False`
- loadout/kits/find/index/index.cold/cold_files.py:58 andor `and` -> `or`
- loadout/kits/find/index/index.cold/cold_files.py:46 num `86400` -> `86401`
- loadout/kits/find/index/index.cold/install.py:22 not `not` -> `(deleted)`
- loadout/kits/find/index/index.cold/cold_files.py:75 retnone `False` -> `None`
- loadout/kits/find/index/index.cold/cold_files.py:77 andor `and` -> `or`
- loadout/kits/find/index/index.cold/cold_files.py:50 num `1` -> `2`

### kits/limit/subagents/subagents.base: 9 of 25 caught (36%)

- loadout/kits/limit/subagents/subagents.base/subagent_start.py:67 cond `text` -> `True`
- loadout/kits/limit/subagents/subagents.base/subagent_start.py:114 cond `text` -> `True`
- loadout/kits/limit/subagents/subagents.base/subagent_start.py:27 stmt `HEAD = ("What the session that started this subagent was tol...` -> `pass`
- loadout/kits/limit/subagents/subagents.base/subagent_start.py:116 retnone `0` -> `None`
- loadout/kits/limit/subagents/subagents.base/subagent_start.py:39 num `1` -> `2`
- loadout/kits/limit/subagents/subagents.base/subagent_start.py:53 cond `not command or "subagent_start.py" in command` -> `False`
- loadout/kits/limit/subagents/subagents.base/subagent_start.py:39 cond `"\n" in kept` -> `True`
- loadout/kits/limit/subagents/subagents.base/subagent_start.py:115 stmt `print(json.dumps({"hookSpecificOutput": {"hookEventName": "S...` -> `pass`
- loadout/kits/limit/subagents/subagents.base/subagent_start.py:107 cond `"--selftest" in sys.argv` -> `False`
- loadout/kits/limit/subagents/subagents.base/subagent_start.py:57 num `20` -> `21`
- loadout/kits/limit/subagents/subagents.base/subagent_start.py:64 andor `or` -> `and`
- loadout/kits/limit/subagents/subagents.base/install.py:19 stmt `sys.path.insert(0, str(G))` -> `pass`
- loadout/kits/limit/subagents/subagents.base/install.py:27 stmt `dest = repo / ".claude" / "hooks" / "subagent_start.py"` -> `pass`
- loadout/kits/limit/subagents/subagents.base/install.py:29 stmt `shutil.copyfile(HERE / "subagent_start.py", dest)` -> `pass`
- loadout/kits/limit/subagents/subagents.base/subagent_start.py:24 andor `or` -> `and`
- loadout/kits/limit/subagents/subagents.base/install.py:22 stmt `HOOK = 'python -S -B "$CLAUDE_PROJECT_DIR/.claude/hooks/suba...` -> `pass`

### kits/shrink/caveman: 9 of 25 caught (36%)

- loadout/kits/shrink/caveman/caveman.later/install.py:14 num `1` -> `2`
- loadout/kits/shrink/caveman/cave_line.py:156 stmt `given = {}` -> `pass`
- loadout/kits/shrink/caveman/caveman.core/install.py:13 stmt `sys.path.insert(0, str(Path(__file__).resolve().parents[1]))` -> `pass`
- loadout/kits/shrink/caveman/cave_line.py:157 stmt `said = answer(event, given if isinstance(given, dict) else {...` -> `pass`
- loadout/kits/shrink/caveman/caveman.later/install.py:14 num `0` -> `1`
- loadout/kits/shrink/caveman/cave_install.py:74 stmt `install(a.repo, event, a.style)` -> `pass`
- loadout/kits/shrink/caveman/cave_install.py:72 cond `a.repo is None` -> `False`
- loadout/kits/shrink/caveman/cave_line.py:93 cond `rules` -> `True`
- loadout/kits/shrink/caveman/cave_line.py:50 stmt `text = (Path(where) / "skills" / "ultracave" / "SKILL.md").r...` -> `pass`
- loadout/kits/shrink/caveman/cave_line.py:154 stmt `given = json.loads(sys.stdin.read() or "{}")` -> `pass`
- loadout/kits/shrink/caveman/cave_line.py:83 stmt `compactions = Path(transcript).read_text(encoding="utf-8", e...` -> `pass`
- loadout/kits/shrink/caveman/cave_line.py:77 andor `or` -> `and`
- loadout/kits/shrink/caveman/cave_line.py:152 stmt `event = next((a for a in argv if a in EVENT), "--start")` -> `pass`
- loadout/kits/shrink/caveman/caveman.core/install.py:13 num `0` -> `1`
- loadout/kits/shrink/caveman/cave_line.py:71 retnone `0` -> `None`
- loadout/kits/shrink/caveman/cave_line.py:151 retnone `selftest()` -> `None`

### readyGHM.py: 9 of 25 caught (36%)

- loadout/readyGHM.py:73 cond `name == "graphify" and os.name == "nt"` -> `True`
- loadout/readyGHM.py:134 num `0` -> `1`
- loadout/readyGHM.py:75 stmt `return bool(shutil.which("graphify")) and server.exists()` -> `pass`
- loadout/readyGHM.py:130 cond `os.name == "nt"` -> `True`
- loadout/readyGHM.py:169 cond `there(name)` -> `False`
- loadout/readyGHM.py:162 cond `not words` -> `True`
- loadout/readyGHM.py:168 andor `or` -> `and`
- loadout/readyGHM.py:164 cond `not found and words[0] not in names` -> `False`
- loadout/readyGHM.py:168 num `0` -> `1`
- loadout/readyGHM.py:135 num `0.18` -> `1.18`
- loadout/readyGHM.py:127 cond `not sys.stdout.isatty()` -> `True`
- loadout/readyGHM.py:134 num `2` -> `3`
- loadout/readyGHM.py:75 retnone `bool(shutil.which("graphify")) and server.exists()` -> `None`
- loadout/readyGHM.py:134 cmp `==` -> `!=`
- loadout/readyGHM.py:165 stmt `said.append(f"  {name}: not installed, {words[0]} is not on ...` -> `pass`
- loadout/readyGHM.py:73 cond `name == "graphify" and os.name == "nt"` -> `False`

### kits/find/fractal/fractal.rules: 10 of 25 caught (40%)

- loadout/kits/find/fractal/fractal.rules/install.py:18 stmt `sys.path.insert(1, str(HERE.parent / "fractal.base"))` -> `pass`
- loadout/kits/find/fractal/fractal.rules/install.py:25 stmt `shutil.copyfile(HERE / "fractal_rules.py", hooks / "fractal_...` -> `pass`
- loadout/kits/find/fractal/fractal.rules/fractal_rules.py:20 num `1` -> `2`
- loadout/kits/find/fractal/fractal.rules/install.py:33 stmt `fractal_rules.write(repo)` -> `pass`
- loadout/kits/find/fractal/fractal.rules/install.py:26 cond `not (hooks / "fractal.py").is_file()` -> `False`
- loadout/kits/find/fractal/fractal.rules/install.py:29 cond `ignore.is_file()` -> `True`
- loadout/kits/find/fractal/fractal.rules/install.py:28 stmt `ignore = repo / ".gitignore"` -> `pass`
- loadout/kits/find/fractal/fractal.rules/install.py:16 stmt `HERE = Path(__file__).resolve().parent` -> `pass`
- loadout/kits/find/fractal/fractal.rules/fractal_rules.py:33 cond `"k files" in text.split("\n")[0]` -> `True`
- loadout/kits/find/fractal/fractal.rules/install.py:31 stmt `ignore.write_text("\n".join([*lines, ".claude/rules/fractal/...` -> `pass`
- loadout/kits/find/fractal/fractal.rules/install.py:26 cond `not (hooks / "fractal.py").is_file()` -> `True`
- loadout/kits/find/fractal/fractal.rules/install.py:26 not `not` -> `(deleted)`
- loadout/kits/find/fractal/fractal.rules/install.py:22 stmt `repo = Path(repo).resolve()` -> `pass`
- loadout/kits/find/fractal/fractal.rules/install.py:29 stmt `lines = ignore.read_text(encoding="utf-8").splitlines() if i...` -> `pass`
- loadout/kits/find/fractal/fractal.rules/install.py:17 stmt `sys.path.insert(0, str(HERE))` -> `pass`

### guards/rebuild/rebuild.notice: 11 of 25 caught (44%)

- loadout/guards/rebuild/rebuild.notice/rebuild_notice.py:161 retnone `hold() if "--prompt" in sys.argv else ask(event)` -> `None`
- loadout/guards/rebuild/rebuild.notice/rebuild_notice.py:76 stmt `out.append("Your message was not sent. Send it again to cont...` -> `pass`
- loadout/guards/rebuild/rebuild.notice/rebuild_notice.py:150 cond `sys.stdin.isatty()` -> `True`
- loadout/guards/rebuild/rebuild.notice/rebuild_notice.py:153 cond `isinstance(event, dict)` -> `True`
- loadout/guards/rebuild/rebuild.notice/install.py:18 num `2` -> `3`
- loadout/guards/rebuild/rebuild.notice/install.py:19 stmt `sys.path.insert(0, str(G))` -> `pass`
- loadout/guards/rebuild/rebuild.notice/rebuild_notice.py:147 cond `"--selftest" in sys.argv` -> `True`
- loadout/guards/rebuild/rebuild.notice/rebuild_notice.py:33 num `12` -> `13`
- loadout/guards/rebuild/rebuild.notice/rebuild_notice.py:88 retnone `0` -> `None`
- loadout/guards/rebuild/rebuild.notice/rebuild_notice.py:157 cond `isinstance(event.get("tool_input"), dict)` -> `True`
- loadout/guards/rebuild/rebuild.notice/rebuild_notice.py:75 stmt `out.append(f"  (+{len(rows) - MOST} earlier)")` -> `pass`
- loadout/guards/rebuild/rebuild.notice/rebuild_notice.py:73 num `1` -> `2`
- loadout/guards/rebuild/rebuild.notice/rebuild_notice.py:97 cond `close` -> `True`
- loadout/guards/rebuild/rebuild.notice/install.py:29 stmt `shutil.copyfile(HERE / "rebuild_notice.py", dest)` -> `pass`

### Survivors by kind (all pieces)
| kind | planted | survived |
|---|---:|---:|
| cmp | 161 | 65 |
| not | 90 | 16 |
| num | 312 | 199 |
| andor | 206 | 76 |
| retnone | 171 | 51 |
| cond | 500 | 172 |
| stmt | 1149 | 350 |

A `num` survivor is often a literal that changes nothing a selftest reads (a timeout, a display width); 199 of 312
`num` mutants survived, which is a lead to read, not a count of holes.

### What this is and is not
- Result: the share above, per piece, for one seed and 25 mutants a piece. Ranges are not computed: one seed, so
  the ranking can move with the seed. Rerun with `--seed 2` before a piece is judged on its share.
- Lead: whether a surviving `stmt` or `cond` is a hole in the selftest or an equivalent mutant. Not judged here.
- Parallel pieces share the machine's temp folder: a selftest that writes a fixed file there could pass or fail by
  accident. The 15 weakest were not rerun with `--jobs 1`; that is the cheap check before any of them is changed.

## 2. The Windows-trap lint (`workshop/bench/wintrapsGHM.py`)
- Reads every `.py` under `loadout/` and `workshop/bench/` (247 files) with ast and text rules; docstrings, selftest
  bodies and `CASES` are not counted. Candidates only: **it cannot run Windows**, and nothing here has been run on a
  Windows PC. Each hit is a place to read, not a bug.
- Nine rules, each with a why in the file and a planted example that fires and a safe form that does not (selftest:
  9 of 9). Broken three ways in scratch copies (`if not fired` inverted; the `posix=False` test inverted; the `"b"`
  test inverted): each run exits 1.
- Counts by rule (after the fixes listed below):

| rule | hits |
|---|---:|
| shlex-split | 15 |
| rename-no-retry | 8 |
| no-encoding | 1 |
| print-content | 2 |
| stdin-text | 54 |
| posix-path | 3 |
| subprocess-str | 0 |
| python3-mode | 8 |
| newline-hash | 54 |

- The 20 worst files (hits in the file, and which rules):

| file | hits | rules |
|---|---:|---|
| workshop/bench/benchGHM.py | 41 | newline-hash 30, shlex-split 7, posix-path 3, rename-no-retry 1 |
| loadout/kits/find/index/index.bloom/seen_bloom.py | 3 | newline-hash 1, rename-no-retry 1, stdin-text 1 |
| loadout/kits/limit/cache/cache.handoff/idle_handoff.py | 3 | newline-hash 2, stdin-text 1 |
| loadout/kits/remember/memory/memory.base/memory.py | 3 | stdin-text 2, newline-hash 1 |
| workshop/bench/wintrapsGHM.py | 3 | python3-mode 2, newline-hash 1 |
| loadout/applyGHM.py | 2 | shlex-split 2 |
| loadout/doctorGHM.py | 2 | newline-hash 1, stdin-text 1 |
| loadout/guards/breaker/breaker.trip/breaker_trip.py | 2 | newline-hash 1, stdin-text 1 |
| loadout/guards/herdr/herdr.verbs/herdr_guard.py | 2 | python3-mode 1, newline-hash 1 |
| loadout/guards/layout/guard.py | 2 | shlex-split 1, stdin-text 1 |
| loadout/guards/loop/loop.cycle/loop_cycle.py | 2 | newline-hash 1, stdin-text 1 |
| loadout/kits/find/graphify/graphify.cloud/install.py | 2 | no-encoding 1, rename-no-retry 1 |
| loadout/kits/find/reads/reads.once/read_once.py | 2 | newline-hash 1, stdin-text 1 |
| loadout/kits/find/reads/reads.search/read_search.py | 2 | newline-hash 1, stdin-text 1 |
| loadout/kits/limit/subagents/subagents.base/subagent_start.py | 2 | shlex-split 1, stdin-text 1 |
| loadout/kits/remember/memory/memory.errors/error_atlas.py | 2 | python3-mode 1, stdin-text 1 |
| loadout/kits/remember/memory/memory.graph/memory_links.py | 2 | rename-no-retry 1, stdin-text 1 |
| loadout/kits/shrink/rtk/rtk.base/rtk_guard.py | 2 | python3-mode 1, stdin-text 1 |
| loadout/kits/shrink/trim/trim.blob/trim_blob.py | 2 | newline-hash 1, stdin-text 1 |
| loadout/kits/shrink/trim/trim.diff/trim_diff.py | 2 | newline-hash 1, rename-no-retry 1 |

- `benchGHM.py` has 41 hits (newline-hash 30, shlex-split 7, posix-path 3, rename-no-retry 1). Not edited here (it is not
  this ticket's to change). `wintrapsGHM.py` has 3 hits in its own rule code (`python3` and `chmod` names). Read as candidates.
- Bugs fixed while building: method calls were not matched by name (zero `no-encoding` hits until fixed); docstrings
  were counted (a docstring that mentions `python3` fired); the selftest bodies are excluded by design.

## The single weakest point
- Nine pieces are not measured: their selftests need files outside `loadout/` (`README.md`, `config/`, `workshop/`,
  `benchGHM`). Their scores are missing, not low. The copy would need the whole repo to measure them; that is Max's call.
- For the measured pieces, the survivors are mostly statement removals and forced conditions. Whether those are holes or
  equivalent is the open question.

## Next decider
1. Max: add the gate to `config/checks.txt`? Command above; cost about 12 minutes at commit time on this machine, with
   the `--budget` cutting it. Not added: Max owns that file.
2. Max: widen the copy to the whole repo to measure the nine unmeasured pieces?
3. A person: judge the 15 weakest's survivors (equivalent or hole). Then the selftests that are holes get fixed, one
   piece at a time, each with its own rerun.

   Draft judgement by an agent, for Max to confirm. First pass, the 5 weakest only (seed 1, 25 mutants a piece, rerun with
   `mutantsGHM.py <piece>`; free). Survivor counts are from that rerun: the packet list above has 18 lines, the rerun 16.
   Each hole got a selftest assertion (no piece behaviour changed); the rerun of each piece then showed the survivors in
   the last column and nothing else. Gate, memory and packet tests are new blocks in the piece's selftest; seed adds
   command-line cases; memory, packet and autotest installers got their own `--selftest` (they had none, so every
   `install.py` mutant survived).

   | piece | survivors | equivalent | holes | holes fixed |
   |---|---|---|---|---|
   | starts/seed/seed.base | 22 | 1 | 21 | 21 |
   | checks/gate/gate.base | 20 | 0 | 20 | 20 |
   | kits/remember/memory/memory.base | 18 | 0 | 18 | 18 |
   | kits/remember/packet/packet.state | 16 | 3 | 13 | 13 |
   | kits/test/tests/tests.autotest | 18 | 2 | 16 | 16 |

   Equivalent, with the reason (the 6 that still survive):
   - seed.py:626 `returncode != 0` -> `True`: only reruns `git init -q` on a repo `git init -b main` just made; same result.
   - state_packet.py:38 `[:1]` -> `[:2]`: only one parent folder is named `loadout`; the slice cannot take a second.
   - state_packet.py:94 `type == "tool_use"` -> `True`: a text block has no `name` or `input`, so `_writes` returns nothing.
   - packet.state/install.py:17 and tests.autotest/install.py:27 `insert(0, ...)` -> `insert(1, ...)`: the script's own
     folder holds no `settings_merge.py`, so the position does not change what is imported.
   - tests_hook.py:89 `return 0` -> `return None`: `sys.exit(None)` exits 0.
   Not judged: whether the new assertions are the smallest possible, nor the other 10 of the 15 weakest.
4. Windows: someone runs `wintrapsGHM.py` candidates on the PC. Not done here.

## What was NOT verified
- No Windows run of anything, the lint included.
- Equivalence of survivors: not judged.
- Seed variance: one seed (1). `--jobs 1` vs `--jobs 4` not compared.
- The check-line cost is measured once on this machine.

## Spend
$0. No paid model runs.

## Re-check, 2026-11-30

This ticket was written on 2026-11-28 against the master of that day. The work was then ported onto a master that had changed a great deal (206 pieces against 128, other presets, a longer usage file). A second pass re-ran the free commands behind this ticket's claims on the ported branch, and a skeptic re-ran each mismatch before it was kept. Where a line below and the text above disagree, the line below is the later reading. Unless a line says FIXED, nothing above was edited.

- Claim: kits/find/index/index.cold: 25 tried, 9 caught (36%), 16 survivors (line 74)
  Later reading: Add a dated note to line 74 or the section header: 'measured 2026-11-28 on the pre-port master; on the ported master the same command gives 10 of 25 caught (40%), 15 survived.'
- Claim: Windows-trap lint reads every .py under loadout/ and workshop/bench/ (247 files) (line 498)
  Later reading: Change to '(247 files at the 2026-11-28 measurement; 421 on the ported master)'.
- Claim: Counts by rule total 145 hits: shlex-split 15, rename-no-retry 8, no-encoding 1, print-content 2, stdin-text 54, posix-path 3, python3-mode 8, newline-hash 54 (lines 506-516)
  Later reading: Prefix the table: 'Counts by rule, measured 2026-11-28 on the pre-port master (total 145). Ported master: 231 candidate hits in 98 files (shlex-split 19, rename-no-retry 12, no-encoding 4, print-content 3, stdin-text 61, posix-path 8, python3-mode 19, newline-hash 105).'
- Claim: workshop/bench/benchGHM.py has 41 hits (newline-hash 30, shlex-split 7, posix-path 3, rename-no-retry 1) (lines 522, 543)
  Later reading: Change to '41 hits at the 2026-11-28 measurement (newline-hash 30, shlex-split 7, posix-path 3, rename-no-retry 1); 53 on the ported master (newline-hash 40, shlex-split 7, posix-path 4, no-encoding 1, rename-no-retry 1).'

