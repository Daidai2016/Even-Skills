"""Recipient checks run against generated ZIP bytes without extraction."""
import io
import json
import tempfile
import warnings
import zipfile
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import candidate as kit
import verify_delivery as vd


def packed(stem, sources, extra=None, mode=0o100644, method=zipfile.ZIP_STORED):
    files = {n: b for n, b in sources.items() if n != "checksums.sha256"}
    files["checksums.sha256"] = "".join(
        f"{kit.sha(b)}  {n}\n" for n, b in sorted(files.items())).encode()
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        for name, data in sorted(files.items()) + ([extra] if extra else []):
            info = zipfile.ZipInfo(stem + "/" + name)
            info.create_system = 3
            info.external_attr = mode << 16
            info.compress_type = method
            z.writestr(info, data)
    return buf.getvalue()


class Recipient(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.commit, cls.items = kit.load()
        cls.key = next(iter(cls.items))
        cls.stem, cls.data, cls.files = kit.archive(cls.commit, cls.items, cls.key)

    def test_all_current_archives(self):
        for key, item in self.items.items():
            if not item.get("hold"):
                stem, data, files = kit.archive(self.commit, self.items, key)
                self.assertEqual(vd.inspect(data, stem)["id"], key)

    def test_external_checksum_and_filename(self):
        with tempfile.TemporaryDirectory() as root:
            target = Path(root) / (self.stem + ".zip")
            target.write_bytes(self.data)
            digest = kit.sha(self.data)
            checksum = target.with_suffix(".sha256")
            checksum.write_bytes(f"{digest}  {target.name}\n".encode())
            self.assertEqual(vd.verify(target, checksum=checksum)["id"], self.key)
            self.assertEqual(vd.verify(target, digest)["id"], self.key)
            checksum.write_bytes(f"{digest}  other.zip\n".encode())
            with self.assertRaises(ValueError):
                vd.verify(target, checksum=checksum)
            with self.assertRaises(ValueError):
                vd.verify(target, "0" * 64)
            with self.assertRaises(ValueError):
                vd.verify(target, digest, checksum)
            with patch.object(vd, "MAX_BYTES", 100), self.assertRaises(ValueError):
                vd.verify(target, digest)

    def test_paths_duplicates_links_and_size(self):
        for bad in ("../outside", "/abs", "sub\\name", ".hidden", "con.txt", "sub/../a", "readme.md",
                    "README.md/x", "x/.codex-plugin/plugin.json", "x:stream"):
            with self.subTest(name=bad), self.assertRaises(ValueError):
                vd.inspect(packed(self.stem, dict(self.files, **{bad: b"x"})), self.stem)
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", UserWarning)
            for options in (dict(extra=("README.md", b"x")), dict(mode=0o120777), dict(method=zipfile.ZIP_DEFLATED)):
                with self.assertRaises(ValueError):
                    vd.inspect(packed(self.stem, self.files, **options), self.stem)
        for field in ("MAX_ENTRIES", "MAX_PAYLOAD"):
            with patch.object(vd, field, 1), self.assertRaises(ValueError):
                vd.inspect(self.data, self.stem)
        with self.assertRaises(ValueError):
            vd.inspect(self.data + b"extra", self.stem)

    def test_metadata_even_if_hashes_recalculated(self):
        for change in (dict(id="other"), dict(entry="missing"), dict(publish=True), dict(revision=True),
                       dict(version="999"), dict(sourceCommit="invalid"), dict(status="stable")):
            files = self.files.copy()
            files["PACKAGE.json"] = kit.encode(dict(json.loads(files["PACKAGE.json"]), **change))
            with self.assertRaises(ValueError):
                vd.inspect(packed(self.stem, files), self.stem)
        name = next(k for k, i in self.items.items() if "members" in i)
        stem, _, files = kit.archive(self.commit, self.items, name)
        path = self.items[name]["members"][0] + "/PACKAGE.json"
        files[path] = kit.encode(dict(json.loads(files[path]), id="other"))
        with self.assertRaises(ValueError):
            vd.inspect(packed(stem, files), stem)

    def test_checksums_cover_every_file(self):
        self.assertEqual(packed(self.stem, self.files), self.data)
        changed = self.files.copy()
        changed["README.md"] += b"x"
        with patch.object(vd, "sha", return_value="0" * 64), self.assertRaises(ValueError):
            vd.inspect(packed(self.stem, changed), self.stem)
