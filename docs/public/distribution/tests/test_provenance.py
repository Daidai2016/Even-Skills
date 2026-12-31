import copy
import json

from c6_support import LocalCase
import provenance


class Sources(LocalCase):
    def test_report_uses_current_inventory_and_protects_edits(self):
        folder = provenance.report(self.entries)
        rows = json.loads((folder / "LICENSE_STATUS.json").read_bytes())
        self.assertEqual(len(rows), len(self.entries))
        self.assertTrue(all(not r["publish"] for r in rows))
        self.assertEqual(rows, [provenance.assess(self.entries, k) for k in self.entries])
        (folder / "SOURCES.md").write_bytes(b"manual")
        with self.assertRaises(ValueError):
            provenance.report(self.entries)
        self.assertEqual((folder / "SOURCES.md").read_bytes(), b"manual")

    def test_changed_source_or_dependency_is_rejected(self):
        for field in ("sourceCommit", "requiredDependencies"):
            entries = copy.deepcopy(self.entries)
            entries[self.key][field] = "invalid"
            with self.assertRaises(ValueError):
                provenance.entry(entries, self.key)

    def test_notices_and_inheritance(self):
        issues = provenance.assess(self.entries, self.bundle, set())["blockers"]
        self.assertIn("notice-missing", issues)
        for issue in provenance.assess(self.entries, self.key, set())["blockers"]:
            self.assertIn(self.key + "/" + issue, issues)
        self.assertIn("hold", provenance.assess(self.entries, self.held)["blockers"])
