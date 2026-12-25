import json
import tempfile
import unittest

from helpers import ProjectTest, run


def shell(tool, command):
    if tool == "antigravity":
        return {"toolCall": {"name": "run_command", "args": {"CommandLine": command}}}
    return {"tool_name": "Bash", "tool_input": {"command": command}}


def write(tool, path):
    if tool == "antigravity":
        return {"toolCall": {"name": "write_file", "args": {"Path": path, "Content": "x"}}}
    if tool == "codex":
        return {"tool_name": "apply_patch",
                "tool_input": {"command": "*** Begin Patch\n*** Add File: %s\n+x\n*** End Patch" % path}}
    return {"tool_name": "Write", "tool_input": {"file_path": path, "content": "x"}}


class HookTest(ProjectTest):
    def decide(self, tool, data):
        answer = self.hook(tool, "pre", data)
        if tool == "antigravity":
            return answer["decision"]
        return answer.get("hookSpecificOutput", {}).get("permissionDecision", "allow")

    def test_files(self):
        self.configure(protected=["data/raw/**", "src/gen/*.py"], clutter_allowed=["docs/debug_guide.md"])
        self.write("src/debug_old.py", "")
        cases = {
            "debug_x.py": "deny", "src/tmp_check.py": "deny", "app.log": "deny", "SUMMARY.md": "deny",
            "src/api copy.py": "deny", "data/raw/a/b.csv": "deny", "src/gen/client.py": "deny",
            ".scratch/debug_x.py": "allow", "src/new.py": "allow", "tests/test_app.py": "allow",
            "README.md": "allow", "docs/plan.md": "allow", "docs/debug_guide.md": "allow",
            "src/debug_old.py": "allow",  # exists already
            "../elsewhere/debug_x.py": "allow",
        }
        for tool in ("claude", "codex", "antigravity"):
            for path, expected in cases.items():
                with self.subTest(tool=tool, path=path):
                    self.assertEqual(self.decide(tool, write(tool, path)), expected)

    def test_antigravity_reading_is_not_writing(self):
        data = {"toolCall": {"name": "read_file", "args": {"Path": "debug_missing.py"}}}
        self.assertEqual(self.decide("antigravity", data), "allow")

    def test_commands(self):
        self.write(".gitignore", "/.scratch/\nbuild/\n")
        self.configure(ask_before=[r"^make deploy\b", r"train\.py.*--full"])
        temporary = tempfile.gettempdir() + "/something"
        ask = ["git push --force", "git push -f origin main", "git push origin +main", "git reset --hard HEAD~1",
               "git clean -fd", "git checkout .", "git checkout -- .", "git restore .", "git branch -D topic",
               "git stash drop", "git commit --no-verify -m x", "git -C sub reset --hard", "rm -rf src", "rm -r .",
               "rm -rf .git", "rm -rf ~/data", "rm -rf $DIR", "cd src && rm -rf ../src", "cd src && rm -rf api", "bash -c 'git reset --hard'",
               "FOO=1 sudo rm -rf src", "make deploy", "python train.py --data x --full", "ls\ngit clean -f"]
        allow = ["git push", "git push -u origin topic", "git reset HEAD a.py", "git clean -nd", "git checkout main",
                 "git restore --staged .", "git branch -d topic", "git stash", "rm a.py", "rm -rf build", "cd src && rm -rf ../build",
                 "rm -rf .scratch/x", "rm -rf " + temporary, "make docs",
                 "python train.py", "grep 'git reset --hard' notes", "echo 'rm -rf src'",
                 "git commit -m 'explain git push --force'", "cat <<'EOF'\nit's fine\nEOF"]
        for command in ask:
            with self.subTest(command=command):
                self.assertEqual(self.decide("claude", shell("claude", command)), "ask")
        for command in allow:
            with self.subTest(command=command):
                self.assertEqual(self.decide("claude", shell("claude", command)), "allow")
        self.assertEqual(self.decide("antigravity", shell("antigravity", ask[0])), "ask")
        self.assertEqual(self.decide("codex", shell("codex", ask[0])), "deny")

    def test_start_shows_handoff(self):
        self.write(".agents/handoff/main.md", "# Finish the parser\n")
        text = self.hook("claude", "start", {})["hookSpecificOutput"]["additionalContext"]
        self.assertIn("Finish the parser", text)
        steps = self.hook("antigravity", "start", {})["injectSteps"]
        self.assertIn("Finish the parser", steps[0]["systemMessage"]["systemMessage"])

    def test_stop_sends_back_for_new_scratch_files_only(self):
        self.write("old.log", "")
        self.hook("claude", "start", {})
        self.assertEqual(self.hook("claude", "stop", {}), {})
        self.write("new.log", "")
        answer = self.hook("claude", "stop", {})
        self.assertEqual(answer["decision"], "block")
        self.assertIn("new.log", answer["reason"])
        self.assertNotIn("old.log", answer["reason"])
        self.assertEqual(self.hook("claude", "stop", {"stop_hook_active": True}), {})
        self.assertEqual(self.hook("codex", "stop", {})["decision"], "block")
        self.assertEqual(self.hook("antigravity", "stop", {})["decision"], "continue")
        self.assertEqual(self.hook("antigravity", "stop", {"continuationActive": True}), {})

    def test_stop_runs_the_quick_check_only_after_changes(self):
        self.configure(check={"quick": ["echo x >> .scratch/count; test ! -e src/broken.py"], "full": []})
        runs = lambda: len(self.read(".scratch/count").split()) if (self.root / ".scratch/count").exists() else 0
        self.hook("claude", "start", {})
        self.assertEqual(self.hook("claude", "stop", {}), {})
        self.assertEqual(runs(), 0)  # nothing changed in this session
        self.write("src/app.py", "print('bye')\n")
        self.assertEqual(self.hook("claude", "stop", {}), {})
        self.assertEqual(self.hook("claude", "stop", {}), {})
        self.assertEqual(runs(), 1)  # the second stop saw the same files
        self.write("src/broken.py", "")
        self.assertIn("quick check fails", self.hook("claude", "stop", {})["reason"])
        self.assertEqual(self.hook("claude", "stop", {"background_tasks": [{"id": "1"}]}), {})

    def test_works_from_subfolder_and_worktree(self):
        answer = self.hook("claude", "pre", write("claude", "debug_x.py"), cwd=self.root / "src")
        self.assertIn("src/debug_x.py", answer["hookSpecificOutput"]["permissionDecisionReason"])
        other = self.root.parent / "other"
        self.git("worktree", "add", "-q", str(other), "-b", "topic")
        # Claude Code starts the hook of the main checkout with the worktree as cwd.
        self.hook("claude", "start", {}, cwd=other)
        (other / "new.log").write_text("")
        self.assertIn("new.log", self.hook("claude", "stop", {}, cwd=other)["reason"])
        self.assertEqual(self.hook("claude", "stop", {}), {})

    def test_relative_and_symlinked_paths(self):
        self.assertIn("deny", json.dumps(self.hook("claude", "pre", write("claude", "debug_x.py"), cwd=".")))
        link = self.root.parent / "link"
        link.symlink_to(self.root)
        self.assertIn("deny", json.dumps(self.hook("claude", "pre", write("claude", str(link / "debug_x.py")))))
        self.configure(protected=["data/**"])
        outside = self.root.parent / "storage"
        outside.mkdir()
        (self.root / "data").symlink_to(outside)
        self.assertIn("deny", json.dumps(self.hook("claude", "pre", write("claude", "data/raw.csv"))))

    def test_silent_outside_a_project_with_the_harness(self):
        with tempfile.TemporaryDirectory() as folder:
            self.assertEqual(self.hook("claude", "pre", write("claude", "debug_x.py"), cwd=folder), {})

    def test_registered_commands_run(self):
        event = json.dumps({"cwd": str(self.root), **write("codex", "debug_x.py")})
        for name, folder in ((".codex/hooks.json", "src"), (".agents/hooks.json", ".agents")):
            settings = json.loads(self.read(name))
            entry = (settings.get("hooks") or settings.get("agent-harness"))["PreToolUse"][0]
            command = entry["hooks"][0]["command"].replace("antigravity", "codex")
            out = run("sh", "-c", command, cwd=self.root / folder, stdin=event).stdout.decode()
            self.assertIn('"deny"', out)


if __name__ == "__main__":
    unittest.main()
