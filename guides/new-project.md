# A new project

The first working version sets the pattern that agents copy from then on. Get a small, complete path working before anything broad.

1. **Goal.** Write down in the README what the project does, for whom, what it does not do, and how you will know that the first version works. If the user has only a rough idea, interview them until you could write this.
2. **Stack.** If the user has no preference, suggest one common, well-documented option and say why. Do not present a survey.
3. **Smallest complete path.** Build one real use from input to output, together with a test and the command that runs it. For a web application that is one page that stores and shows one thing. For a data tool it is one small input file with a known result.
4. **Checks.** Set up the formatter, linter, types and tests that are usual for the stack, with their default settings. Put them in `check`. Add CI if there is a remote.
5. Continue with step 4 of `INIT.md`. "Not visible in the code" in `AGENTS.md` starts out empty: delete the section. The `record-lesson` skill adds it back when there is something to say.

Do not create empty folders, architecture documents or interfaces for later. Add them when there is something to put in them.
