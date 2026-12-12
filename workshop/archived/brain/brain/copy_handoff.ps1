# Desktop "Copy handoff" button: clears the Claude Code session, then the newest /handoff note goes into the new one and is sent.
# The clipboard is never touched (Max, 2026-10-30): the max-buttons mod sends the note when it sees the /clear. Without the mod,
# this script types one line that points at the note.
# The note is the one recorded in ~\.claude\last_handoff.txt. -Delay waits first (used when /handoff starts this itself).
# -DryRun brings the window forward and reports, but types nothing.
param([int]$Delay = 0, [switch]$DryRun, [switch]$AfterAsk)
$pointer = Join-Path $HOME '.claude\last_handoff.txt'
Add-Type -AssemblyName PresentationFramework
$path = if (Test-Path $pointer) { (Get-Content -Encoding utf8 $pointer -TotalCount 1).Trim() }
if (-not $path -or -not (Test-Path $path)) {
    [System.Windows.MessageBox]::Show('No /handoff note yet. Type /handoff in a Claude session first.', 'Copy handoff') | Out-Null
    exit 1
}
Start-Sleep -Seconds $Delay
# -AfterAsk: /handoff left ~\.claude\handoff_ask for the session's own mod, which empties it and clears only that session. Emptied means
# the job is done, so type nothing. Still full means that tab's mod is too old to answer: take it back and go on as the button.
if ($AfterAsk) {
    $askFile = Join-Path $HOME '.claude\handoff_ask'
    if (-not "$(Get-Content -Raw $askFile -ErrorAction SilentlyContinue)".Trim()) { if ($DryRun) { 'DRYRUN AFTERASK: the mod took it; nothing to do' }; exit 0 }
    if ($DryRun) { 'DRYRUN AFTERASK: the mod did not take it; going on' } else { [IO.File]::WriteAllText($askFile, '') }
}

# AppActivate alone fails from a hidden process: Windows only flashes the taskbar and the keys go to whatever window has
# focus (on 2026-10-30 they missed Claude Code; MT5 is open on this PC). So find the window, force it to the front, and
# check it is in front before every key.
Add-Type @'
using System;
using System.Runtime.InteropServices;
public static class HandoffWin {
    [DllImport("user32.dll")] public static extern IntPtr GetForegroundWindow();
    [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr h);
    [DllImport("user32.dll")] public static extern bool ShowWindow(IntPtr h, int cmd);
    [DllImport("user32.dll")] public static extern bool IsIconic(IntPtr h);
    [DllImport("user32.dll")] public static extern void keybd_event(byte vk, byte scan, uint flags, UIntPtr extra);
    [StructLayout(LayoutKind.Sequential)] public struct LII { public uint cbSize; public uint dwTime; }
    [DllImport("user32.dll")] static extern bool GetLastInputInfo(ref LII p);
    public static uint LastInput() { var p = new LII(); p.cbSize = 8; GetLastInputInfo(ref p); return p.dwTime; }
    public static uint IdleMs() { return unchecked((uint)Environment.TickCount - LastInput()); }
}
'@
# The terminal first, and never a browser: on 2026-10-30 a Brave tab titled "Claude Code" got the keys instead.
$win = Get-Process WindowsTerminal -ErrorAction SilentlyContinue | Where-Object { $_.MainWindowHandle -ne 0 } | Select-Object -First 1
if (-not $win) { $win = Get-Process | Where-Object { $_.MainWindowHandle -ne 0 -and $_.MainWindowTitle -like '*Claude Code*' -and $_.ProcessName -notin 'brave', 'chrome', 'msedge', 'firefox', 'opera', 'vivaldi' } | Select-Object -First 1 }
$send = Join-Path $HOME '.claude\handoff_send'
$fail = { param($why)
    Remove-Item $send -ErrorAction SilentlyContinue
    [System.Windows.MessageBox]::Show("The note was not sent: $why Click the Claude window, type /clear, then ask it to read $path", 'Copy handoff') | Out-Null
    exit 1 }
