HARNESS setup (install, configure, hooks, settings, CI):
1. Check what is already installed/configured before adding (version, settings files, existing hooks). Merge into settings; never wipe existing entries.
2. Change the smallest set of settings. Note every file changed.
3. Never put secrets in files, settings or env vars in the repo. Never disable permissions or hooks to make something work.
4. Prove it works: run the tool once or its selftest, show the output line.
5. Report: what was installed/changed, how to undo it, step by step.
