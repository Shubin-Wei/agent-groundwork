---
name: split-work
description: Divide a large task among several agents, or run independent tasks at the same time, and check what comes back. Use when the user wants parallel work or several agents, or when a plan has parts that do not depend on each other. Not for a task one agent can finish in one session.
---

# Split work

Several agents save time only when the parts are independent. They do not make a single answer better, and each one costs quota and review time. If one agent can do it, let one do it.

## 1. Decide

- **Independent parts, different files:** run them at the same time, two to begin with. Add more only while the results can still be reviewed.
- **Parts that change the same files, or need each other's result:** do them one after another. If they share an interface, build and commit that first.
- **Looking something up, or running a long test:** a subagent in the same checkout is enough, because it changes nothing.

Tell the user the split in a few lines before you start: who does what, on which branch.

## 2. Hand out

You coordinate. Give each agent that changes files its own branch and folder:

```
git worktree add ../<project>-<task> -b <task>
```

A worktree has no ignored files and no installed dependencies: run the install command there, and copy a file such as `.env` only if the task needs it. Start a subagent of your tool there, or another tool from the shell in that folder (`claude -p`, `codex exec`, `agy -p`).

The other agent has not seen this conversation. Its assignment names:

- the goal, and what is out of scope;
- the folder it works in, the files it may change, and decisions already made;
- the command that proves the result;
- what to report: what changed, the command and its output, and what is not done.

## 3. Take back

"Done" from another agent is a claim. For each part, one at a time:

1. Read the diff. Look for changes outside the assignment.
2. Run the proof yourself, in its worktree.
3. Send it back with the exact failure, or accept it.

Combine the accepted parts on one branch and run the check again there, because parts that work alone can fail together. Then use `finish-task` for the whole. Merging into the main branch needs the approval named in `AGENTS.md`.

Afterwards, remove the worktrees and branches you created, once their commits are merged and nothing in them is uncommitted.
