---
name: review-change
description: Have a change reviewed by agents that did not write it, with findings ranked by severity and checked before they are reported. Use before delivery or merge, or when the user asks for a review of a branch, a diff or uncommitted changes.
---

# Review a change

The author is a poor judge of their own work, so the review runs in a fresh context. The author coordinates and fixes; reviewers only read.

## 1. Prepare

Write the change to a file so that reviewers need no write access:

```
git add -N .
git diff $(git merge-base HEAD <main branch>) > .scratch/review.diff
```

Collect the original request and the approved plan, if there is one. Do not pass on your reasoning or your opinion of the change.

## 2. Choose reviewers by risk

- **Ordinary change:** one reviewer.
- **High risk** (security, money, stored data, concurrency, public interfaces, numerical or scientific methods, or a large diff): three reviewers in parallel, one for each focus:
  - *Requirement:* does it do what was asked, completely, without breaking existing behaviour?
  - *Failure:* wrong input, partial failure, races, permissions, units, silent wrong results.
  - *Design:* does it fit the existing structure, duplicate something, or add complexity that is not needed?

Start the `reviewer` agent in your tool. If the tool cannot start agents, open a new session and tell it to follow `.agents/skills/review-change/reviewer.md`. A reviewer from another vendor's model is a good choice for high-risk changes. Give each one the request, the path of the diff and its focus.

## 3. Check every finding

Before accepting a finding, confirm it yourself: reproduce it, or trace the exact path in the code. Drop what you cannot confirm, and say how many you dropped.

## 4. Act

- **Blocker** (wrong result, lost data, security hole, unmet request, broken existing use): fix it.
- **Major** (will cause a failure in realistic use): fix it, or the owner accepts it explicitly.
- **Minor** (real, but nothing fails): list it. Do not fix it as part of this change.

After fixing blockers or major findings, run one more review on the new changes only. After two rounds, stop and take what is still open to the user.

A review never approves a merge. A person does.
