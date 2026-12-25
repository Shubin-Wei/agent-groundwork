# agent-groundwork

[简体中文](README.zh-CN.md)

Point your coding agent at this project, and it sets up any repository, new or old, for professional work with AI agents. It works with Claude Code, Codex and Antigravity.

It is for people who have seen this:

- The agent says "done", and it is not.
- Temporary scripts, drafts and old copies pile up.
- Every new session forgets the conventions and repeats the same mistakes.
- The same tests run again and again.
- There is more code than you can review.

## Use it

Open your repository in your agent and say:

> Set up this repository with https://github.com/Shubin-Wei/agent-groundwork: read INIT.md there and follow it.

The agent looks at the repository, asks at most four questions and shows you what it wants to add. Nothing is written until you agree. In an existing project, your instructions, hooks and checks stay.

You need git and Python 3.8 or later. Nothing else is installed.

## Work with it

Describe tasks as you always do. What changes:

| When | What happens |
| --- | --- |
| A session starts | The agent sees the branch, what other agents are working on, and where the last session stopped. |
| You ask for something large or unclear | You get a short plan to approve first. Small changes are simply made. |
| The agent writes a stray file | It is refused and sent to `.scratch/`, which git ignores. |
| It wants to destroy work, such as a force push | You are asked. Codex refuses instead, because its hooks cannot ask. |
| It stops after changing files | The quick check runs. If it fails, the agent goes back once. Files that already passed are not checked again. |
| It finishes a task | It uses the result for real, an independent agent reviews the change, and you get evidence for each request, along with what is not proven. |
| You correct it | The lesson becomes a test, a block or a short rule. Outdated rules are found and removed. |

Say "hand off" before you switch sessions or tools, "review this" for an independent review, and "remember this" to keep a lesson. Merging and publishing stay with you or, in a team, with the owner of the module.

## Recommended ways to work

Plain conversation is enough for most tasks. Say what you want and how you will know that it is right. These cases go better with a little more:

| Situation | Do this |
| --- | --- |
| A small, clear task | Ask for it. One session, one task, then start a new one. |
| Something large, or an idea that is still vague | "Interview me first, then give me a plan." Approve the plan before any code. |
| Two unrelated tasks | Two sessions at the same time, each in its own worktree. |
| A large task with independent parts | "Split this between two agents." One coordinates, hands out the parts and checks what comes back. |
| Parts that change the same files | One after another. In parallel they get in each other's way. |
| A risky change: money, security, data, a scientific method | Have it reviewed by a model from another vendor as well. |

More agents are not better. They save time on independent work and give you an independent review, but each one uses quota and produces something you have to judge. Start with two.

## What it adds

```
AGENTS.md                 commands, limits, decisions: what the code does not show
CLAUDE.md                 imports AGENTS.md
.agents/
  harness/                harness.py (status, check, sync, doctor), hook.py, config.json
  skills/                 finish-task, review-change, split-work, hand-off-session, record-lesson
  rules/                  rules for certain files, added as lessons are learned
  handoff/                one short file for each unfinished branch
.claude/ .codex/          the same for each tool: hooks, reviewer, copies of skills and rules
.scratch/                 ignored by git; the only place for temporary files
```

You will mostly edit `AGENTS.md` and `.agents/harness/config.json`:

| Setting | Meaning |
| --- | --- |
| `check.quick`, `check.full` | commands that must pass when an agent stops, and before delivery |
| `check_on_stop` | set to `false` to keep the quick check from running when an agent stops |
| `protected` | files that agents must not edit |
| `ask_before` | commands that need your approval, such as deployments or long computations |
| `clutter`, `clutter_in_root`, `clutter_allowed` | names treated as stray files, and exceptions |

To look for problems in the setup itself, run `python3 .agents/harness/harness.py doctor`.

**Update:** run `python3 install.py <repository>` from a newer version of this project. Files you edited are kept and listed. **Remove:** revert the commit that added it.

## Why it is small

Studies in 2026 found that long, generated instruction files do not make agents better and cost about 20 % more, that agents follow outdated rules even against the code, and that written rules alone do not stop them. So little is written down, what must hold is enforced by scripts, and rules are pruned. The sources, similar projects and what was taken from each are in [docs/research.md](docs/research.md).

## Limits

- The hooks catch mistakes. They are not a sandbox, and a script that an agent writes can get around them.
- Tested in live sessions with Claude Code on Linux. The Codex and Antigravity hooks were tested with the input formats in their documentation, not in live sessions. `doctor` tells you whether the hooks of a tool have ever run.
- On Windows, the Codex and Antigravity hooks need Git Bash or WSL. Windows has not been tested.
- The effect on success rate or cost has not been measured.

MIT license. Before contributing, read [AGENTS.md](AGENTS.md).
