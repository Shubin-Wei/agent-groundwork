# What each tool reads

`AGENTS.md` and `.agents/` are the source. The rest are adapters.

| | Claude Code | Codex | Antigravity |
| --- | --- | --- | --- |
| Main instructions | `CLAUDE.md`, which imports `AGENTS.md` | `AGENTS.md` | `AGENTS.md` |
| Rules for certain files | `.claude/rules/` (copied by `sync`) | not supported, see below | `.agents/rules/` |
| Skills | `.claude/skills/` (copied by `sync`) | `.agents/skills/` | `.agents/skills/` |
| Reviewer | `.claude/agents/reviewer.md` | `.codex/agents/reviewer.toml` | `.agents/agents/reviewer.md` |
| Hooks | `.claude/settings.json` | `.codex/hooks.json` | `.agents/hooks.json` |
| Before hooks run | trust the folder | trust the project, then review the hooks with `/hooks` | trust the folder |
| Asking a person from a hook | yes | no: the call is refused, and the user runs the command | yes |
| Reviewer cannot write | enforced by its tool list | only instructed; start the session read-only to enforce it | limited by its tool list |

- **Edit under `.agents/`, never the copies under `.claude/`.** The copies are committed, so they work after a clone and on Windows, where symlinks often do not. The Stop hook runs `sync`, and `doctor` reports a difference.
- **Codex and rules.** If the user works with Codex and there are files in `.agents/rules/`, add this line to `AGENTS.md`: "Before editing a file, read the rules in `.agents/rules/` whose `globs` match it."
- **Windows.** Install with `--python python` or `--python py` if `python3` does not exist. The Codex and Antigravity hooks use `$(git rev-parse --show-toplevel)`, so they need a POSIX shell such as Git Bash or WSL. The Claude Code hooks do not.
- **Another tool.** Most read `AGENTS.md`. Without hooks, the written limits and CI still apply.
