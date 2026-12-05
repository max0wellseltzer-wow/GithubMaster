# ASSUMPTIONS

2026-10-02 | The nightly job runs on one worker | VERIFIED | crontab -l on the box | DONE
2026-10-09 | Stripe webhooks arrive in order | ELIMINATED | retry logic does not rely on order | DONE
2026-11-02 | The invoice table has under 1M rows | ASSUMED | SELECT count(*) FROM invoices | OPEN
