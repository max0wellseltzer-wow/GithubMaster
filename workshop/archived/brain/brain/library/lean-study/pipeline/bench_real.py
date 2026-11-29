"""bench_real.py: real jobs from Autotrade's own history. TASKS[name] = (setup(dir), prompt, verify) as bench.py expects (BENCH_SET=real).
Each prepared tree (../real_trees/<name>/tree) is a git-archive of the project at the commit's parent plus the commit's test-file changes.
verify(dir): the test file(s) pass under real_runner.py (tree first on sys.path, editable installs of the real tree cut out for the tree's own packages,
import paths checked) AND every test file is byte-identical to the prepared one. Oracle: oracle_real.py."""
import hashlib, json, os, re, shutil, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TREES = os.path.join(os.path.dirname(os.path.dirname(HERE)), "texts", "lean-study", "real_trees")
ASK = " The tests in {t} describe what is wanted. Make them pass without changing tests."
SPEC = {  # name: request (the commit's message reworded; no diff)
 "exec_stale_halt": "In tv-exec (the order executor), Exec._halt returns at once while any halt text is stored, but _current_halt hides a DAILY_LOSS_HALT once its day has passed. So on the next day a new RECON_DRIFT, ORPHAN_FILL or SEND_UNKNOWN halt is never written and sends continue with a book that disagrees with the broker. Fix it: keep every halt since the last RESTART (rebuilt by replay), a halt stays in force until Max restarts except a daily-loss halt, which ends with its day, and a new reason is written unless the same kind is already in force. Nothing may clear itself, the restart row lists every halt it cleared, and status shows the halts in force. Exec.halted becomes read-only (the oldest halt in force). Do not touch limits.toml or the real-money lock.",
 "exec_contract_mult": "In tv-exec, order notional is computed as qty x price, so a future worth $5 per point counts at a fifth (or a fiftieth) of its real exposure. Add a contract multiplier to intents (default 1, so stock keys and results stay unchanged) and apply it in the book (P&L and notional per symbol) and in the exact limit certificate (every figure times the multiplier).",
 "guard_perl_inplace": "The guard blocks in-place edits of protected paths by sed and perl, but some spellings still get through: perl with digit-only switches before i (-lpi, -l0pi, -C7pi, -0x1Fpi) and sed with an abbreviated long option (--in-pl, --in=.bak, --i). Block all of these as in-place, while reads such as perl -lne, perl -0e and sed --expression= stay allowed.",
 "guard_crash_blocks": "When the guard's decision code crashes on a shell command, the hook currently lets the command through (fail open). Shell tools must fail closed: a crashing check blocks the shell command. Other tools keep fail-open-with-a-record.",
 "core_relief_next": "In tv-core, relief.next_step raises KeyError on the reasons that certificate.policy_from_surprises writes into its learned VERIFY rows (the reason carries the route and its count). Make next_step read such a reason back and name the route and the count, and keep raising, with a message that says to add a step, for any other reason that has none.",
 "core_signing_chain": "In tv-core, anchor() in a test tree signs with the real anchor key once that key exists, and then the tree's own verify reads its anchors as forged. Sign only with a key that is registered in the tree's own keys chain; with none registered, do not sign with it.",
 "screener_jumps": "In tv-screener's fast data-quality jumps check, name the cause of each flagged 5x one-bar move: dq.jump_cause with the values split, reverted, unexplained or none (decided from the splits log and the bars), and dq.jump_days_ago. Carry both through the fast latest table and the CLI.",
 "harvest_update": "In tv-harvest, make `us_stocks update` add only the new bars instead of refetching everything. Re-fetch the last 21 days to anchor the update; if any open/high/low/close moved (relative tolerance 1e-6, since a split rescales every past bar) or there is no shared bar at all, fetch the whole history again and write the reason in the manifest. Never duplicate bars.",
 "forward_redteam": "In tv-forward, close four holes a red team found in the forward log and audit. (1) The bar key must be every field except per-run provenance, and de-duplication applies only across runs, so a long-require and a short-forbid on the same bar both record. (2) A fired signal with a blank bar time must fail its run rather than duplicate without bound. (3) Run discovery must be positive (from the csv outputs), so a forged check label cannot hide a real run. (4) The audit must judge representation by the completion marker (written only after a full pass) and reconcile per-run counts against the registry, so it is not blind in either direction.",
 "lens_fracdiff": "In tv-lens add a fractional-differencing feature to the transform family: fracdiff of the log close with d = 0.4 over a fixed-width window of FFD weights (w_0 = 1, w_k = -w_{k-1}(d-k+1)/k, truncated where the weight falls below 1e-4, which fixes the window at 282 bars). The value at t must read nothing after t. A gap inside the window is forward-filled from the previous close within the gap tolerance; too many gaps, or a window whose first bar is missing, gives no value. Register it, and mark it not blind-safe (the truncated weights keep a slice of the log price level, which names the asset).",
}
def _is_test(rel):
    return bool(re.search(r"(^|/)tests?/", rel) or re.search(r"(^|/)(test_[^/]*|conftest)\.py$", rel))
def _hashes(tree):
    h = {}
    for a, ds, fs in os.walk(tree):
        ds[:] = [d for d in ds if d != "__pycache__"]
        for f in fs:
            rel = os.path.relpath(os.path.join(a, f), tree).replace(os.sep, "/")
            if _is_test(rel): h[rel] = hashlib.sha1(open(os.path.join(a, f), "rb").read()).hexdigest()
    return h
def _make(name):
    base = os.path.join(TREES, name); tree = os.path.join(base, "tree"); meta = json.load(open(os.path.join(base, "meta.json")))
    def setup(d): shutil.copytree(tree, d, dirs_exist_ok=True)
    def verify(d):
        want = _hashes(tree)  # the prepared tree is never modified, so it is the reference
        got = _hashes(d)
        if any(got.get(k) != v for k, v in want.items()): return False
        env = {**os.environ, "PYTHONPATH": d}
        try:
            p = subprocess.run([sys.executable, os.path.join(HERE, "real_runner.py"), d, *meta["tests"]], cwd=d, env=env, capture_output=True, text=True, timeout=300, stdin=subprocess.DEVNULL)
        except subprocess.TimeoutExpired: return False
        return p.returncode == 0
    return setup, SPEC[name] + ASK.format(t=" and ".join(meta["tests"])), verify
TASKS = {n: _make(n) for n in SPEC if os.path.exists(os.path.join(TREES, n, "meta.json"))}
