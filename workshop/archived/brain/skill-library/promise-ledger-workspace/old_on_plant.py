"""Run the NEW selftest's planted transcript through the OLD (snapshot) ledger: the main-fix check must FAIL there,
proving the check can fail for the reason it tests."""
import importlib.util
import sys

sys.dont_write_bytecode = True


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


new = load("pl_new", "../promise-ledger/promise_ledger.py")
old = load("pl_old", "skill-snapshot/promise_ledger.py")
new.ledger = lambda f, since=0: old.ledger(f, since=since)
new._selftest()
