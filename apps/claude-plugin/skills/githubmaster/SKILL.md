---
name: githubmaster
description: Runs GHM's `ghm` command. Use when the user wants to set up, check or repair a folder (hooks not running, rtk or graphify missing), choose a stack, see what sessions spent, update GHM or remove it.
---

# GithubMaster with `ghm`

GithubMaster sets up a workspace (a folder Claude sessions work in) out of pieces: guards, checks and tools.
A stack is a named list of pieces. `ghm` is its one command; every action below is one `ghm` call.

## First: is ghm there?

Run `ghm version`. Not found: tell the user to run `/githubmaster:install`, and stop.

## What to run

| The user wants | Run |
|---|---|
| a new folder set up | `ghm init <folder> --kind <seed\|project\|prototype> --purpose "<one sentence>" --stack <stack> --yes` |
| a stack on a folder that exists | `ghm plan <folder> <stack>` first (installs nothing), then `ghm apply <folder> <stack> [--without <piece>]` |
| to know whether it works | `ghm doctor <folder>` ("alive", or one line per fault) |
| the programs the pieces run | `ghm api programs <folder>`, then `ghm ready <folder> --install-tools` |
| what sessions spent | `ghm usage <folder>` or `--week` |
| GithubMaster and every workspace current | `ghm update` |
| GithubMaster out of a folder | `ghm uninstall <folder>` (shows only), then `ghm uninstall <folder> --yes` |
| the stacks and what each is for | `ghm api stacks` (JSON) |

`ghm api <status|stacks|presets|pieces|programs|plan|usage>` prints one JSON document: read it instead of
parsing text.

## Rules

- Never run `ghm init` without its flags inside a session: it would wait for a terminal. Ask the questions
  yourself, then pass every answer as a flag with `--yes`.
- Ask before `apply`, `ready --install-tools`, `update` and `uninstall --yes`: each changes files or installs
  programs. `plan`, `doctor`, `api`, `usage` and `uninstall` without `--yes` change nothing.
- Explain in plain, short words. Name a piece by its last part (`rtk.base`).
- A start (`--kind seed|project|prototype`) needs a new or empty folder.

## When

Use when the user wants to set up a folder for Claude sessions with GithubMaster, check or repair one (hooks not running, a piece missing, a program like rtk or graphify not installed), choose or apply a stack, read what sessions spent, update GithubMaster, or take it out of a workspace. Runs the `ghm` command.
