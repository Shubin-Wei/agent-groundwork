#!/usr/bin/env python3
"""Hooks for Claude Code, Codex and Antigravity: hook.py <tool> <start|pre|stop>

  start  show the agent where the last session stopped
  pre    refuse scratch files outside the scratch folder and edits to protected
         files; ask a person before commands that destroy work or are listed in
         `ask_before` in config.json
  stop   send the agent back once if it leaves scratch files behind or if files
         it changed do not pass the quick check

This catches mistakes. It is not a sandbox: a script the agent writes can still
do anything the user account can.
"""
import json
import os
import re
import shlex
import sys
import tempfile
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import harness  # noqa: E402

SEPARATORS = set("();<>|&\n")
SHELLS = {"sh", "bash", "zsh", "dash"}


# --- the three input formats -------------------------------------------------

def read_event(tool, data):
    """Return (written paths, shell command) of a tool call."""
    if tool == "antigravity":
        args = data["toolCall"].get("args") or {}
        writes = any(key in args for key in ("Content", "CodeContent", "Replacement", "ReplacementContent",
                                             "ReplacementChunks", "Edits"))
        path = args.get("Path") or args.get("TargetFile") or args.get("AbsolutePath")
        return [path] if writes and path else [], args.get("CommandLine", "")
    args = data.get("tool_input") or {}
    if data.get("tool_name") == "apply_patch":
        return re.findall(r"^\*\*\* (?:Add File|Update File|Delete File|Move to): (.+?)\s*$",
                          args.get("command", ""), re.M), ""
    path = args.get("file_path") or args.get("notebook_path")
    return [path] if path else [], args.get("command", "")


# --- the three output formats ------------------------------------------------

def answer_pre(tool, decision, reason):
    if tool == "antigravity":
        print(json.dumps({"decision": decision, "reason": reason}))
        return
    if tool == "codex" and decision == "ask":  # Codex hooks cannot ask
        decision, reason = "deny", reason + " Codex cannot ask here, so give the user the command to run."
    print(json.dumps({"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": decision,
                                             "permissionDecisionReason": reason}}))


def answer_stop(tool, reason):
    print(json.dumps({"decision": "continue" if tool == "antigravity" else "block", "reason": reason}))


def answer_start(tool, text):
    if tool == "antigravity":
        print(json.dumps({"injectSteps": [{"systemMessage": {"systemMessage": text}}]}))
    else:
        print(json.dumps({"hookSpecificOutput": {"hookEventName": "SessionStart", "additionalContext": text}}))


# --- rules for files ---------------------------------------------------------

def inside(root, cwd, path):
    """The path relative to the checkout, or None. The checkout or a folder in it may be a symlink."""
    joined = os.path.join(str(cwd), path)
    for full in (os.path.normpath(joined), os.path.realpath(joined)):
        try:
            return Path(full).relative_to(root).as_posix()
        except ValueError:
            pass
    return None


def check_path(root, config, cwd, path):
    relative = inside(root, cwd, path)
    if relative is None:
        return None
    for pattern in config["protected"]:
        if harness.matches(relative, pattern):
            return "deny", "%s is protected by `protected` in .agents/harness/config.json. Ask the user." % relative
    if not (root / relative).exists() and harness.is_clutter(relative, config):
        return "deny", ("%s looks like a scratch file. Put it in %s/ instead. If it belongs to the project, "
                        "give it a descriptive name or add it to `clutter_allowed` in "
                        ".agents/harness/config.json." % (relative, config["scratch"].rstrip("/")))
    return None


# --- rules for commands ------------------------------------------------------

def simple_commands(command, depth=0):
    """Split a shell line into lists of words, looking inside `bash -c "..."`."""
    lexer = shlex.shlex(command, posix=True, punctuation_chars="();<>|&\n")
    lexer.whitespace, lexer.whitespace_split, lexer.commenters = " \t\r", True, ""
    try:
        tokens = list(lexer)
    except ValueError:  # unbalanced quotes, for example in a heredoc
        tokens = re.findall(r"[;&|\n]|[^\s;&|]+", command)
    words = []
    for token in tokens + [";"]:
        if token and set(token) <= SEPARATORS:
            while words and (words[0] in ("sudo", "env", "command", "nohup", "time") or
                             re.match(r"\w+=", words[0])):
                words.pop(0)
            if words:
                yield words
                if Path(words[0]).name in SHELLS and "-c" in words[:-1] and depth < 3:
                    yield from simple_commands(words[words.index("-c") + 1], depth + 1)
            words = []
        else:
            words.append(token)


