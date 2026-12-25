#!/usr/bin/env python3
"""Project harness for coding agents. Python 3.8+, standard library only.

  harness.py status          where this checkout stands: branch, worktrees, handoff, last check
  harness.py check [quick]   run the quick checks in config.json
  harness.py check full      run the quick and full checks
  harness.py sync            copy .agents/skills and .agents/rules to where Claude Code reads them
  harness.py doctor          find what is broken or out of date in the harness itself

`check` remembers the last state of the files that passed and does not run again
on the same state. Use --force after changing something git cannot see, such as
an installed dependency.
"""
import argparse
import fnmatch
import hashlib
import json
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

HASH_LIMIT = 5_000_000  # larger files are identified by size and mtime
AGENTS_MD_MAX_LINES = 150
HANDOFF_MAX_LINES = 80


def git(root, *args):
    result = subprocess.run(["git", "-C", str(root), *args], stdout=subprocess.PIPE,
                            stderr=subprocess.DEVNULL)
    return result.stdout.decode("utf-8", "replace") if result.returncode == 0 else ""


def find_root(start="."):
    top = git(start, "rev-parse", "--show-toplevel").strip()
    return Path(top) if top else None


def load_config(root):
    return json.loads((root / ".agents/harness/config.json").read_text(encoding="utf-8"))


# --- state kept inside .git, separate for every worktree ---------------------

def state_file(root, name):
    folder = Path(git(root, "rev-parse", "--absolute-git-dir").strip()) / "agent-harness"
    folder.mkdir(exist_ok=True)
    return folder / name


def read_state(root, name):
    path = state_file(root, name)
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}


def write_state(root, name, data):
    state_file(root, name).write_text(json.dumps(data), encoding="utf-8")


# --- what changed ------------------------------------------------------------

def changed_files(root):
    """{path: status} for everything that differs from HEAD, untracked files included."""
    entries = git(root, "status", "--porcelain", "-z", "--untracked-files=all").split("\0")
    changed, i = {}, 0
    while i < len(entries):
        entry = entries[i]
        i += 1
        if not entry:
            continue
        status, path = entry[:2], entry[3:]
        changed[path] = status
        if "R" in status or "C" in status:  # the next entry is the old name
            if "R" in status:
                changed[entries[i]] = " D"
            i += 1
    return changed


def fingerprint(root):
    """Identify the content of the working tree. Staging or committing does not change it."""
    files = {}
    for line in git(root, "ls-files", "-s", "-z").split("\0"):
        if line:
            meta, path = line.split("\t", 1)
            files[path] = meta.split()[1]
    small = []
    for path in changed_files(root):
        file = root / path
        if not file.is_file():
            files.pop(path, None)
        elif file.stat().st_size > HASH_LIMIT:
            files[path] = "%d-%d" % (file.stat().st_size, file.stat().st_mtime_ns)
        else:
            small.append(path)
    if small:
        result = subprocess.run(["git", "-C", str(root), "hash-object", "--stdin-paths"],
                                input="\n".join(small).encode(), stdout=subprocess.PIPE)
        files.update(zip(small, result.stdout.decode().split()))
    return hashlib.sha1(json.dumps(sorted(files.items())).encode()).hexdigest()


def is_clutter(path, config):
    name = Path(path).name.lower()
    if path.startswith((config["scratch"].rstrip("/") + "/", ".agents/", ".git/")):
        return False
    if any(fnmatch.fnmatch(path, pattern) for pattern in config["clutter_allowed"]):
        return False
    patterns = config["clutter"] + ([] if "/" in path else config["clutter_in_root"])
    return any(fnmatch.fnmatch(name, pattern.lower()) for pattern in patterns)


def new_clutter(root, config):
    return sorted(path for path, status in changed_files(root).items()
                  if status == "??" and is_clutter(path, config))


# --- check -------------------------------------------------------------------

def run_checks(root, config, level, force=False):
    """Return (passed, report)."""
    before = fingerprint(root)
    passed = read_state(root, "passed.json")
    if not force and before in (passed.get(level), passed.get("full")):
        return True, "%s check: these files already passed at %s; not run again (--force to run)" % (
            level, passed["time"])
    commands = config["check"]["quick"] + (config["check"]["full"] if level == "full" else [])
    if not commands:
        return True, "%s check: no commands in .agents/harness/config.json, so nothing was verified" % level
    logs = root / config["scratch"] / "check"
    logs.mkdir(parents=True, exist_ok=True)
    report = []
    for number, command in enumerate(commands, 1):
        started = time.time()
        log = logs / ("%d.log" % number)
        with log.open("wb") as stream:
            code = subprocess.run(command, shell=True, cwd=str(root), stdin=subprocess.DEVNULL,
                                  stdout=stream, stderr=subprocess.STDOUT).returncode
        report.append("%s  %s  (%.1f s)" % ("ok  " if code == 0 else "FAIL", command, time.time() - started))
        if code:
            tail = log.read_text(encoding="utf-8", errors="replace").splitlines()[-40:]
            report += ["exit code %d, full output in %s" % (code, log.relative_to(root)), *tail]
            return False, "\n".join(report)
    # A command may rewrite files (a formatter): what passed is the state it left behind.
    passed.update({level: fingerprint(root), "time": time.strftime("%Y-%m-%d %H:%M")})
    write_state(root, "passed.json", passed)
    return True, "\n".join(report)


