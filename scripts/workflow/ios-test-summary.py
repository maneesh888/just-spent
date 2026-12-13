#!/usr/bin/env python3
"""Print per-bundle iOS test counts and fail unless every required bundle ran clean.

Reads `xcrun xcresulttool get test-results tests` JSON on stdin; the arguments
name the test bundles that must have executed at least one test.
"""

import json
import sys

BUCKETS = {"Passed": "passed", "Expected Failure": "expected", "Skipped": "skipped"}


def cases(node, path=()):
    if node.get("nodeType") == "Test Case":
        yield "/".join(path + (node.get("name", "?"),)), node.get("result")
        return
    if node.get("nodeType") == "Test Suite":
        path += (node.get("name", "?"),)
    for child in node.get("children", []):
        yield from cases(child, path)


def bundles(node):
    if node.get("nodeType", "").endswith("test bundle"):
        yield node
        return
    for child in node.get("children", []):
        yield from bundles(child)


def line(name, count):
    executed = count["passed"] + count["failed"] + count["expected"]
    return (f"{name}: executed {executed}, passed {count['passed']}, "
            f"failed {count['failed']}, expected failures {count['expected']}, "
            f"skipped {count['skipped']}")


def main(required):
    report = json.load(sys.stdin)
    counts = {}
    failures = []
    for root in report.get("testNodes", []):
        for bundle in bundles(root):
            name = bundle.get("name", "?")
            count = counts.setdefault(name, dict.fromkeys((*BUCKETS.values(), "failed"), 0))
            for test, result in cases(bundle):
                # Anything unrecognised counts as a failure, never as a pass.
                bucket = BUCKETS.get(result, "failed")
                count[bucket] += 1
                if bucket == "failed":
                    failures.append(f"{name}/{test}")

    print("=== iOS test counts ===")
    total = dict.fromkeys((*BUCKETS.values(), "failed"), 0)
    for name, count in counts.items():
        print(line(name, count))
        for bucket, value in count.items():
            total[bucket] += value
    print(line("Total", total))
    for test in failures:
        print(f"FAILED {test}")

    not_run = [name for name in required
               if not any(counts.get(name, {}).get(b) for b in ("passed", "failed", "expected"))]
    for name in not_run:
        print(f"No tests executed in {name}.")
    return 1 if failures or not_run else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
