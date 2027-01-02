"""Host-review fixtures live only in a disposable output root. No host or real approval."""
from datetime import date, timedelta
import json
from unittest.mock import patch

from c6_support import LocalCase, kit
from rights_support import reviewed
import acceptance
import acceptance_summary as report
import build
import host_review
import readiness
import release_check
import rights
import snapshot
import standards
import test_session
import trial


def read(path):
    return json.loads(path.read_bytes())


class HostCases(LocalCase):
    def setUp(self):
        super().setUp()
        self.key = "large-format-preflight" if kit.SKILLS else "artboard-audit"
        self.save(self.key)
        self.subject = self.row()
        self.assertNotEqual(kit.OUT, kit.ROOT / "work" / "distribution")

    def use_preview(self):
        # Exercise the earlier strict-only flow with the original frozen preview.
        import provenance
        import versions
        ref = "v0.1.2-r1" if kit.SKILLS else "v03-r1"
        item, pin = versions.recipe(self.key, ref)
        self.entries[self.key] = item
        registry = standards.registry
        tables = {n: registry(n) for n in ("registry/versions", "provenance/components",
                                           "provenance/notices", "provenance/rights")}
        tables["registry/versions"][self.key]["candidate"] = ref
        tables["provenance/components"][self.key]["licenseFiles"] = []
        tables["provenance/notices"][self.key]["retain"] = ["THIRD_PARTY.md"]
        for name in ("provenance/components", "provenance/rights"):
            tables[name][self.key].update(sourceCommit=item["sourceCommit"], recipeSHA256=pin["recipeSHA256"])

        def lookup(name):
            return tables[name] if name in tables else registry(name)

        for handle in (patch.object(standards, "registry", lookup), patch.object(provenance, "registry", lookup),
                       patch.object(kit, "load", lambda: (self.commit, self.entries))):
            handle.start()
            self.addCleanup(handle.stop)
        self.save(self.key)
        self.subject = self.row()

    def start(self):
        return test_session.start(self.entries, self.subject)

    def check(self):
        return report.review(self.entries, self.subject)

    def fill(self, task):
        env = task / "ENVIRONMENT.json"
        env.write_bytes(kit.encode(dict.fromkeys(read(env), "fixture")))
        form = task / "RESULT.json"
        self.change(form, results=dict.fromkeys(read(form)["results"], "passed"))
        f = task / "CASE_RESULTS.json"
        data = read(f)
        data["environment"] = dict.fromkeys(data["environment"], "fixture")
        data["environment"]["testedOn"] = date.today().isoformat()
        for name, item in data["runs"].items():
            item.update(observed="fixture", result="passed")
            (task / "evidence" / (name + ".txt")).write_bytes(b"synthetic fixture")
        f.write_bytes(kit.encode(data))
        self.assertEqual(self.check()["state"], "complete")
        return f

    def bind(self, stage):
        acceptance.record(self.subject, stage, "passed", "fixture-" + stage.lower())
        if stage in readiness.PROOF:
            root = test_session.init_proof(self.subject, stage)
            summary = dict.fromkeys(readiness.POLICY["summary"][stage], "fixture")
            (root / "summary.json").write_bytes(kit.encode(summary))
            (root / "result.txt").write_bytes(b"synthetic fixture only")
            record = acceptance.latest_records(self.subject["identity"])[stage]
            readiness.evidence(self.subject, stage, record["recordSHA256"])
            return root

    def test_case_definitions_and_read_only_commands(self):
        data = host_review.cases(self.entries, standards.plan(self.entries, self.key))
        self.assertEqual((len(data["cases"]), len(host_review.runs(data))),
                         (16, 34) if kit.SKILLS else (24, 24))
        with patch("builtins.print"):
            build.main(["test-cases", self.key])
            build.main(["acceptance-summary", self.key])
            for args in (["test-review", self.key], ["test-cases", self.held],
                         ["rights", self.key, "--against", "../outside"]):
                with self.assertRaises(ValueError):
                    build.main(args)
        for name in ("acceptance-summary", "test-sessions", "rights-review", "validations"):
            self.assertFalse((kit.OUT / name).exists())

    def test_blank_or_failed_task_cannot_grant_pass(self):
        task = self.start()
        self.assertEqual(self.check()["state"], "pending")
        for stage in readiness.PROOF:
            with self.assertRaises(ValueError):
                self.bind(stage)
        f = self.fill(task)
        runs = read(f)["runs"]
        next(iter(runs.values()))["result"] = "failed"
        self.change(f, runs=runs)
        self.assertEqual(self.check()["state"], "failed")
        with self.assertRaises(ValueError):
            self.bind("host")
        self.assertEqual(report.summary(self.commit, self.entries, self.key)["approval"], "blocked")

    def test_missing_run_and_malformed_date(self):
        task = self.start()
        f = self.fill(task)
        form = read(f)
        self.change(f, environment=dict(form["environment"], testedOn="2999-01-01"))
        self.assertEqual(self.check()["state"], "invalid")
        form["runs"].popitem()
        self.change(f, **form)
        self.assertEqual(self.check()["state"], "invalid")

    def test_missing_or_changed_note_invalidates_record(self):
        task = self.start()
        f = self.fill(task)
        name = next(iter(read(f)["runs"]))
        note = task / "evidence" / (name + ".txt")
        note.unlink()
        self.assertIn(name, self.check()["waiting"])
        note.write_bytes(b"fixture")
        self.bind("host")
        self.assertNotIn("host-evidence", self.row()["blockers"])
        note.write_bytes(b"other fixture")
        self.assertIn("host-evidence", self.row()["blockers"])
        with self.assertRaises(ValueError):
            readiness.evidence(self.row(), "host", self.row()["latest"]["host"])

    def test_old_evidence_reference_cannot_be_rebound(self):
        self.fill(self.start())
        self.bind("host")
        acceptance.record(self.subject, "host", "failed", "second-check")
        self.fill(self.start())
        for stage in ("host", "manualReview"):
            with self.assertRaises(ValueError):
                acceptance.record(self.subject, stage, "passed", "fixture-host")
        self.assertEqual(self.row()["validation"]["host"], "failed")
        acceptance.record(self.subject, "host", "passed", "fresh-ref")
        self.assertIn("host-evidence", self.row()["blockers"])

    def test_placeholder_note_and_missing_policy_do_not_pass(self):
        task = self.start()
        form = read(self.fill(task))
        name = next(iter(form["runs"]))
        (task / "evidence" / (name + ".txt")).write_bytes(b"Pending")
        self.assertEqual(self.check()["state"], "invalid")
        lookup = standards.registry
        with patch.object(standards, "registry", lambda n: {} if n == "policies/host-review-v1" else lookup(n)):
            with self.assertRaises(ValueError):
                self.bind("host")

    def test_expired_draft_blocks_even_without_review_date(self):
        folder = rights.init(self.entries, self.key)
        self.change(folder / "REVIEW.json", expiresOn="2000-01-01")
        summary = report.summary(self.commit, self.entries, self.key)
        self.assertEqual(summary["authorization"]["localState"], "expired")
        self.assertEqual(summary["approval"], "blocked")

    def test_task_replay_and_environment_mismatch(self):
        task = self.start()
        self.fill(task)
        proof = self.bind("manualReview")
        self.change(proof / "summary.json", sample="other")
        with self.assertRaises(ValueError):
            readiness.evidence(self.row(), "manualReview", self.row()["latest"]["manualReview"])
        new = self.start()
        self.fill(new)
        self.assertIn("manualReview-evidence", self.row()["blockers"])
        (new / "CASE_RESULTS.json").write_bytes((task / "CASE_RESULTS.json").read_bytes())
        self.assertEqual(self.check()["state"], "stale")

    def test_changed_cases_identity_or_instructions(self):
        task = self.start()
        self.fill(task)
        original = host_review.cases(self.entries, standards.plan(self.entries, self.key))
        with patch.object(host_review, "cases", return_value=dict(original, version=original["version"] + 1)):
            self.assertEqual(self.check()["state"], "stale")
        f = task / "RESULT.json"
        before = f.read_bytes()
        self.change(f, identity=dict(self.subject["identity"], zipSHA256="0" * 64))
        self.assertEqual(self.check()["state"], "stale")
        f.write_bytes(before)
        (task / "REVIEW.md").write_bytes(b"edited")
        self.assertEqual(self.check()["state"], "invalid")

    def test_legacy_snapshot_and_session_are_not_new_evidence(self):
        self.use_preview()
        with patch.object(host_review, "enrolled", return_value=False):
            task = self.start()
        self.assertEqual(test_session.status(self.entries, self.subject)["state"], "pending")
        self.assertEqual(self.check()["reason"], "legacy-session")
        self.assertFalse((task / "CASE_RESULTS.json").exists())
        with self.assertRaises(ValueError):
            self.bind("host")
        self.prepare()
        data = release_check.collect(self.commit, self.entries, self.key)[1][self.key]
        with patch.object(kit, "VERSION", "1.6.1"):
            snapshot.save(data)
        self.assertEqual(snapshot.check(data)["state"], "current")

    def test_expiry_diff_and_notice_are_private(self):
        self.use_preview()
        with reviewed(self.entries, self.key) as (folder, row, source):
            f = folder / "REVIEW.json"
            self.change(f, expiresOn=(date.today() + timedelta(days=30)).isoformat())
            info = rights.overview(self.entries, self.key)
            self.assertEqual(info["expiry"], "due-soon")
            self.assertTrue(info["needsNewRevision"])
            self.assertNotIn("example.txt", str(info))
            self.bind("licenseReview")
            self.change(f, expiresOn=(date.today() - timedelta(days=1)).isoformat())
            self.assertIn("licenseReview-evidence", self.row()["blockers"])
            self.assertEqual(rights.overview(self.entries, self.key)["expiry"], "expired")
            previous = row["reviewRef"]
            row["reviewRef"] = "r" + str(int(previous[1:]) + 1)
            new = rights.init(self.entries, self.key)
            self.assertTrue((new / "CHECKLIST.md").is_file())
            diff = rights.overview(self.entries, self.key, previous)
            self.assertEqual(set(diff["changes"]["uses"]), set(rights.USES))
            self.assertIn("expiresOn", diff["changes"]["changed"])
            self.assertTrue(diff["differences"])
            with self.assertRaises(ValueError):
                rights.overview(self.entries, self.key, "../r1")

    def test_saved_report_preserves_edits_and_redacts(self):
        task = self.start()
        self.fill(task)
        with patch("builtins.print"):
            build.main(["acceptance-summary", self.key, "--save"])
        root = kit.OUT / "acceptance-summary" / self.key
        status = read(root / "STATUS.json")
        self.assertFalse(status["publish"])
        self.assertNotIn("synthetic fixture", str(status))
        self.assertIn("rights-missing", status["blockers"])
        if kit.SKILLS:
            self.assertEqual(status["stages"]["simulation"], "not-required")
        else:
            self.assertIn("simulation-pending", status["blockers"])
        (root / "SUMMARY.md").write_bytes(b"preserved")
        with self.assertRaises(ValueError):
            report.save(status)
        self.assertEqual((root / "SUMMARY.md").read_bytes(), b"preserved")

    def test_disposable_end_to_end_no_publication(self):
        self.use_preview()
        self.prepare()
        trial.start(self.commit, self.entries, {self.key: self.subject}, self.key)
        self.fill(self.start())
        with reviewed(self.entries, self.key):
            for stage in self.subject["required"]:
                self.bind(stage)
            data = release_check.collect(self.commit, self.entries, self.key)[1][self.key]
            snapshot.save(data)
            status = report.summary(self.commit, self.entries, self.key)
            self.assertEqual(status["approval"], "ready-for-approval")
            self.assertEqual(status["evidence"]["state"], "complete")
            self.assertFalse(status["publish"])
            self.assertTrue(status["authorization"]["needsNewRevision"])
