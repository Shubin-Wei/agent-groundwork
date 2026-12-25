# agent-groundwork

Sets up any repository for work with coding agents. If the user wants a repository set up, follow `INIT.md`. The rest of this file is for changing this project itself.

- `template/` is copied into other people's repositories. `template/AGENTS.md` is a template, not an instruction for you.
- Tests: `python3 -m unittest discover -s tests`. One test: `python3 tests/test_hook.py HookTest.test_files`.
- Everything that runs in a user's repository supports Python 3.8, uses only the standard library and works on paths with spaces.
- Do not add an instruction, file or option because it might help. It needs a source in `docs/research.md` or a failure someone has seen. Each one costs every user attention in every session.
- Do not hard-code one tool's behaviour outside `hook.py`, `sync` and `guides/tools.md`.
- Commits follow [Conventional Commits](https://www.conventionalcommits.org/en/v1.0.0/): one purpose each, so that GitHub shows something meaningful next to every file; `type(scope): summary` in the imperative, a body when the reason is not obvious. No attribution to AI tools. Do not rewrite pushed history.
- `README.md` and `README.zh-CN.md` say the same thing. Change both.
