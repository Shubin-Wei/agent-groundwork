# How to prove that a change works

Unit tests show that parts behave as their author expected. Someone also has to use the result. Choose what fits the project and write it as "Run it for real" in `AGENTS.md`: a command, and what a correct result looks like.

| Project | Run it for real | Often missed |
| --- | --- | --- |
| Web application | Start it and walk through the changed page in a real browser (Playwright or the tool's browser), including an error case. Look at the screenshot and the console. | Empty, loading and error states; small screens |
| Service or API | Start it with its real dependencies in containers, send requests, check the response and the stored data | Migrations from the previous version, permissions, repeated requests |
| Mobile application | Install it on a device or emulator and walk through the changed screen. Keep a screenshot and the log. | Rotation, no network, denied permissions, upgrading an old installation |
| Command-line tool or library | Install it into a clean environment and run the examples from the documentation exactly as written | Packaging, the oldest supported version, exit codes |
| Desktop application or plugin | Build it, start it in the host application and use the changed function | Paths with spaces, a second operating system |
| Research and numerical code | Run a small case with a known answer: an analytical solution, a published benchmark or synthetic data. State the tolerance and where it comes from. | Units, coordinate systems, sign conventions, random seeds, silent NaN |
| Data pipeline | Run it on a small sample. Compare row counts, keys and value ranges with the source. | Duplicates, time zones, running it twice |
| Machine learning | Overfit one small batch, then run a short training and evaluation from start to finish | Leakage between training and test data, seeds, mismatched shapes that broadcast |
| Infrastructure | Show the plan or diff, then apply it to a test environment | Rollback, drift from the real state |

## Quick and full

- **Quick** runs often, so it should finish in about a minute. If it takes longer, move tests to full until it does.
- **Full** runs once before delivery and in CI.
- **Expensive runs**, such as full training, large data or paid services, belong in neither. Put them in `ask_before`, and give agents a small version to run instead.

Do not compare with "what the program printed last time" unless someone has confirmed that the old output was correct.
