---
name: harvest-take-giveback-count
description: Use this whenever a manifest update row takes bars without recording why, to count what each append took against what it gave back.
---

# harvest-take-giveback-count

1. Read `C:\Autotrade\brain\ideas\2026-10-31_what-forgetting-costs.md` and note which summary claims a decision would flip without a row.
2. Run `awk '/"update"/{u++; if(/"why": ""/)e++} END{print u, e}' data/stocks/MANIFEST.jsonl` for update rows and rows with empty why.
3. Report e over u as the share of takes that gave nothing back, and name base rows no update touched.

Born from: wish. Lens: Honorable Harvest (Kimmerer). Parents: manifest-update-assumption, manifest-unrecorded-fields.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 2, 2). Its commands ran, status PASS. Not yet shown to help on a real task.