def destroys_work(root, config, cwd, words):
    """Say what a command would destroy, or None."""
    program, args = Path(words[0]).name, words[1:]
    if program == "git":
        while args and args[0].startswith("-"):  # git -C dir, git -c key=value
            args = args[2:] if args[0] in ("-C", "-c") else args[1:]
        if not args:
            return None
        action, rest = args[0], args[1:]
        short = "".join(arg[1:] for arg in rest if re.match(r"-\w", arg))
        if action == "push" and ("f" in short or any(arg.startswith(("--force", "+")) for arg in rest)):
            return "a force push overwrites history on the remote"
        if action == "reset" and "--hard" in rest:
            return "`git reset --hard` discards uncommitted work"
        if action == "clean" and ("f" in short or "--force" in rest) and "n" not in short:
            return "`git clean` deletes untracked files"
        if action in ("checkout", "restore") and "." in rest and "--staged" not in rest:
            return "this discards all uncommitted changes"
        if action == "branch" and "D" in short:
            return "`git branch -D` deletes a branch that may not be merged"
        if action == "stash" and rest[:1] in (["drop"], ["clear"]):
            return "this deletes stashed work"
        if action == "worktree" and rest[:1] == ["remove"] and ("f" in short or "--force" in rest):
            return "this deletes a worktree with uncommitted work"
        if action in ("commit", "push") and "--no-verify" in rest:
            return "`--no-verify` skips the project's checks"
    if program == "rm" and any(re.match(r"-\w*[rR]", arg) or arg == "--recursive" for arg in args):
        for target in (arg for arg in args if not arg.startswith("-")):
            if not is_disposable(root, config, cwd, target):
                return "this deletes %s, which git may not be able to restore" % target
    return None


def is_disposable(root, config, cwd, target):
    """Scratch files, git-ignored files and the system's temporary folder."""
    if re.search(r"[$`~]", target):
        return False
    relative = inside(root, cwd, target)
    if relative is None:
        full = Path(os.path.realpath(os.path.join(str(cwd), target)))
        return Path(tempfile.gettempdir()).resolve() in full.parents
    if relative in (".", ".git") or relative.startswith(".git/"):
        return False
    return relative.split("/")[0] == config["scratch"].strip("/") or bool(
        harness.git(root, "check-ignore", relative, relative + "/"))


def check_command(root, config, cwd, command):
    for words in simple_commands(command):
        if words[0] == "cd" and len(words) == 2:
            cwd = os.path.join(str(cwd), words[1])
        reason = destroys_work(root, config, cwd, words)
        if reason:
            return "ask", "The user has to approve this: %s." % reason
        line = " ".join(words)
        for pattern in config["ask_before"]:
            if re.search(pattern, line):
                return "ask", "The user has to approve this: it matches `ask_before` (%s)." % pattern
    return None


# --- events ------------------------------------------------------------------

def on_start(tool, root, config, session):
    sessions = harness.read_state(root, "sessions.json")
    sessions[session] = {"files": harness.fingerprint(root), "clutter": harness.new_clutter(root, config)}
    harness.write_state(root, "sessions.json", dict(list(sessions.items())[-20:]))
    answer_start(tool, harness.status(root, config))


def on_pre(tool, root, config, data, cwd):
    paths, command = read_event(tool, data)
    findings = [check_path(root, config, cwd, path) for path in paths]
    findings.append(check_command(root, config, cwd, command) if command else None)
    for finding in findings:
        if finding:
            answer_pre(tool, *finding)
            return
    if tool == "antigravity":
        print(json.dumps({"decision": "allow"}))


def on_stop(tool, root, config, data, session):
    # Already sent back once, or only waiting for background work: let it stop.
    if data.get("stop_hook_active") or data.get("continuationActive") or data.get("background_tasks"):
        return
    start = harness.read_state(root, "sessions.json").get(session, {})
    harness.sync(root)
    problems = []
    left = [path for path in harness.new_clutter(root, config) if path not in start.get("clutter", [])]
    if left:
        problems.append("Scratch files were left in the project: %s. Delete the ones you made or move them to %s/."
                        % (", ".join(left[:10]), config["scratch"].rstrip("/")))
    if config["check_on_stop"] and config["check"]["quick"] and harness.fingerprint(root) != start.get("files"):
        passed, report = harness.run_checks(root, config, "quick")
        if not passed:
            problems.append("The quick check fails. Fix the cause, or tell the user plainly that it fails and why.\n"
                            + report)
    if problems:
        answer_stop(tool, "\n\n".join(problems))


def main():
    tool, event = sys.argv[1:3]
    data = json.load(sys.stdin)
    cwd = Path(data.get("cwd") or (data.get("workspacePaths") or ["."])[0]).resolve()
    root = harness.find_root(cwd)
    if root is None or not (root / ".agents/harness/config.json").exists():
        return
    config = harness.load_config(root)
    session = data.get("session_id") or data.get("conversationId") or ""
    fired = harness.read_state(root, "fired.json")
    fired[tool] = time.strftime("%Y-%m-%d %H:%M")
    harness.write_state(root, "fired.json", fired)
    if event == "start":
        on_start(tool, root, config, session)
    elif event == "pre":
        on_pre(tool, root, config, data, cwd)
    else:
        on_stop(tool, root, config, data, session)


if __name__ == "__main__":
    main()
