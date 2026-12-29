# fleet-keeper

Three of Max's public repos are GHM workspaces (stack frugal): skill-maestro, maestro-companions, science-personas. Clone
any that is missing beside GHM (the same parent folder). For each:
1. `python -B loadout/doctorGHM.py <repo>` and `ghm fix <repo> --plan`. For hook copies that differ, `ghm upstream <repo>`
   says level, kept, behind or conflict for each. Keep a workspace's deliberate edit (a line in
   .claude/hooks/kept-local.txt). Otherwise take GHM's copy (`ghm apply <repo>`, or `ghm upstream <repo> --write`, which
   takes back any file whose selftest breaks).
2. A hook that names an absolute path like /home/user/GithubMaster (a cloud clone) breaks on Max's PC. Find why the
   install wrote an absolute path where GHM_HOME or the workspace's own copy should be. Fix it in GHM's installer with
   a test, not only in the workspace.
3. Commit in the sibling on a branch agents/fleet-keeper-<date>, push, open a draft PR there. A doctor line that
   needs Max goes in the report.
Then GHM's vendored skill-maestro (.claude/skills/skill-maestro, v20.1.6) against upstream
(skill-maestro/skills/skill-maestro, v20.2.2): diff them. If GHM's copy has GHM-only edits, keep them and port only
upstream's fixes. Run maestro.py's own selftest or doctor before and after. One GHM PR.
