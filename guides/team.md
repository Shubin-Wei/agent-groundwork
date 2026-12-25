# Who approves

An agent can write, test and review. A person decides whether a change is accepted, and that person needs little to read: the evidence from `finish-task`, the open findings and the parts of the diff that carry risk.

## Working alone

You own every module. Approve the plan for larger changes and make the merge yourself. GitHub does not let you approve your own pull request, so do not require an approval on a repository with one person: you would lock yourself out. Require the CI check to pass instead.

## Working in a team

1. **Owners.** Add `.github/CODEOWNERS` (GitLab: `.gitlab/CODEOWNERS`) with the real owners the user named. Never invent names. The last matching line wins.

   ```
   *                 @org/maintainers
   /src/payments/    @alice
   /AGENTS.md        @org/maintainers
   /.agents/         @org/maintainers
   /.claude/         @org/maintainers
   /.codex/          @org/maintainers
   ```

   The rules and hooks have owners too, because they change how every agent behaves.
2. **Branch protection.** `CODEOWNERS` only requests a review. A person with admin rights has to turn on the rule that requires approval from code owners and a passing `harness` check. Tell the user; do not change repository settings yourself.
3. **CI.** Install with `--ci github` or `--ci gitlab`, then add the steps that install the dependencies.
4. **Pull requests.** Put the report from `finish-task` in the description. Keep them small: review time, not writing time, is what holds teams up.
5. **Lessons** go through pull requests like code. Personal preferences stay out of the repository, in `~/.claude/CLAUDE.md`, `~/.codex/AGENTS.md` or `~/.gemini/AGENTS.md`.
