#!/usr/bin/env python3
"""Tests for the source dependency graph and architecture ratchet."""

import unittest

import depgraph


class StripTests(unittest.TestCase):
    def test_comments_and_strings_are_not_references(self):
        source = 'let a = "Expense" // Currency\n/* Repo\n */ let b = """\nStore\n"""\n'
        stripped = depgraph.strip_noise(source)
        for name in ("Expense", "Currency", "Repo", "Store"):
            self.assertNotIn(name, stripped)
        self.assertIn("let b", stripped)

    def test_url_inside_string_does_not_swallow_the_line(self):
        stripped = depgraph.strip_noise('val u = "http://x"; Expense()\n')
        self.assertIn("Expense", stripped)


class DeclarationTests(unittest.TestCase):
    def test_top_level_types_and_functions(self):
        source = (
            "@Composable\nfun ExpenseRow() {}\n"
            "data class Expense(val id: String) {\n    class Nested\n    fun helper() {}\n}\n"
            "internal sealed interface Result\n"
            "private fun hidden() {}\n"
        )
        self.assertEqual(
            depgraph.declarations(source), {"ExpenseRow", "Expense", "Result"}
        )

    def test_swift_extension_is_not_a_declaration(self):
        source = "extension String {}\nfinal class Repo {}\nstruct V: View {}\n"
        self.assertEqual(depgraph.declarations(source), {"Repo", "V"})


class GraphTests(unittest.TestCase):
    FILES = {
        "app/data/Repo.kt": "class Repo { fun go() = Screen() }\n",
        "app/ui/Screen.kt": "fun Screen() { Repo() }\n",
        "app/ui/Alone.kt": "class Alone\n",
        "ios/Repo.swift": "class Repo {}\n",
    }

    def test_edges_stay_within_one_language(self):
        graph = depgraph.build_graph(self.FILES)
        self.assertEqual(graph["app/ui/Screen.kt"], {"app/data/Repo.kt"})
        self.assertEqual(graph["ios/Repo.swift"], set())

    def test_cycles(self):
        graph = depgraph.build_graph(self.FILES)
        self.assertEqual(
            depgraph.cycles(graph), [["app/data/Repo.kt", "app/ui/Screen.kt"]]
        )

    def test_unreferenced(self):
        graph = depgraph.build_graph(self.FILES)
        self.assertIn("app/ui/Alone.kt", depgraph.unreferenced(graph))
        self.assertNotIn("app/data/Repo.kt", depgraph.unreferenced(graph))


class SwiftPreviewAndTokenTests(unittest.TestCase):
    CONFIG = {
        "layers": {"persistence": ["ios/Store.swift"], "ui": ["ios/Views/"]},
        "forbidden": [["ui", "persistence"]],
        "forbidden_tokens": {"ui": ["viewContext", "FetchRequest"]},
        "max_lines": 300,
    }

    def violations(self, view):
        files = {"ios/Store.swift": "struct Store {}\n", "ios/Views/V.swift": view}
        return depgraph.snapshot(files, self.CONFIG)["violations"]

    def test_preview_blocks_are_not_production_references(self):
        view = ("struct V {}\n"
                "struct V_Previews: PreviewProvider {\n"
                "    static var previews: some View { Store(); viewContext }\n}\n"
                "#Preview {\n    Store()\n}\n")
        self.assertEqual(self.violations(view), [])

    def test_code_after_a_preview_block_still_counts(self):
        view = "#Preview {\n    V()\n}\nstruct V { let s = Store() }\n"
        self.assertEqual(self.violations(view), ["ios/Views/V.swift -> ios/Store.swift"])

    def test_forbidden_framework_use_in_a_layer(self):
        view = "struct V { @FetchRequest var a; func f() { viewContext.save() } }\n"
        self.assertEqual(self.violations(view), [
            "ios/Views/V.swift uses FetchRequest",
            "ios/Views/V.swift uses viewContext",
        ])


class RatchetTests(unittest.TestCase):
    CONFIG = {
        "layers": {"data": ["app/data/"], "ui": ["app/ui/"]},
        "forbidden": [["data", "ui"]],
        "max_lines": 3,
    }

    def snapshot(self, files):
        return depgraph.snapshot(files, self.CONFIG)

    def test_violation_and_oversize_detected(self):
        snap = self.snapshot(GraphTests.FILES | {"app/ui/Big.kt": "\n" * 5})
        self.assertEqual(snap["violations"], ["app/data/Repo.kt -> app/ui/Screen.kt"])
        self.assertEqual(snap["oversize"], {"app/ui/Big.kt": 5})

    def test_baseline_allows_existing_but_rejects_new_and_growth(self):
        old = {"violations": ["a -> b"], "oversize": {"big": 10}}
        self.assertEqual(depgraph.regressions(old, old), [])
        new = {"violations": ["a -> b", "c -> d"], "oversize": {"big": 11, "new": 9}}
        problems = depgraph.regressions(old, new)
        self.assertEqual(len(problems), 3)

    def test_improvement_passes(self):
        old = {"violations": ["a -> b"], "oversize": {"big": 10}}
        self.assertEqual(depgraph.regressions(old, {"violations": [], "oversize": {}}), [])

    def test_tests_are_excluded_from_rules(self):
        files = {
            "app/data/test/RepoTest.kt": "class RepoTest { val s = Screen() }\n",
            "app/ui/Screen.kt": "fun Screen() {}\n",
        }
        self.assertEqual(self.snapshot(files)["violations"], [])


if __name__ == "__main__":
    unittest.main()
