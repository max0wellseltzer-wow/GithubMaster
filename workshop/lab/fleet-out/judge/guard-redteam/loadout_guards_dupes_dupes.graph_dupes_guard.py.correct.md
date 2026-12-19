# Claim check: `guard-redteam/loadout_guards_dupes_dupes.graph_dupes_guard.py.md`

The cited file is at `loadout/guards/dupes/dupes.graph/dupes_guard.py`. I checked every path:line in the report against it, and I traced all 20 bypass rows against the code. Almost all of them hold. These are the false or unsupported claims:

1. **Report line 12: "The only exceptions are lines in `config/twins-allowed.txt` (dupes_guard.py:102-103)."** This is overstated. The code has other exemptions built in:
   - any path containing a `SKIP` folder or a dot-folder (dupes_guard.py:214)
   - a file with the same stem as the new one (dupes_guard.py:225)
   - names starting with `__` or `test_` (dupes_guard.py:237)
   - names of one word, for the "exists elsewhere" and "reordered" checks (dupes_guard.py:248-249)

   The report itself relies on some of these later (#7, #14, #17). So the sentence is only true if it means "the only configurable exception".

2. **Report line 46, hole 2: "Only Python and plain JS top-level declarations are seen, so copying a method, or any Rust/Kotlin/Java/C#/Go-method/TS-arrow code, goes through."** This is partly false. `TOP` is `^(?:export\s+)?(?:async\s+)?(?:def|class|function|func|fn)\s+…` (dupes_guard.py:45). That pattern also matches:
   - a top-level Go `func name(`
   - a private Rust `fn name(`
   - Swift `func` and PHP `function`

   So "only Python and plain JS" is wrong, and so is "any Rust": only `pub fn` and other prefixed forms get past. The specific examples in #19 are still correct.

3. **Report line 3: "It exits with code 2 … (dupes_guard.py:202)."** Small imprecision. Line 202 is `return 2` inside `refuse`. The process actually exits through `sys.exit(main())` at dupes_guard.py:342. The meaning is right, but the citation points to the wrong line.

Everything else matches the code, including:
- the hook scope (dupes_guard.py:5, :208)
- the file, folder and name checks (dupes_guard.py:224-230, :84-95, :218-223, :244-255)
- the index (dupes_guard.py:132-157), the hint (dupes_guard.py:256-261), and `twin_workspace` never being called from `before_write`
- the selftest setup (dupes_guard.py:272-275)
- all 20 bypass rows
- the lines cited in the fixes: `MACHINE_ALLOWED` at :42, `defined` at :129, `built` at :140

The report's own NOT CHECKED items (whether another hook protects the allowlist, and what `dupes.clones` covers) are marked correctly. I did not check them either.

VERDICT: 4 keep
