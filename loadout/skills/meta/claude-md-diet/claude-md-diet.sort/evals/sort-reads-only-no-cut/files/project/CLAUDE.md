# sample-app

Run the tests with pytest from the repo root.
Billing code lives in `src/billing/invoice.py`.
Never hand-edit `src/billing/invoice.py`: finance audits every change to it.
The retry logic is in `src/legacy/sync.py` and moves to the new client in Q1.
Keep the nightly export off the primary database; it locks the orders table.
