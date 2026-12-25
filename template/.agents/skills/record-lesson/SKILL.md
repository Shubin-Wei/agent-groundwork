---
name: record-lesson
description: Turn a correction or a costly surprise into something that prevents it next time, and prune rules that no longer earn their place. Use when the user corrects you, when a review finds a real defect, when time was lost to something undocumented, or when asked to clean up the project's rules.
---

# Record a lesson

Every rule costs attention in every later session, and an outdated rule is worse than none, because agents follow it even against the code. Write little and keep it true.

## Is it worth keeping?

Yes, if the user asked for it to be remembered, or if a new agent reading only the repository would probably repeat the mistake. No, if the code, a test or the documentation already shows it, or if it matters only to this task. When it is no, write nothing.

## Use the strongest form that fits

1. **A check that fails:** a test, a type, a lint rule. It cannot be forgotten.
2. **A block:** `protected` or `ask_before` in `.agents/harness/config.json`, for things that must never happen without a person.
3. **A rule for certain files:** `.agents/rules/<topic>.md`, loaded only when matching files are touched.
4. **A line in `AGENTS.md`,** only if it applies to nearly every task.

A rule file looks like this:

```
---
trigger: glob
description: One line saying what this covers
globs: "src/api/**, tests/api/**"
---

- Do not parse dates by hand; use `src/time.py`. Local formats broke imports from other time zones.
```

Say what not to do, what to do instead and why, in one line. Name real files. Do not write general advice such as "write clean code".

Then run `python3 .agents/harness/harness.py sync`, so that Claude Code gets its copy.

## Prune each time

- First look for an existing rule on the same subject and change that one.
- If a check now covers a rule, delete the rule.
- Run `python3 .agents/harness/harness.py doctor`. Correct or delete rules that point to missing files or match nothing.
- Keep a rule file under 40 lines and `AGENTS.md` under 150.

You may add, merge and delete rules yourself. "Decided by the owner" in `AGENTS.md`, and any existing `protected` or `ask_before` entry, change only with the owner's approval. Tell the user in one line what you changed.
