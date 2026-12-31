import json
from unittest.mock import patch

from c6_support import LocalCase, kit
import acceptance
import readiness
import test_session as session


class Tasks(LocalCase):
    def test_templates_dont_approve(self):
        row = self.row()
        a = session.start(self.entries, row)
        b = session.start(self.entries, row)
        self.assertNotEqual(a, b)
        self.assertEqual(session.status(self.entries, row)["state"], "pending")
        self.assertFalse(acceptance.directory(row["identity"]).exists())
        self.assertTrue((b / "evidence").is_dir())
        self.change(b / "RESULT.json", results={"normal": "passed"})
        with self.assertRaises(ValueError):
            session.status(self.entries, row)

    def test_identity_changes_and_missing_fields(self):
        row = self.row()
        path = session.start(self.entries, row)
        self.change(path / "RESULT.json", policySHA256="0" * 64)
        self.assertEqual(session.status(self.entries, row)["state"], "stale")
        with self.assertRaises(ValueError):
            session.start(self.entries, self.row(self.held))

    def test_policy_change_precedes_step_comparison(self):
        row = self.row()
        path = session.start(self.entries, row)
        plan = session.standards.plan(self.entries, self.key)
        plan["checks"]["new-step"] = "updated instructions"
        plan["policySHA256"] = "1" * 64
        with patch.object(session.standards, "plan", return_value=plan):
            self.assertEqual(session.status(self.entries, row)["state"], "stale")
        (path / "CHECKLIST.md").write_bytes(b"edited")
        with self.assertRaises(ValueError):
            session.status(self.entries, row)

    def test_proof_requires_real_attachment_and_record(self):
        row = self.row()
        proof = session.init_proof(row, "host", "fixture-only")
        with self.assertRaises(ValueError):
            session.init_proof(row, "host", "fixture-only")
        self.assertEqual(session.evidence_status(row)["state"], "incomplete")
        acceptance.record(row, "host", "passed", "fixture-only")
        rec = acceptance.latest_records(row["identity"])["host"]["recordSHA256"]
        with self.assertRaises(ValueError):
            readiness.evidence(row, "host", rec)
        fields = json.loads((proof / "summary.json").read_bytes())
        (proof / "summary.json").write_bytes(kit.encode(dict.fromkeys(fields, "sample")))
        with self.assertRaises(ValueError):
            readiness.evidence(row, "host", rec)
        (proof / "result.txt").write_bytes(b"disposable test")
        readiness.evidence(row, "host", rec)
        self.assertEqual(session.evidence_status(self.row())["stages"]["host"], "bound")
        (proof / "result.txt").write_bytes(b"altered")
        self.assertEqual(session.evidence_status(self.row())["stages"]["host"], "host-evidence")
