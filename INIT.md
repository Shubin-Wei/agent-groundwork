# Set up a repository for work with coding agents

You are an agent. A user has asked you to set up a repository with this project. Follow this file. Talk to the user in their language.

The aim is a repository where agents know how to prove their work, do not repeat mistakes, and leave decisions to a person. The aim is not a large set of documents: instruction files that repeat what the code shows make agents slower without making them better. Install what this project needs and leave out the rest.

`GROUNDWORK` below is the folder that contains this file. If you were given a URL, clone it into a temporary folder outside the target repository first.

## 1. Look, change nothing

Find out:

- Whether this is a **new project** (little or no code) or an **existing** one. Then read `guides/new-project.md` or `guides/existing-project.md`.
- Which tools the user works with: Claude Code, Codex, Antigravity. Read `guides/tools.md`.
- What kind of project it is and how its results can be proved. Read `guides/verification.md`.
- Which instructions, checks, hooks and CI already exist. Those stay unless the user agrees to change them.

In an existing project, **run** the install, test and start commands you find. Only a command you have seen work goes into `AGENTS.md`. Ask first if a command could be expensive, change data or reach an outside service.

If the folder is not a git repository, ask whether you may run `git init`. If there are uncommitted changes, leave them alone and say so.

## 2. Ask what only the user knows

Ask at most four questions, together, each with your suggested answer. Do not ask what you can find out. Usually these matter:

- What is the project for, and what is the next goal?
- Which result would convince you that a change works?
- What must never be changed or started without you? Data, releases, expensive runs, production.
- Do you work alone, or do modules have owners who approve changes? For teams, read `guides/team.md`.

## 3. Propose, then wait

Run `python3 GROUNDWORK/install.py <repository> --dry-run`, with `--tools` naming only the tools they use. Show the user on one screen:

- what will be added, and which existing files will be extended;
- the check commands, quick and full, and how long each took;
- what will be blocked, and what will need their approval;
- in an existing project: conflicts with existing instructions, and the list of suspected leftover files;
- what you decided to leave out, and why.

Write nothing until the user agrees.

## 4. Install

1. Create a branch for the setup, unless the repository has no commits yet.
2. Run the installer without `--dry-run`.
3. Fill in `.agents/harness/config.json`:
   - `check.quick`: commands that together finish in about a minute, such as lint, types and fast tests. They run when an agent stops after changing files.
   - `check.full`: everything else that has to pass before delivery. `check full` runs the quick commands too, so do not list them twice.
   - `protected`: files agents must not edit, such as raw data, generated code or applied migrations.
   - `ask_before`: regular expressions for commands that need a person, such as deployments or long computations. Each one is searched in every single command of a shell line, so start it with `^`, for example `^make deploy\\b`. Otherwise it also stops commands that only mention the text.
   - `clutter`: remove patterns that match real files of this project.
4. Fill in `AGENTS.md`. Replace every `{{placeholder}}` or delete its line. Leave out anything an agent finds by reading the code: folder layout, frameworks, style that the linter enforces. If the file existed before, keep its content and merge in the missing sections.
5. Add a file to `.agents/rules/` only for something you learned in step 1 or 2 that affects certain files. Having none is fine. The format is in the `record-lesson` skill. Then run `python3 .agents/harness/harness.py sync`.

## 5. Prove it

Run these in the target repository and fix what fails:

1. `python3 .agents/harness/harness.py doctor` reports no errors.
2. `python3 .agents/harness/harness.py check full` passes. If it failed before the setup too, do not hide that: leave the failing command out of `check`, and tell the user what fails.
3. Break something the quick check should catch, confirm that `check` fails, and undo it. A check that cannot fail proves nothing.
4. Test a hook directly. The answer must contain `deny`:

   ```
   echo '{"cwd":".","tool_name":"Write","tool_input":{"file_path":"debug_x.py"}}' | python3 .agents/harness/hook.py claude pre
   ```

## 6. Report

Tell the user, briefly:

- what was installed, and the results from step 5;
- that they should start a new session, so that the agent reads the new instructions, and that Codex and Antigravity do not run the hooks until the user has trusted them. Afterwards `doctor` shows whether the hooks of each tool have run;
- how to use it: describe the task as usual. Then name the two or three ways of working from "Recommended ways to work" in `GROUNDWORK/README.md` that suit this project, with an example from it. Do not recite the whole table. Three phrases are worth knowing: "hand off" before switching sessions, "review this" for an independent review, and "remember this" for a lesson;
- what you left out, and what you could not verify.

Leave the setup uncommitted for review, or commit it on the setup branch if they agree: `chore: set up the agent harness`, and separately `chore: remove leftover files`. Do not push.
