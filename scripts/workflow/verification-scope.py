#!/usr/bin/env python3
"""Classify an exact Git diff for proportional verification.

Prints docs, android, ios or full. Only ordinary Markdown qualifies as docs and
only paths inside one platform folder narrow the gate. Anything unknown, policy
bearing, shared, unusual or malformed selects full.
"""

import os
import re
import subprocess
import sys

POLICY_NAMES = ("policy", "workflow", "verification", "release", "testing",
                "security", "privacy", "test_plan", "smoke_plan", "git")
ROOT_POLICY = {"AGENTS.md", "CLAUDE.md", "README.md"}
REGULAR_MODES = {":000000", ":100644", ":100755", "000000", "100644", "100755"}


def git(*args):
    return subprocess.check_output(("git", *args), stderr=subprocess.DEVNULL)


def ordinary_documentation(path):
    if not path.endswith(".md") or path in ROOT_POLICY:
        return False
    parts = path.split("/")
    if len(parts) > 1 and parts[0] not in ("docs", "archive"):
        return False
    names = (part.lower().replace("-", "_") for part in parts)
    return not any(marker in name for name in names for marker in POLICY_NAMES)


def classify(raw):
    records = raw.split(b"\0")
    if records.pop() != b"" or not records or len(records) % 2:
        return "full"
    areas = set()
    for header, name in zip(records[::2], records[1::2]):
        fields = header.decode("ascii", "replace").split()
        if (len(fields) != 5 or fields[0] not in REGULAR_MODES
                or fields[1] not in REGULAR_MODES or fields[4] not in ("A", "D", "M")
                or any(re.fullmatch(r"[0-9a-f]{40}", oid) is None for oid in fields[2:4])):
            return "full"
        path = os.fsdecode(name)
        if "\n" in path:
            return "full"
        top = path.split("/", 1)[0]
        if ordinary_documentation(path):
            areas.add("docs")
        elif top in ("android", "ios") and "/" in path:
            areas.add(top)
        else:
            return "full"
    platforms = areas - {"docs"}
    if not platforms:
        return "docs"
    return platforms.pop() if len(platforms) == 1 else "full"


def main():
    options = ("--raw", "--no-abbrev", "--no-renames", "-z")
    if sys.argv[1:] == ["--staged"]:
        raw = git("diff", "--cached", *options, "HEAD", "--")
    elif len(sys.argv) == 4 and sys.argv[1] == "--range":
        base = git("merge-base", sys.argv[2], sys.argv[3]).decode("ascii").strip()
        raw = git("diff", *options, base, sys.argv[3], "--")
    else:
        raise SystemExit("Usage: verification-scope.py --staged | --range <base> <head>")
    print(classify(raw))


if __name__ == "__main__":
    try:
        main()
    except (OSError, subprocess.CalledProcessError) as error:
        raise SystemExit(f"Verification scope could not inspect the Git diff: {error}")
