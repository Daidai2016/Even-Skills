"""Offline regression tests. All generated output stays in temporary directories."""
import io
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
import zipfile

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import candidate as kit


class Packages(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.temp = Path(tmp.name).resolve()
        self.commit, self.entries = kit.load()
        self.ids = [key for key, entry in self.entries.items() if entry.get("status") == "preview"]
        self.assertGreaterEqual(len(self.ids), 2)
        self.key = self.ids[0]

    def build(self):
        return kit.archive(self.commit, self.entries, self.key)

    def test_deterministic_and_complete(self):
        for key in self.ids:
            self.key = key
            folder, data, files = self.build()
            self.assertEqual(data, self.build()[1])
            kit.inspect_archive(data, folder, files)
            meta = json.loads(files["PACKAGE.json"])
            self.assertFalse(meta["publish"])
            self.assertIn(meta["entry"], files)
            self.assertEqual(meta["sourceCommit"], self.entries[key].get("sourceCommit", self.commit))
            self.assertEqual({line.split("  ", 1)[1]: line[:64] for line in
                              files["checksums.sha256"].decode().splitlines()},
                             {name: kit.sha(value) for name, value in files.items()
                              if name != "checksums.sha256"})
            for path in files:
                self.assertNotIn("../", path)
                self.assertNotIn("tools/config", path)
            self.assertNotIn(b"../", files["README.md"])

    def test_standalone_export_and_drift(self):
        # Copy just one approved input set. The export must not need Git or sibling repos.
        item = self.entries[self.key]
        baseline = self.build()[1]
        sources = kit.inputs(self.commit, item)
        for name, data in sources.items():
            target = self.temp / name
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(data)
        (self.temp / "extra.tmp").write_text("ignore", encoding="utf8")
        with patch.object(kit, "ROOT", self.temp), patch.object(kit, "git", side_effect=AssertionError):
            self.assertEqual(baseline, self.build()[1])
            path = self.temp / item["entry"]
            path.write_bytes(b"unreviewed")
            with self.assertRaises(ValueError):
                self.build()
            path.unlink()
            with self.assertRaises(ValueError):
                self.build()

    def test_disabled_entries(self):
        for name, item in self.entries.items():
            if item.get("status") == "blocked":
                with self.assertRaises(ValueError):
                    kit.archive(self.commit, self.entries, name)
        with self.assertRaises(ValueError):
            kit.archive(self.commit, self.entries, "../")

    def test_publish_and_duplicate_ids_rejected(self):
        config = json.loads((kit.HERE / "packages.json").read_bytes())
        target = self.temp / "packages.json"
        with patch.object(kit, "HERE", self.temp), patch.object(kit, "ROOT", self.temp):
            config["packages"][0]["publish"] = True
            target.write_text(json.dumps(config), encoding="utf8")
            with self.assertRaises(ValueError):
                kit.load()
            config["packages"][0]["publish"] = False
            config["packages"].append(config["packages"][0])
            target.write_text(json.dumps(config), encoding="utf8")
            with self.assertRaises(ValueError):
                kit.load()

    def test_extra_inputs_not_allowed(self):
        item = self.entries[self.key]
        item["inputs"]["tools/config/private.json"] = "0" * 64
        with self.assertRaises(ValueError):
            kit.validate_item(item)

    def test_unsafe_paths_and_broken_links(self):
        for name in ("../outside", "/absolute", "C:/path", ".env", "a\\b", "aux.txt", "x//y"):
            with self.assertRaises(ValueError):
                kit.safe_name(name)
        for files in ({"a.md": b"[x](missing.md)"}, {"a.md": b"[x](../other)"},
                      {"A.md": b"one", "a.md": b"two"}, {"readme.md": b"bad\x00text"}):
            with self.assertRaises(ValueError):
                kit.check_files(files)

    def test_tamper_and_unexpected_member(self):
        folder, data, files = self.build()
        bad = self.temp / "corrupt.zip"
        bad.write_bytes(data[:-1] + b"x")
        with self.assertRaises(ValueError):
            kit.verify(bad, (folder, data, files))
        buffer = io.BytesIO(data)
        with zipfile.ZipFile(buffer, "a") as package:
            package.writestr("../outside", b"invalid")
        with self.assertRaises(ValueError):
            kit.inspect_archive(buffer.getvalue(), folder, files)

    def test_save_repeat_and_conflict(self):
        candidate = self.build()
        with patch.object(kit, "ROOT", self.temp), patch.object(kit, "OUT", self.temp / "work"):
            path = kit.save(candidate)
            self.assertEqual(path, kit.save(candidate))
            self.assertEqual(kit.verify(path, candidate), kit.sha(candidate[1]))
            path.write_bytes(b"keep")
            with self.assertRaises(ValueError):
                kit.save(candidate)
            self.assertEqual(path.read_bytes(), b"keep")

    def test_bundle_members_and_status(self):
        for key, item in self.entries.items():
            if "members" not in item:
                continue
            folder, data, files = kit.archive(self.commit, self.entries, key)
            kit.inspect_archive(data, folder, files)
            for name in item["members"]:
                self.assertIn(name + "/README.md", files)
            self.entries[item["members"][0]]["status"] = "blocked"
            with self.assertRaises(ValueError):
                kit.archive(self.commit, self.entries, key)

    def test_cancel_menu(self):
        result = subprocess.run([sys.executable, "-IB", kit.HERE / "build.py"],
                                input=b"2\n\n", capture_output=True, timeout=20)
        self.assertEqual(result.returncode, 0)


if __name__ == "__main__":
    unittest.main()
