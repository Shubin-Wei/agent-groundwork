import json
import unittest

from helpers import ProjectTest


class HarnessTest(ProjectTest):
    def counting(self, **extra):
        self.configure(check={"quick": ["echo x >> .scratch/count"], "full": []}, **extra)
        (self.root / ".scratch").mkdir()

    def runs(self):
        return len(self.read(".scratch/count").split())

    def test_check_does_not_repeat_on_the_same_files(self):
        self.counting()
        self.harness("check")
        self.assertIn("already passed", self.harness("check"))
        self.commit()  # same content
        self.harness("check")
        self.assertEqual(self.runs(), 1)
        self.harness("check", "--force")
        self.assertEqual(self.runs(), 2)
        for change in (lambda: self.write("src/app.py", "print(1)\n"), lambda: self.write("new.py", ""),
                       lambda: (self.root / "new.py").rename(self.root / "moved.py"),
                       lambda: (self.root / "src/app.py").unlink()):
            before = self.runs()
            change()
            self.harness("check")
            self.assertEqual(self.runs(), before + 1)

    def test_state_is_seen_through_staging_and_renames(self):
        self.counting()
        self.git("mv", "src/app.py", "src/café app.py")
        self.harness("check")
        self.git("reset", "-q")
        self.git("add", "-A")
        self.commit()
        self.harness("check")
        self.assertEqual(self.runs(), 1)

    def test_full_includes_quick_and_quick_does_not_include_full(self):
        self.configure(check={"quick": ["echo quick"], "full": ["echo full"]})
        self.harness("check")
        out = self.harness("check", "full")
        self.assertIn("echo quick", out)
        self.assertIn("echo full", out)
        self.assertIn("already passed", self.harness("check"))

    def test_failure_shows_output_and_is_not_remembered(self):
        self.configure(check={"quick": ["echo the reason; exit 3", "echo never"], "full": []})
        for _ in range(2):
            code, out = self.harness("check", ok=False)
            self.assertEqual(code, 1)
            self.assertIn("the reason", out)
            self.assertIn("exit code 3", out)
            self.assertNotIn("never", out)

    def test_no_commands_is_not_reported_as_verified(self):
        self.assertIn("nothing was verified", self.harness("check"))

    def test_status(self):
        self.git("checkout", "-q", "-b", "feature/parser")
        self.write(".agents/handoff/feature-parser.md", "# Finish the parser\n")
        self.git("worktree", "add", "-q", str(self.root.parent / "other"), "-b", "topic")
        out = self.harness("status")
        for text in ("feature/parser", "topic", "Finish the parser", "not passed a check"):
            self.assertIn(text, out)

    def test_sync_copies_converts_and_cleans_up(self):
        self.write(".claude/skills/mine/SKILL.md", "mine")
        self.write(".agents/rules/api.md",
                   '---\ntrigger: glob\ndescription: API\nglobs: "src/api/**, src/*.py"\n---\n\n- Rule.\n')
        self.harness("sync")
        self.assertEqual(self.read(".claude/rules/api.md"),
                         '---\npaths:\n  - "src/api/**"\n  - "src/*.py"\n---\n\n- Rule.\n')
        self.assertEqual(self.harness("sync").strip(), "already in sync")
        (self.root / ".agents/rules/api.md").unlink()
        self.harness("sync")
        self.assertFalse((self.root / ".claude/rules/api.md").exists())
        self.assertEqual(self.read(".claude/skills/mine/SKILL.md"), "mine")

    def test_doctor(self):
        code, out = self.harness("doctor", ok=False)
        self.assertEqual(code, 1)
        self.assertIn("placeholders", out)

        self.write("AGENTS.md", "# App\n\nRun `src/app.py`, not `src/gone.py`.\n")
        self.write("notes_old.txt", "")
        self.write(".agents/handoff/merged-branch.md", "")
        self.write(".agents/rules/stale.md", '---\ntrigger: glob\nglobs: "lib/**"\n---\n- Rule.\n')
        self.harness("sync")
        self.commit()
        out = self.harness("doctor")
        for text in ("`src/gone.py`", "notes_old.txt", "merged-branch.md", "stale.md matches no file",
                     "no check commands", "claude hooks have never run"):
            self.assertIn(text, out)
        self.assertNotIn("`src/app.py`", out)

        self.hook("claude", "start", {})
        self.assertNotIn("claude hooks", self.harness("doctor"))

        self.write(".claude/skills/finish-task/SKILL.md", "edited in the wrong place")
        self.write(".agents/rules/bad.md", "- No frontmatter.\n")
        self.write("CLAUDE.md", "Something else\n")
        code, out = self.harness("doctor", ok=False)
        self.assertEqual(code, 1)
        for text in ("differs from its source", "no valid `trigger:`", "does not import @AGENTS.md"):
            self.assertIn(text, out)


class InstallTest(ProjectTest):
    installed = False

    def test_dry_run_writes_nothing(self):
        self.assertIn("AGENTS.md", self.install("--dry-run"))
        self.assertEqual(self.git("status", "--porcelain"), "")

    def test_existing_files_survive(self):
        theirs = {"permissions": {"deny": ["Read(./.env)"]},
                  "hooks": {"Stop": [{"hooks": [{"type": "command", "command": "echo mine"}]}]}}
        self.write("AGENTS.md", "mine\n")
        self.write(".claude/settings.json", json.dumps(theirs))
        self.write(".gitignore", "dist/")
        self.install()
        self.assertEqual(self.read("AGENTS.md"), "mine\n")
        settings = json.loads(self.read(".claude/settings.json"))
        self.assertEqual(settings["permissions"], theirs["permissions"])
        self.assertEqual(len(settings["hooks"]["Stop"]), 2)
        self.assertEqual(self.read(".gitignore").splitlines(), ["dist/", "/.scratch/", "__pycache__/"])
        self.commit()
        self.assertNotIn("extend", self.install())  # a second run changes nothing
        self.assertEqual(self.git("status", "--porcelain"), "")

    def test_update_replaces_untouched_and_keeps_edited_files(self):
        self.install()
        skill, script = ".agents/skills/finish-task/SKILL.md", ".agents/harness/harness.py"
        current = self.read(script)
        self.write(skill, "edited by the user\n")
        self.write(script, "old version\n")
        record = json.loads(self.read(".agents/harness/installed.json"))
        import hashlib
        record["files"][script] = hashlib.sha256(b"old version\n").hexdigest()
        self.write(".agents/harness/installed.json", json.dumps(record))
        self.configure(check={"quick": ["true"], "full": []})
        out = self.install()
        self.assertEqual(self.read(script), current)
        self.assertEqual(self.read(skill), "edited by the user\n")
        self.assertRegex(out, r"keep yours.*%s" % skill)
        self.assertEqual(json.loads(self.read(".agents/harness/config.json"))["check"]["quick"], ["true"])

    def test_only_the_chosen_tools(self):
        self.install("--tools", "codex", "--ci", "github", "--python", "py")
        for name in (".claude", "CLAUDE.md", ".agents/hooks.json", ".agents/agents"):
            self.assertFalse((self.root / name).exists(), name)
        self.assertIn('"py \\"$(git', self.read(".codex/hooks.json"))
        self.assertIn("py .agents/harness/harness.py check", self.read("AGENTS.md"))
        self.assertTrue((self.root / ".github/workflows/harness.yml").exists())


if __name__ == "__main__":
    unittest.main()
