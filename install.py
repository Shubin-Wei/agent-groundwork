#!/usr/bin/env python3
"""Install or update the harness in a repository. Python 3.8+, standard library only.

  install.py <repository> --dry-run    show what would happen
  install.py <repository>              install, or update an earlier installation

A file that already exists and was not installed by this script is never
changed, with two exceptions: hook settings and .gitignore are extended. On
update, files you edited are kept and listed. Nothing is committed.
"""
import argparse
import hashlib
import json
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
TEMPLATE = HERE / "template"
RECORD = ".agents/harness/installed.json"
HOOK_FILES = (".claude/settings.json", ".codex/hooks.json", ".agents/hooks.json")
# Written for the project during setup, so an update leaves them alone.
PROJECT_FILES = ("AGENTS.md", "CLAUDE.md", ".agents/harness/config.json")
TOOL_FILES = {
    "claude": ("CLAUDE.md", ".claude/"),
    "codex": (".codex/",),
    "antigravity": (".agents/hooks.json", ".agents/agents/"),
}
CI_FILES = {"github": ".github/workflows/harness.yml", "gitlab": ".gitlab/harness.yml"}


def digest(content):
    return hashlib.sha256(content).hexdigest()


def merge_hooks(existing, ours):
    """Add our hooks to a settings file, replacing those of an earlier version."""
    if isinstance(ours, dict):
        merged = dict(existing)
        for key, value in ours.items():
            merged[key] = merge_hooks(existing[key], value) if key in existing else value
        return merged
    return [entry for entry in existing if "harness/hook.py" not in json.dumps(entry)] + ours


def template_files(tools, ci, python):
    files = {}
    skipped = tuple(prefix for tool, prefixes in TOOL_FILES.items() if tool not in tools for prefix in prefixes)
    for source in sorted(TEMPLATE.rglob("*")):
        name = source.relative_to(TEMPLATE).as_posix()
        if source.is_file() and "__pycache__" not in name and not name.startswith(skipped):
            files[name] = source.read_bytes().replace(b"@PYTHON@", python.encode())
            if name.endswith(".md") and python != "python3":
                files[name] = files[name].replace(b"python3 .agents/", python.encode() + b" .agents/")
    if ci:
        files[CI_FILES[ci]] = (HERE / "ci" / (ci + ".yml")).read_bytes()
    return files


def install(root, tools, ci, python, dry_run):
    record_path = root / RECORD
    record = json.loads(record_path.read_text(encoding="utf-8")) if record_path.exists() else {"files": {}}
    report = {"create": [], "update": [], "extend": [], "keep": []}
    writes = {}
    for name, content in template_files(tools, ci, python).items():
        path = root / name
        if not path.exists():
            if name in PROJECT_FILES and record["files"]:
                continue  # removed on purpose after an earlier installation
            report["create"].append(name)
            writes[name] = content
        elif name in HOOK_FILES:
            existing = json.loads(path.read_text(encoding="utf-8"))
            merged = merge_hooks(existing, json.loads(content))
            if merged != existing:
                report["extend"].append(name)
                writes[name] = (json.dumps(merged, indent=2, ensure_ascii=False) + "\n").encode()
        elif path.read_bytes() == content:
            if name not in PROJECT_FILES:
                record["files"][name] = digest(content)
        elif name not in PROJECT_FILES and digest(path.read_bytes()) == record["files"].get(name):
            report["update"].append(name)
            writes[name] = content
        else:
            report["keep"].append(name)
    for name, content in writes.items():
        if name not in HOOK_FILES and name not in PROJECT_FILES:
            record["files"][name] = digest(content)

    ignore = root / ".gitignore"
    lines = ignore.read_text(encoding="utf-8").splitlines() if ignore.exists() else []
    wanted = [line for line in ("/.scratch/", "__pycache__/") if line not in lines]
    if wanted:
        report["extend"].append(".gitignore")
        writes[".gitignore"] = ("\n".join(lines + wanted) + "\n").encode()

    if not dry_run:
        for name, content in writes.items():
            (root / name).parent.mkdir(parents=True, exist_ok=True)
            (root / name).write_bytes(content)
        record["version"] = (HERE / "VERSION").read_text().strip()
        record_path.write_text(json.dumps(record, indent=1, sort_keys=True) + "\n", encoding="utf-8")
        subprocess.run([sys.executable, str(root / ".agents/harness/harness.py"), "sync"], cwd=str(root),
                       check=True, stdout=subprocess.DEVNULL)
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("repository", type=Path)
    parser.add_argument("--tools", default="claude,codex,antigravity", help="comma-separated (default: all three)")
    parser.add_argument("--ci", choices=sorted(CI_FILES), help="add a CI job that runs the full check")
    parser.add_argument("--python", default="python3", help="how to start Python on the machines that use this")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()
    tools = args.tools.split(",")
    if set(tools) - set(TOOL_FILES):
        parser.error("unknown tool in --tools; choose from " + ", ".join(TOOL_FILES))
    top = subprocess.run(["git", "-C", str(args.repository), "rev-parse", "--show-toplevel"],
                         stdout=subprocess.PIPE, stderr=subprocess.DEVNULL).stdout.decode().strip()
    if not top:
        sys.exit("%s is not inside a git repository; run `git init` there first" % args.repository)

    report = install(Path(top), tools, args.ci, args.python, args.dry_run)
    meaning = {"create": "create", "update": "update", "extend": "extend (your entries stay)",
               "keep": "keep yours, merge by hand if needed"}
    for kind, names in report.items():
        for name in names:
            print("%-36s %s" % (meaning[kind], name))
    if not any(report.values()):
        print("already up to date")
    if args.dry_run:
        print("\nDry run: nothing was written.")


if __name__ == "__main__":
    main()
