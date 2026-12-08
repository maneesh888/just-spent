#!/usr/bin/env python3
"""Source dependency graph and architecture ratchet for the Swift and Kotlin code.

Neither Swift nor same-package Kotlin states its dependencies as imports, so an
edge here means "file A names a top-level declaration of file B". Names inside
comments, strings (including interpolations) and SwiftUI previews are ignored.
A layer may also be forbidden from naming framework symbols (forbidden_tokens).

  depgraph.py report    print the graph summary as JSON
  depgraph.py check     fail on a new layer violation or a new or grown large file
  depgraph.py baseline  record today's violations and large files
"""

import json
from pathlib import Path
import re
import subprocess
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent

NOISE = re.compile(
    r'"""[\s\S]*?"""'
    r'|"(?:\\.|[^"\\\n])*"'
    r"|'(?:\\.|[^'\\\n])'"
    r"|//[^\n]*"
    r"|/\*[\s\S]*?\*/"
)
DECLARATION = re.compile(
    r"^(?:@\w+(?:\([^)\n]*\))?[ \t]+)*"
    r"(?:(?:public|internal|open|final|abstract|sealed|data|enum|annotation|value"
    r"|inline|suspend|const|indirect)[ \t]+)*"
    r"(?:class|struct|enum|protocol|actor|interface|object|typealias|fun|func|val)"
    r"[ \t]+(?:<[^>\n]*>[ \t]*)?(\w+)(?![\w.])",
    re.MULTILINE,
)
TOKEN = re.compile(r"\w+")
PREVIEW = re.compile(
    r"^(?:(?:private[ \t]+)?struct[ \t]+\w+[ \t]*:[ \t]*PreviewProvider|#Preview)[^{\n]*\{",
    re.MULTILINE,
)


def strip_noise(source):
    return NOISE.sub(" ", source)


def strip_previews(source):
    """Remove SwiftUI preview blocks; expects comments and strings already removed."""
    while match := PREVIEW.search(source):
        depth, end = 1, match.end()
        while depth and end < len(source):
            depth += {"{": 1, "}": -1}.get(source[end], 0)
            end += 1
        source = source[:match.start()] + source[end:]
    return source


def production_code(source):
    return strip_previews(strip_noise(source))


def declarations(source):
    return set(DECLARATION.findall(production_code(source)))


def is_test(path):
    return any(
        part in ("test", "androidTest") or part.endswith("Tests")
        for part in path.split("/")[:-1]
    )


def build_graph(files):
    """Map each path to the set of same-language paths whose declarations it names."""
    owners = {}
    declared = {}
    for path, source in files.items():
        declared[path] = declarations(source)
        for name in declared[path]:
            owners.setdefault((Path(path).suffix, name), set()).add(path)
    graph = {}
    for path, source in files.items():
        suffix = Path(path).suffix
        targets = set()
        for name in set(TOKEN.findall(production_code(source))) - declared[path]:
            targets |= owners.get((suffix, name), set())
        if not is_test(path):
            targets = {target for target in targets if not is_test(target)}
        targets.discard(path)
        graph[path] = targets
    return graph


def cycles(graph):
    """Strongly connected components with more than one file (iterative Tarjan)."""
    index, low, stack, on_stack, found = {}, {}, [], set(), []
    for root in sorted(graph):
        if root in index:
            continue
        work = [(root, iter(sorted(graph[root])))]
        index[root] = low[root] = len(index)
        stack.append(root)
        on_stack.add(root)
        while work:
            node, children = work[-1]
            child = next(children, None)
            if child is None:
                work.pop()
                if work:
                    parent = work[-1][0]
                    low[parent] = min(low[parent], low[node])
                if low[node] == index[node]:
                    component = []
                    while True:
                        member = stack.pop()
                        on_stack.discard(member)
                        component.append(member)
                        if member == node:
                            break
                    if len(component) > 1:
                        found.append(sorted(component))
            elif child not in index:
                index[child] = low[child] = len(index)
                stack.append(child)
                on_stack.add(child)
                work.append((child, iter(sorted(graph[child]))))
            elif child in on_stack:
                low[node] = min(low[node], index[child])
    return sorted(found)


