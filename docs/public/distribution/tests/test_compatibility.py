"""Golden V1 archives and per-component isolation, also usable outside Git."""
import copy
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import candidate as kit
import versions


# Captured with the V1.0.0 builder before migration, including the original bundle.
GOLDEN = {
    "chinese-lettering": "9a040a9432dded99cd8dc67f66f7f4c652590306db52727942d959d22837531b",
    "image-prompt-reverse": "e48b7a1fc816efd9cd17ee2ad9bdee894f6d03288bb873f1266ffd6f25fe641f",
    "skill-pilots": "609eba929bc3239f413e6b2545e9d093936044c48f8de5f24e2d33f92f9eeae8"
}


class Compatibility(unittest.TestCase):
    def setUp(self):
        self.commit, self.entries = versions.frozen(list(GOLDEN)[-1], "v0.1.0-r1")
        for key in ("even-blender", "promote-creative-workflow"):
            self.entries.update(versions.frozen(key, "v0.1.0-r1")[1])
        self.keys = list(GOLDEN)
        self.key = self.keys[0]
        self.bundle = self.keys[-1]

    def test_unchanged_archives(self):
        for name, digest in GOLDEN.items():
            with self.subTest(name=name):
                archive = kit.archive(self.commit, self.entries, name)
                self.assertEqual(kit.sha(archive[1]), digest)

    def test_cli_upgrade_does_not_rewrite_existing_archives(self):
        with patch.object(kit, "VERSION", "9.9.9"):
            for key, digest in {
                "chinese-lettering": "9a040a9432dded99cd8dc67f66f7f4c652590306db52727942d959d22837531b",
                "image-prompt-reverse": "e48b7a1fc816efd9cd17ee2ad9bdee894f6d03288bb873f1266ffd6f25fe641f",
                "even-blender": "71d7fe152a175528057dd258b7b3c30dfff90d82260768f0b0f5ce5f09f7d716",
                "promote-creative-workflow": "0c474ee61c2f56bda2b415f45d4fada782c70425aa895ec85b33cb17b6ff0e91",
                "skill-pilots": "609eba929bc3239f413e6b2545e9d093936044c48f8de5f24e2d33f92f9eeae8"
            }.items():
                with self.subTest(key=key):
                    self.assertEqual(kit.sha(kit.archive(self.commit, self.entries, key)[1]), digest)

    def test_read_v1_without_new_fields(self):
        config = {"repository": kit.REPOSITORY, "sourceCommit": self.commit,
                  "schemaVersion": 1, "packages": [], "bundles": []}
        for name in GOLDEN:
            item = self.entries[name]
            legacy = {k: v for k, v in item.items() if k not in kit.V2_FIELDS}
            config["bundles" if "members" in legacy else "packages"].append(legacy)
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            (root / "packages.json").write_bytes(kit.encode(config))
            with patch.object(kit, "HERE", root), patch.object(kit, "ROOT", root):
                pin, entries = kit.load()
        for name, digest in GOLDEN.items():
            self.assertEqual(kit.sha(kit.archive(pin, entries, name)[1]), digest)

    def test_independent_revision(self):
        other = self.keys[1]
        self.entries[other]["revision"] += 1
        for name in GOLDEN:
            output = kit.archive(self.commit, self.entries, name)[1]
            self.assertEqual(kit.sha(output) == GOLDEN[name], name == self.key)

    def test_source_pin_is_per_component(self):
        # An unusable global default must not affect an explicit component pin.
        output = kit.archive("0" * 40, self.entries, self.key)
        self.assertEqual(kit.sha(output[1]), GOLDEN[self.key])
        item = self.entries[self.key]
        for field, value in (("sourceCommit", "main"), ("packageFormat", 99),
                             ("permissions", []), ("verification", {"host": "passed"})):
            with self.subTest(field=field), self.assertRaises(ValueError):
                kit.validate_declaration(dict(item, **{field: value}), False)

    def test_no_implicit_new_profiles(self):
        item = copy.deepcopy(self.entries[self.key])
        item["profile"] = "unknown-profile"
        with self.assertRaises(ValueError):
            kit.validate_item(item)

    def test_format2_collection_tracks_its_members(self):
        item = self.entries[self.bundle]
        item["packageFormat"] = 2
        data = kit.archive(self.commit, self.entries, self.bundle)[2]
        meta = json.loads(data["PACKAGE.json"])
        self.assertEqual(meta["memberCommits"], {k: self.entries[k]["sourceCommit"] for k in item["members"]})
        self.assertFalse(meta["publish"])


if __name__ == "__main__":
    unittest.main()
