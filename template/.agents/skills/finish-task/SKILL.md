---
name: finish-task
description: Prove that a change works, have it reviewed and report the evidence. Use before telling the user that a feature, fix or refactoring is done, and before asking for a merge. Not for questions or edits to prose.
---

# Finish a task

The person who approves this should be able to decide without reading every line. Give them proof.

1. **Go back to the request.** List each thing that was asked for. For each one, note the command, output or file that shows it is done. If something has no proof, get the proof or mark it as not done.
2. **Use it for real.** Run the changed behaviour the way its user would, with the "Run it for real" command in `AGENTS.md`. Passing tests do not replace this. For a bug, reproduce the original failure first, then show that it is gone.
3. **Look for what you broke.** Find the callers of what you changed and check at least one existing use of each.
4. **Get it reviewed** with the `review-change` skill. Skip this only when no behaviour changed.
5. **Run the full check once:** `python3 .agents/harness/harness.py check full`. Do this after the last edit. If it reports that these files already passed, that counts.
6. **Clean up.** Remove dead code and scratch files from this task. Delete `.agents/handoff/<branch>.md` if the branch is complete. Correct any line in `AGENTS.md` or the README that this change made false.
7. **Report,** in the user's language and briefly:

   - What changed, in one or two sentences.
   - Each request and its proof: the command you ran and the result you saw.
   - One command the user can run to see it.
   - What is not done, not tested or uncertain. Never leave this out. If there is nothing, say so.
   - Review findings that remain open, with your reason.
   - The decision you need, for example whether to merge.

Merging, pushing and publishing need the approval named in `AGENTS.md`.
