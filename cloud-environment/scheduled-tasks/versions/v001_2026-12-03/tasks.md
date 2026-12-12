# Scheduled tasks

Full settings and prompts: tasks.json.

| Name | On | When | Ended | Fires into |
|---|---|---|---|---|
| Check fleet run session | no | 2026-12-01T00:09:00Z | auto_disabled_session_gone | a new session |
| Check merge queue: master CI and #108 | no | 2026-11-30T13:36:00Z | auto_disabled_session_gone | a new session |
| Factory daily: aftercare and failures | no | CRON_TZ=America/New_York 23 23 * * * |  | a new session |
| Factory weekly: cleanup and claim attacks | no | 41 5 * * 1 |  | a new session |
| Merge #118 when CI green | no | 2026-11-30T14:28:00Z | auto_disabled_session_gone | a new session |
| Merge loop check-in | no | 2026-11-30T17:45:00Z | auto_disabled_session_gone | a new session |
| Merge queue check-in | no | 2026-11-30T15:05:00Z | auto_disabled_session_gone | a new session |
| Re-check PR #145 | yes | 2026-12-03T05:03:00Z |  | session_012R3Cnd3sX3jpHN1d6yzdHv |
| Re-check PR #154 CI | yes | 2026-12-03T03:14:00Z |  | session_012R3CnbzpwDoX3ZoEy1Dv96 |
| Re-check PR 153 | yes | 2026-12-03T03:13:00Z |  | session_012R3CndPQ1aSCDkYaadVuJD |
| Re-check PR 57 | no | 2026-11-27T23:48:00Z | auto_disabled_session_gone | a new session |
| Re-check fleet PR 126 | no | 2026-12-01T03:30:00Z | auto_disabled_session_gone | a new session |
| Resume PR #143 after reset | yes | 2026-12-03T14:10:00Z |  | session_012R3CnaeDQk9SVHw7mrsK3F |
