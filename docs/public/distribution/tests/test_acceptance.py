"""Verify evidence isolation and catalog ownership with disposable local output only."""
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import candidate as kit
import acceptance as qa


class Evidence(unittest.TestCase):
    def setUp(self):
        self.commit, self.entries = kit.load()
        self.key = next(k for k, x in self.entries.items() if x.get("status") == "preview")
        self.item = self.entries[self.key]
        self.candidate = kit.archive(self.commit, self.entries, self.key)
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.out = Path(tmp.name).resolve() / "work"
        # Keep the real source reader; confine only outputs to the test directory.
        original = kit.local
        def local(path):
            if path.is_relative_to(self.out):
                kit.require(path.resolve() == path, "重定向")
                return path
            return original(path)
        for key, value in [("OUT", self.out), ("local", local)]:
            change = patch.object(kit, key, value)
            change.start()
            self.addCleanup(change.stop)

    def row(self):
        return qa.evaluate(self.commit, self.entries, self.key)

    def test_missing_partial_damaged_no_implicit_record(self):
        self.assertEqual(self.row()["state"], "missing")
        self.assertFalse(self.out.exists())
        kit.save(self.candidate)
        self.assertEqual(self.row()["state"], "current")
        self.assertFalse((self.out / "validations").exists())
        package, checksum, report = kit.artifacts(self.candidate)
        report.rename(self.out / "old-report")
        self.assertEqual(self.row()["state"], "partial")
        checksum.write_bytes(b"bad")
        self.assertEqual(self.row()["state"], "damaged")
        with self.assertRaises(ValueError):
            qa.record(self.row(), "host", "passed", "mock")

    def test_bound_history(self):
        kit.save(self.candidate)
        row = self.row()
        qa.record(row, "simulation", "passed", "test-a")
        self.assertEqual(self.row()["validation"]["simulation"], "passed")
        for name, value in [("version", "different"), ("revision", 9), ("sourceCommit", "1"*40),
                            ("zipSHA256", "2"*64), ("recipeSHA256", "3"*64)]:
            other = dict(row["identity"], **{name: value})
            self.assertEqual(qa.read_records(other)["simulation"], "pending")
        qa.record(row, "simulation", "failed", "test-b")
        current = self.row()
        self.assertEqual(current["validation"]["simulation"], "failed")
        self.assertEqual(current["validation"]["host"], "pending")
        self.assertFalse(current["publish"])
        self.assertEqual(len(list(qa.directory(row["identity"]).glob("*.json"))), 2)
        self.assertEqual(self.candidate, kit.archive(self.commit, self.entries, self.key))

    def test_untrusted_records(self):
        kit.save(self.candidate)
        row = self.row()
        with self.assertRaises(ValueError):
            qa.record(row, "host", "passed", "../bad")
        qa.record(row, "host", "failed", "host-test")
        saved, = qa.directory(row["identity"]).glob("*.json")
        saved.write_bytes(saved.read_bytes().replace(b"failed", b"passed"))
        with self.assertRaises(ValueError):
            self.row()

    def test_catalog_and_older_revision(self):
        package = kit.save(self.candidate)
        old = package.with_name(package.name.replace("-r1-", "-r0-"))
        old.write_bytes(package.read_bytes())
        rows = [self.row()]
        folder = qa.catalog(rows)
        self.assertEqual(qa.history(rows), [{"file": old.name, "state": "superseded"}])
        index = folder / "index.json"
        first = index.read_bytes()
        qa.catalog(rows)
        self.assertEqual(index.read_bytes(), first)
        self.assertFalse(json.loads(first)["publish"])
        human = folder / "INDEX.md"
        human.write_bytes(b"manual")
        with self.assertRaises(ValueError):
            qa.catalog(rows)
        self.assertEqual(human.read_bytes(), b"manual")

    def test_no_zip_binding_for_blocked(self):
        item = next(i for i in self.entries.values() if i.get("hold"))
        key = item["id"]
        row = qa.evaluate(self.commit, self.entries, key)
        self.assertEqual(row["state"], "blocked")
        self.assertIsNone(row["identity"]["zipSHA256"])
        changed = dict(item, hold="new policy")
        self.assertNotEqual(row["identity"], qa.binding(changed))
        if row["auditOnly"]:
            qa.record(row, "structure", "passed", "audit-only")
            self.assertEqual(qa.evaluate(self.commit, self.entries, key)["state"], "blocked")
            with self.assertRaises(ValueError):
                kit.archive(self.commit, self.entries, key)
