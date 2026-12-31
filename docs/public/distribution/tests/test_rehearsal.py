"""Synthetic records only. Each test gets a separate, disposable output tree."""
import json
import tempfile
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import candidate as kit
import acceptance as acc
import delivery
import history
import readiness as rd


def contract(name):
    return json.loads((kit.HERE / "contracts" / (name + ".json")).read_bytes())


class Rehearsal(unittest.TestCase):
    def setUp(self):
        base = kit.local(kit.ROOT / "work")
        base.mkdir(exist_ok=True)
        temp = tempfile.TemporaryDirectory(dir=kit.extended(base))
        self.addCleanup(temp.cleanup)
        redirect = patch.object(kit, "OUT", base / Path(temp.name).name)
        redirect.start()
        self.addCleanup(redirect.stop)
        self.commit, self.entries = kit.load()
        self.bundle = next(k for k, i in self.entries.items() if "members" in i)
        self.keys = self.entries[self.bundle]["members"]
        self.key = self.keys[0]
        self.item = self.entries[self.key]
        self.path = self.save(self.key)

    def save(self, key):
        return kit.save(kit.archive(self.commit, self.entries, key))

    def row(self, key=None):
        return rd.collect(self.commit, self.entries, key or self.key)[0]

    def complete(self, key):
        row = self.row(key)
        for stage in row["required"]:
            ref = "test-" + stage.lower()
            acc.record(row, stage, "passed", ref)
            if stage in rd.PROOF:
                proof = acc.directory(row["identity"]) / "proof" / ref
                proof.mkdir(parents=True)
                (proof / "summary.json").write_bytes(kit.encode({k: "sample" for k in rd.POLICY["summary"][stage]}))
                (proof / "result.txt").write_bytes(b"disposable fixture")
                sha = acc.latest_records(row["identity"])[stage]["recordSHA256"]
                path = rd.evidence(row, stage, sha)
                self.assertEqual(set(json.loads(path.read_bytes())), set(contract("validation-v1")["evidence"]))
        return self.row(key)

    def test_unusable_proof_ids_never_create_records(self):
        row = self.row()
        for ref in ("con", "com1", "test--run", "test-"):
            with self.assertRaises(ValueError):
                acc.record(row, "host", "passed", ref)
        self.assertFalse(acc.directory(row["identity"]).exists())

    def test_latest_failure_and_changed_evidence(self):
        row = self.complete(self.key)
        self.assertEqual(row["readiness"], "ready-for-review")
        self.assertIs(row["publish"], False)
        root = acc.directory(row["identity"])
        spec = contract("validation-v1")
        self.assertEqual(set(row["identity"]), set(spec["identity"]))
        self.assertEqual(set(json.loads(next(root.glob("*.json")).read_bytes())), set(spec["record"]))
        proof = root / "proof" / "test-host" / "result.txt"
        proof.write_bytes(b"altered")
        self.assertIn("host-evidence", self.row()["blockers"])
        with self.assertRaises(ValueError):
            delivery.prepare(self.commit, self.entries, self.key)
        acc.record(row, "host", "failed", "second")
        self.assertIn("host-failed", self.row()["blockers"])
        self.assertEqual(history.current(self.row()), "failed")
        with self.assertRaises(ValueError):
            rd.evidence(row, "host", row["latest"]["host"])

    def test_proof_bound_to_policy_and_identity(self):
        row = self.complete(self.key)
        with patch.dict(rd.POLICY, {"revision": 2}):
            self.assertIn("licenseReview-evidence", self.row()["blockers"])
        self.assertFalse(rd.has_proof(row["identity"], acc.latest_records(row["identity"])["host"], "0"*64))
        evidence = next((acc.directory(row["identity"]) / "evidence").glob("*.json"))
        evidence.write_bytes(b"{}")
        self.assertEqual(self.row()["readiness"], "review-required")
        acc.record(row, "licenseReview", "passed", "repeat")
        self.assertIn("licenseReview-evidence", self.row()["blockers"])

    def test_current_bundle_requires_all_members(self):
        self.save(self.bundle)
        self.save(self.keys[1])
        row = self.complete(self.bundle)
        self.assertEqual(row["readiness"], "review-required")
        for key in self.keys:
            self.assertIn("member-" + key, row["blockers"])
            self.complete(key)
        self.assertEqual(self.row(self.bundle)["readiness"], "ready-for-review")
        acc.record(self.row(), "manualReview", "failed", "repeat")
        self.assertIn("member-" + self.key, self.row(self.bundle)["blockers"])
        with self.assertRaises(ValueError):
            delivery.prepare(self.commit, self.entries, self.bundle)

    def test_damaged_missing_and_held(self):
        self.assertEqual(self.row()["readiness"], "verified")
        self.assertEqual(self.row(self.keys[1])["readiness"], "buildable")
        for key, item in self.entries.items():
            if item.get("hold"):
                self.assertEqual(self.row(key)["readiness"], "blocked")
                with self.assertRaises(ValueError):
                    delivery.prepare(self.commit, self.entries, key)
            else:
                optional = item.get("profile") in ("standard-skill", "professional-skill")
                self.assertEqual("simulation" in rd.required(item), not optional)
        self.path.write_bytes(b"damaged")
        self.assertEqual(history.current(self.row()), "invalid-checksum")
        with self.assertRaises(ValueError):
            delivery.prepare(self.commit, self.entries, self.key)

    def test_history_and_withdrawal(self):
        for field, value, status in (("revision", 2, "superseded"),
                                     ("version", "9.9.9" if kit.SKILLS else "99", "earlier-version")):
            other = dict(self.item, **{field: value})
            self.assertEqual(history.previous(self.path, other, self.item["version"], "1"), status)
        folder = kit.OUT / "withdrawn"
        folder.mkdir()
        marker = folder / (self.path.stem + ".json")
        marker.write_bytes(kit.encode(dict(withdrawn=True, zipSHA256=kit.sha(self.path.read_bytes()))))
        self.assertEqual(history.current(self.row()), "withdrawn")
        with self.assertRaises(ValueError):
            delivery.prepare(self.commit, self.entries, self.key)
        marker.write_bytes(b"{}")
        self.assertEqual(self.row()["readiness"], "blocked")
        (self.path.parent / "unknown.zip").write_bytes(b"unknown")
        self.assertIn("unregistered", {r["state"] for r in history.collect(self.commit, self.entries)})

    def test_local_files_only_and_no_overwrite(self):
        folder = delivery.prepare(self.commit, self.entries, self.key)
        spec = contract("delivery-v1")
        self.assertEqual({p.name for p in folder.iterdir()},
                         {n.replace("<stem>", self.path.stem) for n in spec["files"]})
        meta = json.loads((folder / "DELIVERY.json").read_bytes())
        self.assertEqual(set(meta), set(spec["required"]))
        self.assertIs(meta["publish"], False)
        for name, digest in meta["files"].items():
            self.assertEqual(kit.sha((folder / name).read_bytes()), digest)
        self.assertEqual((folder / "README.md").read_bytes().count(b"\n## "), 12)
        self.assertEqual(delivery.prepare(self.commit, self.entries, self.key), folder)
        (folder / "README.md").write_bytes(b"manual")
        with self.assertRaises(ValueError):
            delivery.prepare(self.commit, self.entries, self.key)
        self.assertEqual((folder / "README.md").read_bytes(), b"manual")

    def test_plan_is_local_and_protects_edits(self):
        subset = {self.key: self.item}
        folder = delivery.plan(self.commit, subset)
        self.assertFalse((kit.OUT / "deliveries").exists())
        self.assertFalse(json.loads((folder / "PLAN.json").read_bytes())["candidates"])
        self.complete(self.key)
        delivery.plan(self.commit, subset)
        data = json.loads((folder / "PLAN.json").read_bytes())
        self.assertEqual(data["candidates"], [self.key])
        self.assertFalse(data["publish"])
        (folder / "PLAN.md").write_bytes(b"manual")
        with self.assertRaises(ValueError):
            delivery.plan(self.commit, subset)
        self.assertEqual((folder / "PLAN.md").read_bytes(), b"manual")
