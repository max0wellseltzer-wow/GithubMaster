# Runbook: billing service

## Overview
The billing service reads invoices, applies tax and writes the monthly report.
It runs on two nodes behind one queue.

## Deploy
Deploys go out Tuesday and Thursday between 10:00 and 12:00 UTC.
Run the release script from the release folder and watch the queue for ten minutes.

## Health checks
Check the queue depth every five minutes. Above 500 messages, page the on-call lead.
The report job logs its duration; anything over 90 seconds is a warning.

## Incidents
Open an incident channel within five minutes of a page.
Name the lead in the first message and update the channel every thirty minutes.

## Rollback
1. Stop the report job so it does not write a half-built report.
2. Run `make rollback VERSION=<previous>` from the release folder.
3. Replay the queue from the last good offset; the replay tool skips duplicates.
4. Confirm the monthly report totals match the ledger before restarting the job.
Log every rollback in the ops channel with the version and the reason.

## Backups
Database snapshots run nightly at 02:00 UTC and are kept for fourteen days.
Restore tests run on the first Monday of each month.

## Contacts
Billing lead: Mira. On-call rota lives in the wiki under Rotation.
