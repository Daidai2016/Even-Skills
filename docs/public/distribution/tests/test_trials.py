import json
from c6_support import LocalCase, kit
import release_check
import trial


class OfflineTrial(LocalCase):
    def test_requires_verified_handoff(self):
        with self.assertRaises(OSError):
            trial.start(self.commit, self.entries, {self.key: self.row()}, self.key)
        self.assertFalse((kit.OUT / "trials").exists())
        (self.prepare() / "README.md").write_bytes(b"edited")
        with self.assertRaises(ValueError):
            trial.start(self.commit, self.entries, {self.key: self.row()}, self.key)
        self.assertFalse((kit.OUT / "trials").exists())

    def test_reconstruction_and_drift(self):
        self.prepare()
        row = self.row()
        path = trial.start(self.commit, self.entries, {self.key: row}, self.key)
        self.assertFalse(json.loads((path / "RESULT.json").read_bytes())["hostTested"])
        self.assertFalse(any((path / "output").iterdir()))
        status = release_check.evaluate(self.commit, self.entries, row, {})
        self.assertEqual(status["validation"]["trial"]["state"], "verified")
        (path / "package" / "README.md").write_bytes(b"modified")
        result, _ = release_check.collect(self.commit, self.entries, self.key)
        self.assertEqual(result[self.key]["state"], "blocked")

    def test_restricted_items_do_not_create_trials(self):
        with self.assertRaises(ValueError):
            trial.start(self.commit, self.entries, {self.held: self.row(self.held)}, self.held)
        self.assertFalse((kit.OUT / "trials").exists())