# --- status ------------------------------------------------------------------

def handoff_path(root, branch):
    return root / ".agents/handoff" / (branch.replace("/", "-") + ".md")


def worktrees(root):
    found = []
    for block in git(root, "worktree", "list", "--porcelain").strip().split("\n\n"):
        fields = dict(line.partition(" ")[::2] for line in block.splitlines())
        branch = fields.get("branch", "").replace("refs/heads/", "") or "(detached)"
        found.append((Path(fields["worktree"]), branch))
    return found


def status(root, config):
    branch = git(root, "branch", "--show-current").strip() or "(detached)"
    lines = ["Branch %s, %d uncommitted file(s)." % (branch, len(changed_files(root)))]
    others = [(path, name) for path, name in worktrees(root) if path != root]
    if others:
        lines.append("Other worktrees (another agent may be working there):")
        lines += ["  %s  %s" % (name, path) for path, name in others]
    passed = read_state(root, "passed.json")
    current = fingerprint(root)
    levels = [level for level in ("full", "quick") if passed.get(level) == current]
    lines.append("These files passed the %s check at %s." % (levels[0], passed["time"]) if levels
                 else "These files have not passed a check yet.")
    handoff = handoff_path(root, branch)
    if handoff.exists():
        text = handoff.read_text(encoding="utf-8").splitlines()[:HANDOFF_MAX_LINES]
        lines += ["", "Handoff left on this branch (%s):" % handoff.relative_to(root).as_posix(), *text]
    return "\n".join(lines)


# --- sync --------------------------------------------------------------------

def rule_globs(text):
    match = re.search(r"^globs?:\s*[\"']?(.+?)[\"']?\s*$", text, re.M)
    return [glob.strip() for glob in match.group(1).split(",")] if match else []


def claude_rule(text):
    """Antigravity reads `globs: "a, b"`; Claude Code reads a `paths:` list."""
    body = re.sub(r"\A---\n.*?\n---\n", "", text, flags=re.S)
    globs = rule_globs(text)
    if not globs:
        return body
    return "---\npaths:\n%s\n---\n%s" % ("\n".join('  - "%s"' % glob for glob in globs), body)


def synced_files(root):
    """{destination: content} for every copy Claude Code needs."""
    files = {}
    for source in sorted((root / ".agents/skills").rglob("*")):
        if source.is_file():
            files[root / ".claude/skills" / source.relative_to(root / ".agents/skills")] = source.read_bytes()
    for source in sorted((root / ".agents/rules").glob("*.md")):
        files[root / ".claude/rules" / source.name] = claude_rule(source.read_text(encoding="utf-8")).encode()
    return files


def sync(root, write=True):
    """Bring the copies up to date. Return the paths that were out of date.

    copies.json lists the copies, so removing a source removes its copy, and a
    skill or rule that only exists under .claude/ is never touched.
    """
    if not (root / ".claude").is_dir():
        return []
    wanted = synced_files(root)
    listing = root / ".agents/harness/copies.json"
    known = json.loads(listing.read_text(encoding="utf-8")) if listing.exists() else []
    names = sorted(path.relative_to(root).as_posix() for path in wanted)
    stale = [root / name for name in known if name not in names and (root / name).exists()]
    outdated = [path for path, content in wanted.items()
                if not path.exists() or path.read_bytes() != content]
    if write:
        for path in stale:
            path.unlink()
        for path in outdated:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(wanted[path])
        if names != known:
            listing.write_text(json.dumps(names, indent=1) + "\n", encoding="utf-8")
    return sorted(path.relative_to(root).as_posix() for path in outdated + stale)


# --- doctor ------------------------------------------------------------------

def missing_paths(root, text):
    """Paths written as `src/thing.py` that do not exist."""
    missing = []
    for token in re.findall(r"`([^`\s]+/[^`\s]*)`", text):
        if re.search(r"[*<>{}$|:@~]", token) or token.startswith(("/", "-", "origin/")):
            continue
        if not (root / token).exists():
            missing.append(token)
    return missing


