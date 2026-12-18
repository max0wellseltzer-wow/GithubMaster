---
name: powershell-windows
description: "Writes Windows PowerShell 5 scripts that run the first time: parentheses around each cmdlet in -and/-or, ASCII only, no && chaining, ConvertTo-Json -Depth 10, null checks. Use when the user asks for a PowerShell script, a .ps1 fix, or hits 'parameter or' or 'Unexpected token' errors."
---

# PowerShell on Windows

Rules for scripts the user will paste into Windows PowerShell 5. Check every script you write against them.

1. **Parenthesize each cmdlet inside -and / -or.** Wrong: `if (Test-Path "a" -or Test-Path "b")`. Right: `if ((Test-Path "a") -or (Test-Path "b"))`. Same for `if ((Get-Item $x) -and ($y -eq 5))`.
2. **ASCII only.** No emoji, check marks or smart quotes in script text; they cause "Unexpected token". Use `[OK]`, `[!]`, `[WARN]`, `[INFO]`, `[...]`.
3. **No `&&` or `||` between commands** (not valid in PowerShell 5). Use separate lines, `;`, or `if ($?) { ... }`.
4. **JSON: always `-Depth`.** `$data | ConvertTo-Json -Depth 10 | Out-File "file.json" -Encoding UTF8`; read with `Get-Content "file.json" -Raw | ConvertFrom-Json`. Without -Depth nested objects are flattened to text.
5. **Null checks before access.** `$array -and $array.Count -gt 0`; `if ($text) { $text.Length }`.
6. **Complex interpolation:** store `$value = $obj.prop.sub` first, then `"Value: $value"`.
7. **Paths:** `Join-Path $env:USERPROFILE "file.txt"`, `Join-Path $ScriptDir "data"`. Arrays: `$a = @()`, `$a += $item`; ArrayList `$list.Add($item) | Out-Null`.
8. **Errors:** `$ErrorActionPreference = "Stop"` while developing, "Continue" for production scripts. In try/catch do not return inside try; use finally for cleanup, return after.

## Error message to fix
| Message | Cause | Fix |
|---|---|---|
| parameter 'or' | cmdlets not in parentheses | wrap each in () |
| Unexpected token | non-ASCII character | ASCII only |
| Cannot find property | null object | check null first |
| Cannot convert | type mismatch | `.ToString()` or cast |

## Template
```powershell
Set-StrictMode -Version Latest
$ErrorActionPreference = "Continue"
$ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
try {
    Write-Output "[OK] Done"
    exit 0
}
catch {
    Write-Warning "Error: $_"
    exit 1
}
```

Say you cannot run it here (chat has no Windows); ask the user to paste any error text back.

Adapted from GithubMaster powershell-windows.
