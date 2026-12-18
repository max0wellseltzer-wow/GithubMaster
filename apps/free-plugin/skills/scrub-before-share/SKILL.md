---
name: scrub-before-share
description: "Masks keys, passwords, emails, home paths and names in text or files before it is shared, pasted, or sent to a tool, shows exactly what would go out, and rescans. Use when asked to redact, anonymize, sanitize, remove secrets, or 'is this safe to share/post'."
---

# Scrub before sharing

Rules:
- Mask first, then truncate. Never cut a long text and hope the secret fell in the cut part.
- Name the kind, never the secret: write `[KEY]`, `[EMAIL]`, `[PATH]`, `[SEED-PHRASE]`, `[NAME]`. Never echo the value in your reply, not even in the report.
- Never print the contents of a secret file (`.env`, key files, password exports). Say it exists and what kind it is.
- Show the user the exact scrubbed text that would go out, and send nothing until they say yes.

## Steps

1. Save the text to a file in the sandbox (`in.txt`).
2. Run: `python3 -I scripts/scrub.py in.txt --names "Ann Smith,Acme" > out.txt`
   `--names` lists names to mask (people, company, project); ask the user for them. The report (counts per kind) goes to stderr.
3. Rescan the output: `python3 -I scripts/scrub.py out.txt --scan`. It must print `CLEAN` (exit 0). Otherwise fix and repeat.
4. Show `out.txt` in full, plus the counts per kind. Ask before it goes anywhere.

## What the script masks

API-key shapes (`sk-`, `ghp_`, `AKIA...`, `xox`, long hex/base64 after key/token/secret/password), `password: value` pairs, emails, home paths (`/home/x`, `/Users/x`, `C:\Users\x`), runs of 12+ lowercase words that look like a seed phrase, and the names you gave.

## Limits

A pattern scrub is not proof. Names it was not told, faces in images, and secrets written in prose ("my pin is four two...") pass through. Read the output once yourself.