def doctor(root, config):
    """Return (errors, warnings)."""
    errors, warnings = [], []
    tracked = [path for path in git(root, "ls-files", "-z").split("\0") if path]
    agents_md = root / "AGENTS.md"
    if not agents_md.exists():
        errors.append("AGENTS.md is missing")
    else:
        text = agents_md.read_text(encoding="utf-8")
        if "{{" in text:
            errors.append("AGENTS.md still has {{placeholders}} to fill in")
        if len(text.splitlines()) > AGENTS_MD_MAX_LINES:
            warnings.append("AGENTS.md has more than %d lines: remove what the code already shows"
                            % AGENTS_MD_MAX_LINES)
        warnings += ["AGENTS.md mentions `%s`, which does not exist" % path
                     for path in missing_paths(root, text)
                     if not path.startswith(config["scratch"].rstrip("/") + "/")
                     and path != ".agents/handoff/"]
    claude_md = root / "CLAUDE.md"
    if claude_md.exists() and not claude_md.is_symlink() and "@AGENTS.md" not in claude_md.read_text(encoding="utf-8"):
        errors.append("CLAUDE.md does not import @AGENTS.md, so Claude Code does not read AGENTS.md")
    if not config["check"]["quick"] and not config["check"]["full"]:
        warnings.append("config.json has no check commands: nothing verifies the work")
    errors += ["%s differs from its source under .agents/: run `harness.py sync`" % path
               for path in sync(root, write=False)]
    for rule in sorted((root / ".agents/rules").glob("*.md")):
        text = rule.read_text(encoding="utf-8")
        name = rule.relative_to(root).as_posix()
        if not re.search(r"\A---\n(?:.*\n)*?trigger: (always_on|model_decision|glob|manual)\n", text):
            errors.append("%s has no valid `trigger:`, so Antigravity ignores it" % name)
        globs = rule_globs(text)
        if globs and not any(matches(path, glob) for path in tracked for glob in globs):
            warnings.append("%s matches no file any more: update or delete it" % name)
        warnings += ["%s mentions `%s`, which does not exist" % (name, path)
                     for path in missing_paths(root, text)]
    branches = {name.replace("/", "-") for name in
                git(root, "for-each-ref", "--format=%(refname:short)", "refs/heads").split()}
    warnings += ["%s: that branch is gone, delete the handoff" % path.relative_to(root).as_posix()
                 for path in sorted((root / ".agents/handoff").glob("*.md")) if path.stem not in branches]
    warnings += ["%s looks like a leftover file" % path for path in tracked if is_clutter(path, config)]
    fired = read_state(root, "fired.json")
    for tool, hooks in (("claude", ".claude/settings.json"), ("codex", ".codex/hooks.json"),
                        ("antigravity", ".agents/hooks.json")):
        path = root / hooks
        if path.exists() and "harness/hook.py" in path.read_text(encoding="utf-8") and tool not in fired:
            warnings.append("the %s hooks have never run in this checkout: open the project in that tool "
                            "once and trust its hooks" % tool)
    return errors, warnings


def matches(path, glob):
    """Glob match where `**/` also matches no directory at all."""
    pattern = re.escape(glob).replace(r"\*\*/", "(?:.*/)?").replace(r"\*\*", ".*")
    pattern = pattern.replace(r"\*", "[^/]*").replace(r"\?", "[^/]")
    pattern = re.sub(r"\\\{(.*?)\\\}", lambda m: "(?:%s)" % m.group(1).replace(",", "|"), pattern)
    return re.fullmatch(pattern, path if "/" in glob else path.rsplit("/", 1)[-1]) is not None


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("status")
    check = commands.add_parser("check")
    check.add_argument("level", nargs="?", default="quick", choices=["quick", "full"])
    check.add_argument("--force", action="store_true")
    commands.add_parser("sync")
    commands.add_parser("doctor")
    args = parser.parse_args()

    root = find_root()
    if root is None:
        sys.exit("not inside a git repository")
    config = load_config(root)
    if args.command == "status":
        print(status(root, config))
    elif args.command == "check":
        passed, report = run_checks(root, config, args.level, args.force)
        print(report)
        sys.exit(0 if passed else 1)
    elif args.command == "sync":
        changed = sync(root)
        print("\n".join("updated " + path for path in changed) or "already in sync")
    else:
        errors, warnings = doctor(root, config)
        print("\n".join(["error: " + line for line in errors] + ["warning: " + line for line in warnings])
              or "no problems found")
        sys.exit(1 if errors else 0)


if __name__ == "__main__":
    main()
