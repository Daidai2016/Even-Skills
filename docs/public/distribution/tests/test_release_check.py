import json
from unittest.mock import patch

from rights_support import reviewed

from c6_support import LocalCase, kit
import acceptance
import readiness
import release_check
import snapshot
import standards
import test_session as session
import trial


class Approval(LocalCase):
    def result(self, key=None):
        key = key or self.key
        decisions, details = release_check.collect(self.commit, self.entries, key)
        return decisions[key], details.get(key)

    def test_pending_and_withdrawn_never_approve(self):
        self.prepare()
        state, data = self.result()
        self.assertEqual(state["state"], "incomplete")
        snapshot.save(data)
        self.assertEqual(self.result()[0]["state"], "incomplete")
        row = self.row()
        marker = kit.OUT / "withdrawn" / (row["file"][:-4] + ".json")
        marker.parent.mkdir()
        marker.write_bytes(kit.encode(dict(zipSHA256=row["identity"]["zipSHA256"], withdrawn=True)))
        self.assertEqual(self.result()[0]["state"], "blocked")
        self.assertEqual(self.result(self.held)[0]["state"], "blocked")

    def test_experimental_scope_cannot_reuse_candidate_snapshot(self):
        self.prepare()
        snapshot.save(self.result()[1])
        read = standards.registry
        rows = read("registry/lifecycle")
        rows[self.key]["scope"] = "experimental"
        with patch.object(standards, "registry", lambda n: rows if n == "registry/lifecycle" else read(n)):
            result, data = self.result()
            self.assertIn("experimental-scope", result["blockers"])
            self.assertEqual(result["state"], "blocked")
            self.assertNotEqual(result["snapshot"]["state"], "current")
            self.assertFalse(data["snapshotAllowed"])

    def test_changed_pin_cannot_reuse_candidate_snapshot(self):
        self.prepare()
        snapshot.save(self.result()[1])
        read = standards.registry
        rows = read("registry/versions")
        row = rows[self.key]
        digests = row["history"][row["candidate"]]["artifacts"]
        for name, digest in list(digests.items()):
            digests[name] = "0" * 64
            with patch.object(standards, "registry", lambda n: rows if n == "registry/versions" else read(n)):
                result, data = self.result()
                self.assertIn("version-artifacts-invalid", result["blockers"])
                self.assertEqual(result["state"], "blocked")
                self.assertNotEqual(result["snapshot"]["state"], "current")
                self.assertFalse(data["snapshotAllowed"])
            digests[name] = digest

    def test_members_are_mandatory(self):
        for key in self.entries[self.bundle]["members"]:
            self.save(key)
        self.save(self.bundle)
        acceptance.record(self.row(), "host", "failed", "fixture")
        self.assertEqual(self.result(self.bundle)[0]["state"], "blocked")

    def test_disposable_approved_case_remains_unpublished(self):
        self.prepare()
        row = self.row()
        trial.start(self.commit, self.entries, {self.key: row}, self.key)
        task = session.start(self.entries, row)
        env = task / "ENVIRONMENT.json"
        env.write_bytes(kit.encode(dict.fromkeys(json.loads(env.read_bytes()), "fixture")))
        form = task / "RESULT.json"
        self.change(form, results=dict.fromkeys(json.loads(form.read_bytes())["results"], "passed"))
        for stage in row["required"]:
            ref = "fixture-" + stage.lower()
            acceptance.record(row, stage, "passed", ref)
            if stage in readiness.PROOF:
                proof = session.init_proof(row, stage)
                (proof / "summary.json").write_bytes(kit.encode(dict.fromkeys(readiness.POLICY["summary"][stage],
                                                                             "fixture")))
                (proof / "result.txt").write_bytes(b"synthetic fixture only")
                record = acceptance.latest_records(row["identity"])[stage]
                readiness.evidence(row, stage, record["recordSHA256"])
        self.assertEqual(self.result()[0]["state"], "incomplete")
        with reviewed(self.entries, self.key):
            pending, data = self.result()
            self.assertEqual(pending["state"], "incomplete")
            snapshot.save(data)
            result, _ = self.result()
            self.assertEqual(result["state"], "ready-for-approval")
            self.assertIs(result["publish"], False)
            root = acceptance.directory(row["identity"])
            (root / "proof" / "fixture-host" / "result.txt").write_bytes(b"additional fixture")
            self.assertEqual(self.result()[0]["state"], "blocked")
            host = acceptance.latest_records(row["identity"])["host"]
            readiness.evidence(row, "host", host["recordSHA256"])
            self.assertEqual(self.result()[0]["state"], "stale")
            acceptance.record(row, "manualReview", "failed", "later")
            self.assertEqual(self.result()[0]["state"], "blocked")
