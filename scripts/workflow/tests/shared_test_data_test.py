#!/usr/bin/env python3
"""Shared test data stays valid, and machine-local settings stay untracked."""

import json
from pathlib import Path
import subprocess
import unittest

ROOT = Path(__file__).resolve().parents[3]
DEBT = ROOT / "scripts/workflow/known-debt.txt"


def tracked(*paths):
    out = subprocess.check_output(("git", "-C", str(ROOT), "ls-files", "--", *paths), text=True)
    return out.split()


def scenarios(group):
    data = json.loads((ROOT / "shared/test-data/error-scenarios.json").read_text(encoding="utf-8"))
    return {case["id"]: case for case in group(data)}


def all_cases(data):
    def walk(node):
        if isinstance(node, dict):
            if "id" in node and "expense" in node:
                yield node
            for value in node.values():
                yield from walk(value)
        elif isinstance(node, list):
            for value in node:
                yield from walk(value)
    return walk(data)


class SharedTestDataTests(unittest.TestCase):
    def test_every_shared_json_file_parses(self):
        for name in tracked("shared/*.json"):
            json.loads((ROOT / name).read_text(encoding="utf-8"))

    def test_length_limit_cases_hold_real_strings(self):
        cases = scenarios(all_cases)
        self.assertEqual(cases["merchant_name_too_long"]["expense"]["merchant"], "A" * 101)
        self.assertEqual(cases["notes_too_long"]["expense"]["notes"], "A" * 501)

    def test_known_debt_lists_no_invalid_json(self):
        lines = [l for l in DEBT.read_text().splitlines() if l and not l.startswith("#")]
        self.assertEqual([l for l in lines if l.startswith("invalid-json ")], [])

    def test_machine_local_settings_are_not_tracked(self):
        self.assertEqual(tracked(".claude/settings.local.json"), [])


if __name__ == "__main__":
    unittest.main()