if (-not $win) { & $fail 'no Claude Code window was found.' }
# Keystrokes cannot name a tab, so with several Claude tabs open they may clear the wrong one (2026-11-01). Count interactive
# claude.exe sessions (not -p / --print / stream-json helpers); more than one means type nothing and ask Max to click the tab.
# HANDOFF_CLAUDE_COUNT overrides the count (test seam).
$count = if ($env:HANDOFF_CLAUDE_COUNT -match '^\d+$') { [int]$env:HANDOFF_CLAUDE_COUNT } else {
    @(Get-CimInstance Win32_Process -Filter "Name='claude.exe'" -ErrorAction SilentlyContinue |
        Where-Object { $_.CommandLine -notmatch '(^|\s)(-p|--print)(\s|$)|stream-json|--output-format' }).Count }
if ($count -gt 1) {
    if ($DryRun) { "DRYRUN DECISION: $count interactive claude sessions -> type nothing; would tell Max to click the right tab, type /clear, then send: Read and continue from $path"; exit 0 }
    & $fail "$count Claude tabs are open and keys cannot pick one, so nothing was typed. In the tab you want, type /clear, then send: Read and continue from $path."
}
if ($DryRun) { "DRYRUN DECISION: $count interactive claude session(s) -> would type into the front terminal" }
# Wait until Max has stopped typing, or the keys land inside his words (2026-10-31: "ok you know" went out as "ok/clear yo",
# then the note's line landed in the next try). Any key or mouse move restarts the wait.
$cap = (Get-Date).AddSeconds(120)
while ([HandoffWin]::IdleMs() -lt 4000) {
    if ((Get-Date) -gt $cap) { & $fail 'you were still typing after two minutes.' }
    Start-Sleep -Milliseconds 200
}
$h = $win.MainWindowHandle
if ([HandoffWin]::IsIconic($h)) { [HandoffWin]::ShowWindow($h, 9) | Out-Null }   # 9 = restore
for ($try = 0; $try -lt 5 -and [HandoffWin]::GetForegroundWindow() -ne $h; $try++) {
    [HandoffWin]::keybd_event(0x12, 0, 0, [UIntPtr]::Zero)   # a tap of Alt lets this process take the foreground
    [HandoffWin]::keybd_event(0x12, 0, 2, [UIntPtr]::Zero)
    [HandoffWin]::SetForegroundWindow($h) | Out-Null
    Start-Sleep -Milliseconds 300
}
$front = { [HandoffWin]::GetForegroundWindow() -eq $h }
if (-not (& $front)) { & $fail "the Claude Code window ($($win.MainWindowTitle)) would not come to the front." }
if ($DryRun) { "DRYRUN OK: '$($win.MainWindowTitle)' (pid $($win.Id)) is in front; nothing typed"; exit 0 }

$shell = New-Object -ComObject WScript.Shell
Start-Sleep -Milliseconds 150
$script:mark = [HandoffWin]::LastInput()   # the Alt taps above count as input; anything after this mark is Max
$type = { param($keys)
    foreach ($step in $keys) {
        if (-not (& $front)) { & $fail 'another window took the focus partway.' }
        if ([HandoffWin]::LastInput() -ne $script:mark) { & $fail 'you pressed a key while it was typing.' }
        $shell.SendKeys($step[0])
        Start-Sleep -Milliseconds 150
        $script:mark = [HandoffWin]::LastInput()
        Start-Sleep -Milliseconds $step[1]
    }
}
[IO.File]::WriteAllText($send, "$([DateTimeOffset]::UtcNow.ToUnixTimeMilliseconds()) $path")
& $type @(@('/clear', 500), @('{ENTER}', 0))
# The mod empties the file when it takes the note. A busy PC can need far longer than a second or two.
$until = (Get-Date).AddSeconds(20)
do {
    Start-Sleep -Milliseconds 500
    $taken = -not "$(Get-Content -Raw $send -ErrorAction SilentlyContinue)".Trim()
} until ($taken -or (Get-Date) -gt $until)
if (-not $taken -and (Test-Path (Join-Path $HOME '.claude\mods\max-buttons'))) {
    & $fail 'the /clear did not go through.'   # with the mod in place, typing the line too would only add a stray message
}
Remove-Item $send -ErrorAction SilentlyContinue
if ($taken) { exit 0 }
$line = "Read and continue from $path" -replace '[+^%~(){}\[\]]', '{$0}'
& $type @(@($line, 500), @('{ENTER}', 0))
