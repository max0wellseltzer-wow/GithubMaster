# sample-app

Billing code lives in `src/billing/invoice.py`.
Run the tests with pytest from the repo root.
Never hand-edit the rounding rule: finance audits it.

Docs are in `docs/setup.md`.
Keep the nightly export off the primary database; it locks the orders table.
Deploy config lives in `deploy/prod.yaml`.
