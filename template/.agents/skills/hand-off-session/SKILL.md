---
name: hand-off-session
description: Save the state of unfinished work so that a new session or another agent can continue it, or pick up work from such a file. Use when a session is getting long, when the user wants to switch session or tool, or when starting on a branch that has a handoff.
---

# Hand off a session

There is one file per branch, `.agents/handoff/<branch>.md`, with `/` in the branch name written as `-`. It describes the present and is overwritten each time. History belongs in git.

## Write it

Use at most 60 lines. The next agent has not seen this conversation. Point to files and commits instead of copying them. Leave out secrets.

```
# <what this branch is for>

Updated: <date>, by <tool>

## Goal
What done means, and what is out of scope.

## State
What works, with the command that shows it. What is half done, and in which files.

## Decided
Choices already made and why, including approaches that were tried and rejected.

## Open
Questions for the user. Processes still running, with their logs. Agents and the worktrees they own.

## Next
The first concrete action, specific enough to start immediately.
```

Check each statement under "State" against the files or a command, not from memory. Commit the file together with the work in progress if the user allows commits. Otherwise say that the work is uncommitted and where it is. Something that will still matter after this branch is not handoff material: use `record-lesson`.

## Continue from it

1. Read the handoff, then compare it with `git status`, `git log` and the files it names. The files win over the handoff.
2. Tell the user in a few lines where things stand, what differs from the handoff and what you will do next.
3. Do not reopen what is listed under "Decided" unless you have new evidence.
