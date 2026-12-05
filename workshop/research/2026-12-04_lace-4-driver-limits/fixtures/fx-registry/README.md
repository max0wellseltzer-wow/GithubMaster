# ledger

A tiny in-memory ledger of named accounts, with balances held in integer cents.
Operations (open, deposit, withdraw, transfer, balance) go through `ledger.api.run`.
Run the tests from this folder with `python3 -m pytest -q`. `pytest.ini` puts this folder on
`sys.path`, so the same command also works under the harness runner `python3 -I -B -m pytest -q`,
which drops the current directory from `sys.path`.
