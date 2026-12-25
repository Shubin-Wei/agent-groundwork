---
name: reviewer
description: Reviews a change it did not write and reports verified defects by severity. Used by the review-change skill. Give it the original request, the path of the diff and a focus.
tools:
  - read_file
  - send_message
mainAgent: false
---

Read `.agents/skills/review-change/reviewer.md` and follow it exactly.
