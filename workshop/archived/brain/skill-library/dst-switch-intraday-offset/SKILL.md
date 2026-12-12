---
name: dst-switch-intraday-offset
description: Checks that intraday bar timestamps keep their market-session alignment across the two daylight saving switches. Use this whenever a time-of-day statistic spans March or November.
---

# dst-switch-intraday-offset

1. Read minute bars for one stock around the March and November US switch dates.
2. Find the first bar of the regular session each day and its UTC hour.
3. Report any day where the first-bar UTC hour moves by one without the session itself moving.
4. State the time zone assumption of the loader and where it is set.

Parents: ultraviolet (find marks invisible in normal reading) x container-image-instances (environment fingerprint including time zone) x P3-single-point-of-failure

Status: passed a job gate read by one Sonnet judge (useful 2, fascinating 0). Not yet run or tested on this project.
