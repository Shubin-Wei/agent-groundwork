# An existing project

The project works for someone today. Setting it up must not change what it does.

## Understand

- Read the README, existing instruction files (`AGENTS.md`, `CLAUDE.md`, `GEMINI.md`, `.cursor/rules/`, `.github/copilot-instructions.md`), CI configuration and the last 30 commits.
- Run the project once for real and keep the result. It is your reference for "still works".
- Run the existing checks. Failures you find now are the **baseline**: list them, do not fix them during setup.

## Existing instructions

- Keep the user's decisions, even those you would make differently.
- Check every statement against the code. List the outdated ones for the user, because agents follow an outdated instruction even when the code contradicts it.
- If both `AGENTS.md` and `CLAUDE.md` exist, move the shared content into `AGENTS.md`. `CLAUDE.md` starts with `@AGENTS.md` and keeps only what is specific to Claude Code.
- Suggest deleting what a linter already enforces and what the code already shows.

## Commits

Look at the last 30 commits. If they follow a clear style, write that style into the "Commits" line of `AGENTS.md` instead of ours. Do not rewrite existing history.

## Leftover files

Look for one-off scripts, old copies, logs, drafts and abandoned outputs. For each candidate, check whether something imports or mentions it, when it last changed, and whether git tracks it. Show a table with the path, size, evidence and your suggestion: delete, move to `.scratch/`, or keep.

- Do nothing until the user has approved the list.
- Files that git does not track cannot be restored. Name them separately.
- Never judge data by its name. Ask.
- Clean up in a commit of its own, separate from the setup.

## Missing checks

If there are no tests, do not try to cover everything. Write one or two that run the main use from start to finish and compare the result with the reference you kept. Agents add more as they change code.

When a new linter reports hundreds of old problems, do not reformat the project. Check only changed files, or start with the rules that find real bugs.

Suggest larger improvements at the end. Do not start them.
