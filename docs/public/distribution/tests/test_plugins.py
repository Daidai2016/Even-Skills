"""Offline plugin checks. No host registration or installation."""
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
from profiles import plugin


class Plugins(unittest.TestCase):
    def setUp(self):
        self.commit, self.items = kit.load()

    def test_payload_matches_source_and_is_removable(self):
        for key, spec in plugin.TYPES.items():
            item = self.items[key]
            before = kit.inputs(self.commit, item)
            files = kit.archive(self.commit, self.items, key)[2]
            contents = {k[len(key)+1:]: v for k, v in files.items() if k.startswith(key + "/")}
            expected = {plugin.META: before[item["entry"]]}
            expected.update({dest: before[path] for path, dest in spec.SOURCES.items()})
            for path in expected:
                if path.endswith(".ps1"):
                    expected[path] = expected[path].replace(b"\n", b"\r\n")
            self.assertEqual(contents, expected)
            self.assertEqual(len(contents), 36 if key == "codex-design-visuals" else 7)
            self.assertTrue({"INSTALL.md", "DEPENDENCIES.md", "EXAMPLES.md"} <= files.keys())
            meta = json.loads(files["PACKAGE.json"])
            self.assertEqual(meta["entry"], key + "/" + plugin.META)
            self.assertIn(spec.SKILL, meta["conflicts"])
            self.assertIn(key, meta["conflicts"])
            self.assertEqual(meta["verification"]["host"], "pending")
            with tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp).resolve()
                dest = root / "isolated" / key
                for name, data in contents.items():
                    target = dest / name
                    target.parent.mkdir(parents=True, exist_ok=True)
                    with target.open("xb") as output:
                        output.write(data)
                with self.assertRaises(FileExistsError):
                    dest.mkdir()
                manifest = json.loads((dest / plugin.META).read_bytes())
                self.assertEqual(list((dest / manifest["skills"]).rglob("SKILL.md")),
                                 [dest / "skills" / spec.SKILL / "SKILL.md"])
                dest.rename(root / "retired")
                self.assertFalse(dest.exists())

    def test_inventory_is_exact(self):
        for key in plugin.TYPES:
            item = self.items[key]
            for path in item["inputs"]:
                invalid = copy.deepcopy(item)
                del invalid["inputs"][path]
                with self.subTest(path=path), self.assertRaises(ValueError):
                    kit.validate_item(invalid)
            invalid = dict(item, inputs={**item["inputs"], "plugins/extra.py": "0" * 64})
            with self.assertRaises(ValueError):
                kit.validate_item(invalid)

    def test_manifest_and_invocation_cannot_drift(self):
        for key in plugin.TYPES:
            item = self.items[key]
            before = kit.inputs(self.commit, item)
            ui = next(n for n in before if n.endswith("/openai.yaml"))
            for name, data in [(item["entry"], b'{"name":"unknown"}'),
                               (ui, before[ui].replace(b"false", b"true"))]:
                with patch.object(kit, "inputs", return_value={**before, name: data}):
                    with self.assertRaises(ValueError):
                        kit.component(self.commit, item)

    def test_no_git_export_and_changed_source(self):
        for key in plugin.TYPES:
            item = self.items[key]
            expected = kit.archive(self.commit, self.items, key)[1]
            with tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp).resolve()
                for name, data in kit.inputs(self.commit, item).items():
                    dest = root / name
                    dest.parent.mkdir(parents=True, exist_ok=True)
                    dest.write_bytes(data)
                here = root / "distribution"
                (here / "templates").mkdir(parents=True)
                for name in item["templates"]:
                    (here / "templates" / name).write_bytes((kit.HERE / "templates" / name).read_bytes())
                with patch.object(kit, "ROOT", root), patch.object(kit, "HERE", here):
                    self.assertEqual(expected, kit.archive(self.commit, self.items, key)[1])
                    (root / item["entry"]).write_bytes(b"{}")
                    with self.assertRaises(ValueError):
                        kit.archive(self.commit, self.items, key)
