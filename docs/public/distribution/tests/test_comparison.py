import copy

from c6_support import LocalCase
import comparison
import release_check
import snapshot


class Changes(LocalCase):
    def test_snapshot_change_requires_review(self):
        self.prepare()
        first = release_check.evaluate(self.commit, self.entries, self.row(), {})
        second = copy.deepcopy(first)
        second["files"]["entry"] = "new-entry"
        second["provenance"]["license"] = "updated"
        second["files"]["package"]["example.md"] = "0" * 64
        del second["files"]["package"]["README.md"]
        result = comparison.compare(self.key, snapshot.save(first).name, snapshot.save(second).name)
        self.assertEqual(result["added"], ["example.md"])
        self.assertEqual(result["removed"], ["README.md"])
        self.assertIn("host", result["suggestedChecks"])
        self.assertIn("licenseReview", result["suggestedChecks"])
        self.assertFalse(result["inherited"] or result["publish"])

    def test_local_version_and_invalid_selector(self):
        ref = "v{version}-r{revision}".format(**self.item)
        result = comparison.compare(self.key, ref, ref)
        self.assertFalse(result["differences"])
        self.assertIn("policy", result["unavailable"])
        with self.assertRaises(ValueError):
            comparison.resolve(self.key, "../invalid")
