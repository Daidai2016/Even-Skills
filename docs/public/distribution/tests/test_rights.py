import json
from unittest.mock import patch

from c6_support import LocalCase, kit
from rights_support import reviewed
import build
import provenance
import release_check
import rights


class Rights(LocalCase):
    def issues(self):
        return rights.status(self.entries, self.key)["blockers"]

    def test_init_preserves_existing_notes_and_grants_nothing(self):
        folder = rights.init(self.entries, self.key)
        self.assertIn("rights-pending", self.issues())
        notes = folder / "SOURCE_NOTES.md"
        notes.write_bytes(b"preserve")
        with self.assertRaises(ValueError):
            rights.init(self.entries, self.key)
        self.assertEqual(notes.read_bytes(), b"preserve")
        with self.assertRaises(ValueError), patch("builtins.print"):
            build.main(["rights-check", self.key])

    def test_full_proof_and_changed_attachment(self):
        with reviewed(self.entries, self.key) as (folder, row, source):
            self.assertFalse(self.issues())
            with patch("builtins.print"):
                build.main(["rights-check", self.key])
                build.main(["license-check", self.key])
            (folder / "evidence" / "example.txt").write_bytes(b"edited")
            self.assertIn("rights-invalid", self.issues())
            self.assertEqual(release_check.collect(self.commit, self.entries, self.key)[0][self.key]["state"],
                             "blocked")

    def test_unknown_source_cannot_pass(self):
        with reviewed(self.entries, self.key, "unverified"):
            self.assertIn("source-unverified", self.issues())

    def test_public_and_private_decisions_must_agree(self):
        with reviewed(self.entries, self.key) as (folder, row, source):
            form = folder / "REVIEW.json"
            uses = json.loads(form.read_bytes())["uses"]
            uses["documentation"] = "restricted"
            self.change(form, uses=uses)
            self.assertIn("rights-local-documentation-restricted", self.issues())
            row["uses"]["commercialUse"] = "prohibited"
            self.assertIn("rights-stale", self.issues())
            child = "rights-commercialUse-prohibited"
            self.assertIn(self.key + "/" + child, provenance.assess(self.entries, self.bundle)["blockers"])
            row["uses"]["code"] = "maybe"
            with self.assertRaises(ValueError):
                self.issues()

    def test_dates_and_external_references(self):
        with reviewed(self.entries, self.key) as (folder, row, source):
            form = folder / "REVIEW.json"
            self.change(form, expiresOn="2000-01-01")
            self.assertIn("rights-expired", self.issues())
            self.change(form, expiresOn=None, evidence={"../other": "0" * 64})
            self.assertIn("rights-invalid", self.issues())
            self.change(form, reviewedOn="9999-01-01")
            self.assertIn("rights-invalid", self.issues())

    def test_attribution_change_requires_fresh_review(self):
        with reviewed(self.entries, self.key) as (folder, row, source):
            source["attribution"] += " revised"
            self.assertIn("rights-stale", self.issues())
            source["recipeSHA256"] = "0" * 64
            with self.assertRaises(ValueError):
                self.issues()
