import inspect
import json
import os
import subprocess
import sys

from c6_support import LocalCase, kit
import verify_handoff as handoff
import delivery
import verify_delivery
from test_delivery import packed


class Handoff(LocalCase):
    def setUp(self):
        super().setUp()
        self.folder = self.prepare()
        self.manifest = self.folder / "DELIVERY.json"
        self.digest = kit.sha(self.manifest.read_bytes())

    def test_standalone_and_wrong_pin(self):
        verifier = kit.OUT / "verify_handoff.py"
        verifier.write_bytes((kit.HERE / verifier.name).read_bytes())
        for pin, status in ((self.digest, 0), ("0" * 64, 1)):
            result = subprocess.run([sys.executable, "-IB", verifier, self.folder, "--sha256", pin],
                                    cwd=kit.OUT, env=dict(os.environ, PATH=""), capture_output=True)
            self.assertEqual(result.returncode, status, result.stderr)
        self.assertEqual(len(list(self.folder.iterdir())), 5)

    def test_each_file_and_extra_file(self):
        for path in self.folder.iterdir():
            original = path.read_bytes()
            path.write_bytes(original + b"x")
            with self.subTest(name=path.name), self.assertRaises(ValueError):
                handoff.verify(self.folder, self.digest)
            path.write_bytes(original)
        (self.folder / "extra.txt").write_bytes(b"extra")
        with self.assertRaises(ValueError):
            handoff.verify(self.folder, self.digest)

    def test_identity_mismatch_and_duplicate_fields(self):
        doc = json.loads(self.manifest.read_bytes())
        doc["identity"]["sourceCommit"] = "0" * 40
        for raw in (kit.encode(doc), b'{"status":"preview","status":"preview"}'):
            self.manifest.write_bytes(raw)
            with self.assertRaises(ValueError):
                handoff.verify(self.folder, kit.sha(raw))

    def test_offline_zip_rules_match(self):
        for name in ("safe", "metadata", "inspect", "unique"):
            self.assertEqual(inspect.getsource(getattr(verify_delivery, name)),
                             inspect.getsource(getattr(handoff, name)))
        for name in ("MAX_BYTES", "MAX_PAYLOAD", "MAX_ENTRIES", "MANIFESTS", "ID", "SHA"):
            self.assertEqual(getattr(verify_delivery, name), getattr(handoff, name))

    def test_wrong_bundle_member_even_with_matching_outer_hashes(self):
        for member in self.entries[self.bundle]["members"]:
            self.save(member)
        self.save(self.bundle)
        folder = delivery.prepare(self.commit, self.entries, self.bundle)
        stem, _, files = kit.archive(self.commit, self.entries, self.bundle)
        name = self.key + "/PACKAGE.json"
        files[name] = kit.encode(dict(json.loads(files[name]), id="wrong-member"))
        raw = packed(stem, files)
        archive, checksum = stem + ".zip", stem + ".sha256"
        sums = f"{kit.sha(raw)}  {archive}\n".encode()
        (folder / archive).write_bytes(raw)
        (folder / checksum).write_bytes(sums)
        path = folder / "DELIVERY.json"
        doc = json.loads(path.read_bytes())
        doc["identity"]["zipSHA256"] = doc["files"][archive] = kit.sha(raw)
        doc["files"][checksum] = kit.sha(sums)
        path.write_bytes(kit.encode(doc))
        with self.assertRaises(ValueError):
            handoff.verify(folder, kit.sha(path.read_bytes()))

    def test_linked_files_are_not_accepted(self):
        target = self.folder / "README.md"
        os.link(target, kit.OUT / "other.md")
        with self.assertRaises(ValueError):
            handoff.verify(self.folder, self.digest)
