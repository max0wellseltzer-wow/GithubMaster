---
name: task-register
description: Create or clone a Windows scheduled task under \Autotrade\ the same way every time - clone exports a sibling task's XML and changes its URI, description, arguments and start minute; new builds one from a .cmd job file (written UTF-8 without BOM) with StartWhenAvailable, MultipleInstances IgnoreNew and a time limit, copying the Principal from harvest-fred; both are dry runs that print the XML and the register command, and --apply registers (refusing a task that exists or is running), runs it once and prints LastTaskResult in words; lint checks an existing task's settings read-only. Use this whenever you are about to type Register-ScheduledTask, New-ScheduledTaskTrigger, Export-ScheduledTask or schtasks /create, schedule a new harvest or forward job, add a second copy of a task at another minute, or ask why a task skipped a run while the PC was off. Pairs with running-guard, built-not-wired and scheduled-run-forensics.
---

# task-register

On 2026-10-22 three tasks were built by hand in one session (cd78402b). tv-forward-1h-kraken was an exported
sibling XML with four `-replace` regexes (L10783). harvest-etf (L11168) and harvest-alphavantage (L11493) were a
`.cmd` written with `[IO.File]::WriteAllText(..., UTF8Encoding $false)` plus `New-ScheduledTaskAction/Trigger/
SettingsSet` and the Principal of harvest-fred. Each was right, each was typed from scratch. This is that work as
one command, with the safety the hand version lacked: it refuses to replace a task, and it runs the task once and
reads the result instead of stopping at "Ready".

## Use
```
python C:\Users\Max\.claude\skills\task-register\task_register.py clone --from "\Autotrade\tv-forward-1h" ^
    --name tv-forward-1h-kraken --arg-replace forward_gemini.toml=forward.toml --minute 32 ^
    --description "Hourly forward tick on forward.toml; D183" [--house-settings] [--enable]
python task_register.py new --name harvest-x --cmd C:\Autotrade\data\jobs\harvest-x.cmd ^
    --job "\"C:\Users\Max\AppData\Local\Programs\Python\Python313\python.exe\" -m harvest.x --store C:\Autotrade\data\pools\x" ^
    --job-dir C:\Autotrade\tv-harvest --log C:\Autotrade\data\logs\harvest-x.log --daily 07:20 --limit-min 30 ^
    --description "Daily x into data\pools\x; Dnnn, Max 2026-10-2x."
python task_register.py new --name y --cmd C:\Autotrade\data\jobs\y.cmd --hourly-at 32      # .cmd already exists
python task_register.py lint --task "\Autotrade\harvest-fred"                                # read-only
... add --apply to register, run once and print the result; --no-run for a job that spends a daily quota
python task_register.py --selftest
```
- **Dry run by default.** Prints the `.cmd` it would write, the XML, any LINT problems, the temp XML path
  (`%TEMP%\task_register\<name>.xml`, UTF-16) and `schtasks /create /tn ... /xml ...`. Nothing is registered or written
  under C:\Autotrade.
- **--apply**: an existing task is refused. With `--replace` it is replaced only if it is not Running, checked twice,
  the second time right before `/f` (running-guard). Then `schtasks /run` once, a wait of up to `--wait` seconds, and
  `Status ... LastTaskResult: 0 = success ... Next Run Time`. A non-zero result exits 1 and names the code
  (`0xC000013A = stopped like Ctrl+C`, `0x80070002 = file not found`).
- **clone** refuses an `--arg-replace OLD` that is not in the actions: a silent no-op would register a second copy
  of the sibling. It warns when the sibling is disabled (the clone would be too; `--enable` drops that).
  `--house-settings` adds StartWhenAvailable and ExecutionTimeLimit when the sibling lacks them.
- **new** copies `<Principals>` from `--principal-from` (default `\Autotrade\harvest-fred`: your user, interactive
  token, no stored password). It refuses a `--job` whose `.cmd` already exists with other content.

Real run 2026-10-24 (lint, read-only):
`PROBLEM no StartWhenAvailable: a run missed while the PC was off or asleep is skipped, not caught up` - on
harvest-fred and tv-forward-1h-kraken (both also have no ExecutionTimeLimit, so 72 hours); harvest-etf and
harvest-alphavantage: `0 problem(s)`.

## After registering
- `built-not-wired` proves BUILT / SCHEDULED / RAN with the log line; `scheduled-run-forensics` explains a run that
  did not happen.
- Say in the report whether a run was in progress, and the first NextRunTime.
- A job that spends a free plan's daily requests: `--no-run`, and let the schedule make the first call.

## Uses and limits
- English-Windows `schtasks /query /fo list /v` field names (Status, Last Run Time, Last Result) are parsed. A
  localized Windows needs other names.
- Triggers: daily at HH:MM or hourly at :MM. Anything else: clone a sibling that has it, or edit the dry-run XML and
  register that file.
- Only `\Autotrade\` unless `--any-folder`.
- Never use it to re-register a running nightly. Disabled tasks that Max keeps off (running-guard) stay off; do not
  `--enable` a clone of one without his word.

## Selftest
`python task_register.py --selftest` - 20 checks on a fixture XML with a fake schtasks runner (no real task is
touched): clone edits, the refused missing OLD (planted), Actions-only replace, disabled sibling, house settings,
daily and hourly XML lint clean, the .cmd bytes, a planted BOM caught, UTF-16 temp file, apply refusing Running and
existing tasks, apply on a new task (no /f, one /run, result 0), a planted Last Result 1 exiting 1, --replace and
--no-run, result decoding, the folder rule.

## Scars
- 2026-10-12 22:30: re-registering the running nightly killed it (0xC000013A). That is why apply checks Running
  twice (running-guard).
- 2026-10-22 L10783: tv-forward-1h-kraken cloned by four hand regexes on Export-ScheduledTask output; it inherited
  the sibling's missing StartWhenAvailable and 72-hour limit (found by lint 2026-10-24).
- 2026-10-22 L11168, L11493: harvest-etf and harvest-alphavantage built by hand from New-ScheduledTask* with the
  Principal of harvest-fred and a .cmd written UTF-8 without BOM (PowerShell's default would add one).