def unreferenced(graph):
    """Production files that no other production file names."""
    referenced = set()
    for source, targets in graph.items():
        if not is_test(source):
            referenced |= targets
    return sorted(p for p in graph if not is_test(p) and p not in referenced)


def layer_of(path, layers):
    matches = [
        (len(prefix), name)
        for name, prefixes in layers.items()
        for prefix in prefixes
        if path.startswith(prefix)
    ]
    return max(matches)[1] if matches else None


def snapshot(files, config):
    graph = build_graph(files)
    forbidden = {tuple(pair) for pair in config["forbidden"]}
    layers = config["layers"]
    violations = [
        f"{source} -> {target}"
        for source, targets in graph.items()
        if not is_test(source)
        for target in targets
        if (layer_of(source, layers), layer_of(target, layers)) in forbidden
    ]
    banned = config.get("forbidden_tokens", {})
    for path, source in files.items():
        names = banned.get(layer_of(path, layers), [])
        if names and not is_test(path):
            used = set(TOKEN.findall(production_code(source)))
            violations += [f"{path} uses {name}" for name in names if name in used]
    violations.sort()
    oversize = {
        path: source.count("\n")
        for path, source in sorted(files.items())
        if not is_test(path) and source.count("\n") > config["max_lines"]
    }
    return {"violations": violations, "oversize": oversize}


def regressions(baseline, current):
    problems = [
        f"new layer violation: {edge}"
        for edge in current["violations"]
        if edge not in baseline["violations"]
    ]
    for path, lines in current["oversize"].items():
        allowed = baseline["oversize"].get(path)
        if allowed is None:
            problems.append(f"new oversize file: {path} ({lines} lines)")
        elif lines > allowed:
            problems.append(f"oversize file grew: {path} ({allowed} -> {lines} lines)")
    return problems


def repository_files(config):
    listed = subprocess.check_output(
        ("git", "-C", str(ROOT), "ls-files", "-z", "--cached", "--others",
         "--exclude-standard", "--", "*.swift", "*.kt")
    ).decode("utf-8")
    excluded = tuple(config.get("exclude", []))
    return {
        path: (ROOT / path).read_text(encoding="utf-8", errors="replace")
        for path in listed.split("\0")
        if path and not path.startswith(excluded) and (ROOT / path).is_file()
    }


def main(argv):
    if len(argv) != 2 or argv[1] not in ("report", "check", "baseline"):
        print("Usage: depgraph.py report|check|baseline", file=sys.stderr)
        return 2
    config = json.loads((HERE / "boundaries.json").read_text())
    files = repository_files(config)
    current = snapshot(files, config)
    baseline_path = HERE / "baseline.json"
    if argv[1] == "baseline":
        baseline_path.write_text(json.dumps(current, indent=2) + "\n")
        print(f"Recorded {len(current['violations'])} violations and "
              f"{len(current['oversize'])} oversize files.")
        return 0
    if argv[1] == "report":
        graph = build_graph(files)
        fan_in = {path: 0 for path in graph}
        for source, targets in graph.items():
            if not is_test(source):
                for target in targets:
                    fan_in[target] += 1
        print(json.dumps({
            "files": len(files),
            "edges": sum(map(len, graph.values())),
            "cycles": cycles({p: t for p, t in graph.items() if not is_test(p)}),
            "unreferenced": unreferenced(graph),
            "fan_in": dict(sorted(fan_in.items(), key=lambda i: -i[1])[:20]),
            "fan_out": dict(sorted(
                ((p, len(t)) for p, t in graph.items() if not is_test(p)),
                key=lambda i: -i[1])[:20]),
            **current,
        }, indent=2))
        return 0
    baseline = json.loads(baseline_path.read_text())
    problems = regressions(baseline, current)
    for problem in problems:
        print(problem, file=sys.stderr)
    fixed = len(set(baseline["violations"]) - set(current["violations"]))
    if fixed:
        print(f"{fixed} baselined violations are fixed; run 'depgraph.py baseline' to lock in.")
    if problems:
        return 1
    print("Architecture ratchet passed.")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
