---
name: dock-for-real
kind: do
does: Install it for real, now that the rehearsal lost nothing.
in: DOCK.md
out: snapshot
skill: hook-preflight, powershell-windows
gate: works safe_dock moored
cost: 1
---
The rehearsal: {last}.

The owner said yes to this install? If not, stop here and ask. Then run the guest's own install command on this workspace, once. The gate counts every
hook, permission, server and rule against the snapshot; if one is gone it puts the files back.
Two systems that both answer the same event will both speak: `ghm context show` (or `ghm doctor`) shows who does, and one of them should be switched off.
On Windows see `powershell-windows` before you quote a path.
