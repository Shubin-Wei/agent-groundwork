import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent


def run(*args, cwd, stdin="", ok=True):
    result = subprocess.run([str(arg) for arg in args], cwd=str(cwd), input=stdin.encode(),
                            stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    if ok and result.returncode:
        raise AssertionError("%s\n%s%s" % (args, result.stdout.decode(), result.stderr.decode()))
    return result


class ProjectTest(unittest.TestCase):
    """Each test gets a git repository with one committed file and the harness installed."""

    installed = True

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = (Path(folder.name) / "my project").resolve()
        self.root.mkdir()
        self.git("init", "-q")
        self.git("checkout", "-q", "-b", "main")
        self.git("config", "user.name", "Test")
        self.git("config", "user.email", "test@example.com")
        self.write("src/app.py", "print('hello')\n")
        self.commit()
        if self.installed:
            self.install()
            self.commit()

    def git(self, *args):
        return run("git", *args, cwd=self.root).stdout.decode()

    def write(self, name, text):
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")

    def read(self, name):
        return (self.root / name).read_text(encoding="utf-8")

    def commit(self):
        self.git("add", "-A")
        self.git("commit", "-q", "-m", "change")

    def install(self, *args):
        return run(sys.executable, REPO / "install.py", self.root, *args, cwd=REPO).stdout.decode()

    def configure(self, **changes):
        config = json.loads(self.read(".agents/harness/config.json"))
        config.update(changes)
        self.write(".agents/harness/config.json", json.dumps(config))

    def harness(self, *args, ok=True, cwd=None):
        result = run(sys.executable, self.root / ".agents/harness/harness.py", *args, cwd=cwd or self.root, ok=ok)
        return result.stdout.decode() if ok else (result.returncode, result.stdout.decode())

    def hook(self, tool, event, data, cwd=None):
        data = dict({"cwd": str(cwd or self.root), "session_id": "s", "conversationId": "s"}, **data)
        out = run(sys.executable, self.root / ".agents/harness/hook.py", tool, event, cwd=self.root,
                  stdin=json.dumps(data)).stdout.decode()
        return json.loads(out) if out else {}
