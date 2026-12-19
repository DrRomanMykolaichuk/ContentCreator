"""Regression tests for the registry and the human-readable documentation."""
import json
import re
import unittest

from catalog import ROOT, SOURCE, TARGET, render, validate


class CatalogTest(unittest.TestCase):
    def setUp(self):
        self.data = json.loads(SOURCE.read_text(encoding="utf-8"))
        self.types = [t for c in self.data["classes"] for f in c["families"] for t in f["types"]]

    def test_registry_and_rendering(self):
        counts = validate(self.data)
        self.assertEqual(counts[2], len(self.types))
        self.assertEqual(TARGET.read_text(encoding="utf-8"), render(self.data))

    def test_readme_index(self):
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        links = re.findall(r"\(docs/catalog.md#type-([a-z0-9]+)\)", readme)
        self.assertCountEqual(links, [t["id"].lower() for t in self.types])
        for t in self.types:
            self.assertIn(f"[{t['id']} · {t['name']}]", readme)

    def test_relative_links(self):
        for path in [ROOT / "README.md", *sorted((ROOT / "docs").glob("*.md"))]:
            for link in re.findall(r"\]\(([^)]+)\)", path.read_text(encoding="utf-8")):
                if link.startswith("https://"):
                    continue
                document, _, fragment = link.partition("#")
                dest = (path.parent / document).resolve() if document else path
                self.assertTrue(dest.is_file(), link)
                if fragment:
                    body = dest.read_text(encoding="utf-8")
                    anchors = re.findall(r'<a id="([^"]+)"', body)
                    headings = [s.lower().replace(" ", "-") for s in re.findall(r"^## (.+)$", body, re.M)]
                    self.assertIn(fragment, anchors + headings, link)

    def test_duplicate_type(self):
        self.types[0]["id"] = self.types[1]["id"]
        with self.assertRaises(ValueError):
            validate(self.data)

    def test_profile_and_references(self):
        self.types[0]["profile"] = "missing"
        with self.assertRaises(ValueError):
            validate(self.data)
        self.types[0]["profile"] = "progress"
        self.data["classes"][0]["families"][0]["references"] = [0]
        with self.assertRaises(ValueError):
            validate(self.data)

    def test_example(self):
        body = (ROOT / "docs/design.md").read_text(encoding="utf-8")
        case = json.loads(re.search(r"```json\n(.*?)\n```", body, re.S).group(1))
        self.assertTrue({case["primary_type"], *case["embedded_types"]} <= {t["id"] for t in self.types})
        self.assertIn(case["tracking"], self.data["profiles"])
        def dominates(a, b):
            return (a["ms"] <= b["ms"] and a["quality"] >= b["quality"]
                    and (a["ms"] < b["ms"] or a["quality"] > b["quality"]))
        rows = case["data"]
        front = [b["id"] for b in rows if not any(dominates(a, b) for a in rows)]
        self.assertCountEqual(front, case["checks"][0]["key"])
        eligible = [r for r in rows if r["ms"] <= case["limit_ms"]]
        self.assertEqual(max(eligible, key=lambda a: a["quality"])["id"], case["checks"][1]["key"])
        by_id = {r["id"]: r for r in rows}
        self.assertTrue(dominates(by_id["L"], by_id["P"]))
        self.assertFalse(dominates(by_id["L"], by_id["L"]))


if __name__ == "__main__":
    unittest.main()
