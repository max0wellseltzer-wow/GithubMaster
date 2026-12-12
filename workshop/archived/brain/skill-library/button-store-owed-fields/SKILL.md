---
name: button-store-owed-fields
description: Use this whenever brain/_me/mods/max-buttons/store.json changes, to list what each button entry still owes and which fix lifts its neighbors most.
---

# button-store-owed-fields

1. Load the file with Get-Content | ConvertFrom-Json and list the union of keys across entries.
2. For each entry, list the keys it lacks, in the order they first appear.
3. Score each missing key by how many other entries share the gap.
4. Report one top next action, the fix that clears the most shared gaps. Leave the file unchanged.

Born from: register. Lens: Alexander's fifteen properties. Parents: tests-json-registrar, exec-certificate-field-audit.

Status: Method judged by two blind Sonnet judges (useful 2, 1; fascinating 0, 1). Not yet run on real work.
