# {{project name}}

{{One or two sentences: what this is, who uses it, what matters most.}}

## Commands

- Install: `{{command}}`
- Run one test: `{{command}}`
- Run it for real: `{{command, and what a correct result looks like}}`
- Quick check: `python3 .agents/harness/harness.py check`
- Full check, once before delivery: `python3 .agents/harness/harness.py check full`

## How work goes here

1. **Size it.** A small, clear change: do it. If the goal is unclear, or the change touches several modules, a public interface, stored data or a method, first write a short plan: goal, what is out of scope, files, how the result will be proved. Wait for approval.
2. **One task, one branch.** Agents working at the same time each get their own `git worktree`, never the same checkout. To divide work among agents, use the `split-work` skill.
3. **While working,** run only the tests for what you changed. `check` remembers what passed; do not rerun it on unchanged files.
4. **Before saying it is done,** use the `finish-task` skill. Someone who did not write the change reviews it, and you report evidence, not claims.
5. **Before the session ends with work open,** use the `hand-off-session` skill. A new session starts from that file.
6. **Commits** do one thing each, so that the history of a file explains that file. Write them as `type(scope): what it does`, scope optional, for example `fix(parser): accept empty lines`. Types: feat, fix, docs, refactor, perf, test, build, ci, chore. Add a body when the reason is not obvious.
7. **When you are corrected, or lose time to something the repository did not tell you,** use the `record-lesson` skill.

## Limits

- Never merge, push, publish, delete data or start an expensive run without approval from {{the owner}}.
- Never make a check pass by weakening a test, hiding an error or inventing data. Report the failure.
- Never add features, options or files nobody asked for. Suggest them at the end instead.
- Never leave drafts, one-off scripts or logs in the project. They go in `.scratch/`, which git ignores.
- When this file and the code disagree, follow the code and report the outdated line.

## Decided by the owner

Agents do not change this section without asking.

- {{Decision, and why.}}

## Not visible in the code

- {{A trap, an environment requirement, or a pattern that must not be copied.}}
