# Shopfront

Checkout service for the shop. Python 3.12, FastAPI, Postgres.

## Commands
- make test: unit tests, about 40 seconds
- make run: local server on port 8080
- make lint: ruff and mypy, both must pass before a commit

## Layout
- app/checkout/: cart, totals, tax rules
- app/billing/: invoices, webhook handling, retry rules for the payment provider
- app/catalog/: product feed import
- tests/: mirrors app/

## Billing module (read before touching webhooks)
The payment provider sends webhooks that can arrive out of order and more than once. The handler in
app/billing/webhooks.py keys every event by its idempotency id and stores it before acting. Retries follow
the schedule 1m, 5m, 30m, 2h, 12h, then the event goes to the dead-letter table. Never acknowledge an event
before the row is committed. Refunds are created as a separate event and never mutate the original invoice.
Tests for ordering live in tests/billing/test_order.py and take about 20 seconds.

## Glossary
- SKU: stock keeping unit, the product id from the feed
- Line: one SKU with quantity inside a cart
- Basis points: tax rates are stored as integers, 1 percent is 100
- Hold: a reservation of stock during checkout, released after 15 minutes
- Settlement: the day the payment provider pays out
- Tenant: a storefront; one database serves all tenants

## Release
Tag v<major>.<minor>.<patch> on main. The CI job builds the image and runs the migration check.
Migrations are reviewed by the database owner; never edit a merged migration.
